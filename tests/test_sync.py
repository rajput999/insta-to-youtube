"""Offline tests for the sync loop: no duplicates, no blocked queue, valid metadata."""

import json
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import patch

from src import sync
from src.config import AppConfig, InstagramConfig, SyncConfig, YouTubeConfig
from src.instagram import ReelInfo
from src.state import MAX_DOWNLOAD_ATTEMPTS, load_state

START = datetime(2026, 12, 26, tzinfo=timezone.utc)


def reel(code, hours):
    return ReelInfo(code, f"Caption {code} #tag", ["tag"], "https://cdn.example.com/v.mp4", 10.0,
                    START + timedelta(hours=hours))


class SyncTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.data = Path(folder.name) / "data"
        self.config = AppConfig(
            InstagramConfig("me", 2, 180, None), YouTubeConfig(),
            SyncConfig(str(self.data), str(Path(folder.name) / "downloads")))
        self.reels, self.bad_download, self.bad_upload = [], set(), set()
        self.lengths, self.uploads = {}, []

    def run_once(self):
        """One scheduled run. Returns False if the run ended in an error."""
        def fetch(max_count, already_synced, **_):
            found = [r for r in self.reels if r.shortcode not in already_synced]
            return sorted(found, key=lambda r: r.date)[:max_count]

        def download(r, folder):
            if r.shortcode in self.bad_download:
                raise RuntimeError("no video")
            path = Path(folder) / f"{r.shortcode}.mp4"
            path.write_bytes(b"video")
            return path

        def upload(video_path, **_):
            code = Path(video_path).stem
            if code in self.bad_upload:
                raise RuntimeError("uploadLimitExceeded")
            self.uploads.append(code)
            return "yt-" + code

        def probe(command, **_):
            length = self.lengths.get(Path(command[-1]).stem, 10)
            return type("Result", (), {"stdout": f"{length}\n"})()

        env = {"IG_ACCESS_TOKEN": "FAKE", "IG_ACCOUNT_ID": "1"}
        with patch.dict("os.environ", env), \
                patch.object(sync, "fetch_reels_unified", fetch), \
                patch.object(sync, "download_reel", download), \
                patch.object(sync, "upload_video", upload), \
                patch.object(sync.subprocess, "run", probe), \
                patch.object(sync, "get_authenticated_service"), \
                patch.object(sync, "assert_expected_channel"):
            try:
                sync.run_sync(self.config)
                return True
            except RuntimeError:
                return False

    def test_each_reel_is_uploaded_once(self):
        self.reels = [reel("A", 1), reel("B", 2), reel("C", 3)]
        for _ in range(4):
            self.assertTrue(self.run_once())
        self.assertEqual(self.uploads, ["A", "B", "C"])

    def test_failure_does_not_cause_duplicates(self):
        self.reels = [reel("GOOD", 1), reel("BAD", 2)]
        self.bad_download = {"BAD"}
        for _ in range(3):
            self.assertFalse(self.run_once())
        self.assertEqual(self.uploads, ["GOOD"])

    def test_upload_is_recorded_before_the_next_reel(self):
        self.reels = [reel("A", 1), reel("B", 2)]
        self.bad_upload = {"B"}
        self.run_once()
        codes = [r["shortcode"] for r in load_state(str(self.data))["synced_reels"]]
        self.assertEqual(codes, ["A"])

    def test_broken_reels_do_not_block_new_ones(self):
        self.reels = [reel(f"BAD{i}", i) for i in range(5)]
        self.bad_download = {r.shortcode for r in self.reels}
        for _ in range(3):
            self.run_once()
        self.reels.append(reel("NEW", 50))
        self.run_once()
        self.run_once()
        self.assertIn("NEW", self.uploads)

    def test_undownloadable_reel_is_given_up_on(self):
        self.reels = [reel("BAD", 1)]
        self.bad_download = {"BAD"}
        for _ in range(MAX_DOWNLOAD_ATTEMPTS):
            self.assertFalse(self.run_once())
        self.assertTrue(self.run_once())
        self.assertIn("BAD", load_state(str(self.data))["skipped_reels"])

    def test_upload_problem_is_never_given_up_on(self):
        self.reels = [reel("A", 1)]
        self.bad_upload = {"A"}
        for _ in range(MAX_DOWNLOAD_ATTEMPTS + 5):
            self.run_once()
        self.bad_upload = set()
        self.assertTrue(self.run_once())
        self.assertEqual(self.uploads, ["A"])
        self.assertEqual(load_state(str(self.data))["failed_reels"], {})

    def test_long_reels_are_skipped_for_good(self):
        self.reels = [reel("LONG1", 1), reel("LONG2", 2), reel("OK", 3)]
        for r in self.reels:
            r.duration = 0.0  # the official API does not give the length
        self.lengths = {"LONG1": 200, "LONG2": 181}
        self.assertTrue(self.run_once())
        self.assertTrue(self.run_once())
        self.assertEqual(self.uploads, ["OK"])

    def test_idle_run_does_not_rewrite_history(self):
        self.run_once()
        before = (self.data / "synced.json").read_text()
        self.run_once()
        self.assertEqual((self.data / "synced.json").read_text(), before)

    def test_damaged_history_stops_the_run(self):
        self.data.mkdir()
        (self.data / "synced.json").write_text("{broken")
        self.reels = [reel("A", 1)]
        self.assertFalse(self.run_once())
        self.assertEqual(self.uploads, [])


class MetadataTests(unittest.TestCase):
    def test_hindi_caption_fits_the_byte_limit(self):
        text = sync._build_description("\u0928\u092e\u0938\u094d\u0924\u0947 " * 400, YouTubeConfig())
        self.assertLessEqual(len(text.encode("utf-8")), 5000)
        self.assertTrue(text.endswith("#Shorts"))

    def test_angle_brackets_are_removed(self):
        caption = "I <3 this > that #x"
        self.assertEqual(sync._build_title(caption, YouTubeConfig()), "I 3 this  that")
        self.assertNotRegex(sync._build_description(caption, YouTubeConfig()), "[<>]")

    def test_tags_fit_the_total_limit(self):
        tags = sync._build_tags([f"averylonghashtagnumber{i:03}" for i in range(60)])
        self.assertLessEqual(sum(len(t) + 1 for t in tags), 500)
        self.assertGreater(len(tags), 5)


class ProjectFilesTests(unittest.TestCase):
    def test_history_file_is_valid(self):
        root = Path(__file__).resolve().parents[1]
        self.assertIn("synced_reels", json.loads((root / "data" / "synced.json").read_text()))


if __name__ == "__main__":
    unittest.main()

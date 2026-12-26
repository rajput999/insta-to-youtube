"""Track synced reels using a JSON file (git-friendly)."""

import json
import logging
from datetime import datetime, timedelta, timezone
from pathlib import Path

logger = logging.getLogger(__name__)

STATE_FILE = "synced.json"

# A Reel whose video cannot be downloaded is given up on after this many runs.
MAX_DOWNLOAD_ATTEMPTS = 10


def load_state(data_dir: str) -> dict:
    """Load state from JSON file."""
    path = Path(data_dir) / STATE_FILE
    if not path.exists():
        return {"synced_reels": [], "last_sync": None}
    try:
        with open(path) as f:
            return json.load(f)
    except json.JSONDecodeError as exc:
        # Starting fresh here would upload every Reel a second time.
        raise RuntimeError(f"{path} is not valid JSON. Fix or restore it before syncing.") from exc


def save_state(data_dir: str, state: dict) -> None:
    """Save state to JSON file."""
    path = Path(data_dir) / STATE_FILE
    path.parent.mkdir(parents=True, exist_ok=True)
    state["last_sync"] = datetime.now(timezone.utc).isoformat()
    with open(path, "w") as f:
        json.dump(state, f, indent=2)
    logger.info(f"State saved to {path}")


def get_synced_shortcodes(state: dict) -> set[str]:
    """Get set of already-synced reel shortcodes."""
    return {r["shortcode"] for r in state.get("synced_reels", [])}


def get_skipped_shortcodes(state: dict) -> set[str]:
    """Reels that will never be uploaded (too long, or impossible to download)."""
    return set(state.get("skipped_reels", {}))


def get_failed_attempts(state: dict) -> dict[str, int]:
    """Number of failed attempts for each Reel that is still being retried."""
    return {
        code: int(entry.get("attempts", 0))
        for code, entry in state.get("failed_reels", {}).items()
    }


def add_skipped_reel(state: dict, shortcode: str, reason: str) -> None:
    """Stop considering a Reel. Delete its entry from synced.json to try it again."""
    state.get("failed_reels", {}).pop(shortcode, None)
    state.setdefault("skipped_reels", {})[shortcode] = {
        "reason": reason,
        "skipped_at": datetime.now(timezone.utc).isoformat(),
    }


def add_failed_attempt(state: dict, shortcode: str) -> int:
    """Count a failed attempt and return the new total."""
    entry = state.setdefault("failed_reels", {}).setdefault(shortcode, {"attempts": 0})
    entry["attempts"] = int(entry.get("attempts", 0)) + 1
    entry["last_attempt"] = datetime.now(timezone.utc).isoformat()
    return entry["attempts"]


def heartbeat_due(state: dict) -> bool:
    """True once a day, so idle runs do not each create a commit.

    One commit a day also stops GitHub from disabling the schedule, which it does
    in public repositories after 60 days without activity.
    """
    try:
        last = datetime.fromisoformat(state.get("last_sync") or "")
        return datetime.now(timezone.utc) - last >= timedelta(hours=24)
    except (TypeError, ValueError):
        return True


def add_synced_reel(state: dict, shortcode: str, youtube_id: str, title: str) -> None:
    """Record a successfully synced reel."""
    state.get("failed_reels", {}).pop(shortcode, None)
    state.setdefault("synced_reels", []).append({
        "shortcode": shortcode,
        "youtube_id": youtube_id,
        "title": title,
        "synced_at": datetime.now(timezone.utc).isoformat(),
    })

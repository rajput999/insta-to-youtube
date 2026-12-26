# Instagram Reels to YouTube Shorts

Uploads new Reels from @rajput999 to YouTube as Shorts. Runs free on GitHub Actions
every 30 minutes, so no computer has to stay on.

Based on [sunithvs/instoob](https://github.com/sunithvs/instoob) and
[ViktorEisenmann/instoob](https://github.com/ViktorEisenmann/instoob) (MIT License).

## Setup

### 1. Instagram

1. Switch the account to **Creator** or **Business**.
2. At [developers.facebook.com/apps](https://developers.facebook.com/apps/), create an app
   that belongs to a **business portfolio**.
3. Open **Use cases > Manage messaging & content on Instagram > Customize > API setup with
   Unified login**, and generate a token for your account. It needs `instagram_basic`.
4. Keep the **token** and the numeric **Instagram account ID** for step 3 below.

### 2. YouTube

1. In [Google Cloud](https://console.cloud.google.com), create a project and enable
   **YouTube Data API v3**.
2. Set up the OAuth consent screen as **External**, then choose **Publish app**. While it says
   "Testing", access stops after 7 days.
3. Create an OAuth client of type **Desktop app**. Save its JSON file in this folder as
   `client_secrets.json`. Git ignores this file; never upload it.
4. In this folder, run:

   ```bash
   python3 -m venv .venv
   .venv/bin/pip install -r requirements.txt
   .venv/bin/python setup_youtube.py
   ```

   It asks for your channel ID, which is at
   [youtube.com/account_advanced](https://www.youtube.com/account_advanced).
   Then it opens Google sign-in and prints the values for step 3.

### 3. GitHub

In **Settings > Secrets and variables > Actions**, add:

| Secrets tab | Variables tab |
|---|---|
| `IG_ACCESS_TOKEN` | `IG_ACCOUNT_ID` |
| `YOUTUBE_CLIENT_ID` | `YOUTUBE_EXPECTED_CHANNEL_ID` |
| `YOUTUBE_CLIENT_SECRET` | |
| `YOUTUBE_REFRESH_TOKEN` | |

### 4. Test, then go live

1. Post a Reel with your own audio.
2. Open **Actions > Reels to Shorts > Run workflow**. The video should appear as **private** in
   YouTube Studio.
3. In `config.yml`, change `privacy_status` to `"public"`.
4. Add the variable `SYNC_ENABLED` with the value `true`. This turns the schedule on. Any other
   value turns it off.

## Good to know

- `config.yml` holds the settings. Reels posted before `since_date` are ignored.
- `data/synced.json` is the upload history. Don't delete it, or Reels will be uploaded again.
- The workflow saves that file to GitHub, so run `git pull` before you edit on your computer.
- Reels over 3 minutes are skipped.
- Instagram may not hand over Reels with licensed music. Those are tried 10 times, then skipped.
  To try one again, delete its entry under `skipped_reels` in `data/synced.json`.
- If a run fails, GitHub shows it in red in the **Actions** tab, with the reason in its log.
- To check which channel is connected, run **Actions > Diagnose YouTube channel**.

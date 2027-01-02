# Instagram Reels to YouTube Shorts

Uploads new Reels from your Instagram to YouTube as Shorts. It runs on GitHub Actions about
every 30 minutes, so no computer has to stay on.

## Before you start

You need:

- An Instagram **Creator** or **Business** account that is set to **public**.
- A Facebook account, to use Meta's developer site.
- The Google account that manages your YouTube channel.
- Git, and Python **3.10 or newer**. Check with `python3 --version`.

You will collect seven values and save them in GitHub in step 4:

| Value | Comes from |
|---|---|
| `IG_ACCESS_TOKEN`, `IG_ACCOUNT_ID` | Step 2 |
| `YOUTUBE_CLIENT_ID`, `YOUTUBE_CLIENT_SECRET`, `YOUTUBE_REFRESH_TOKEN`, `YOUTUBE_EXPECTED_CHANNEL_ID` | Step 3 |
| `SYNC_ENABLED` | Step 6, only when you go live |

Tokens and secrets work like passwords. Never put them in a file you upload, a commit or a chat.

## Step 1: Get the project and set your username

1. If the project isn't on your computer yet, run:

   ```bash
   git clone https://github.com/rajput999/insta-to-youtube.git
   cd insta-to-youtube
   ```

   If you already have it, open a terminal in that folder.

2. Open `config.yml` and check these settings:

   | Setting | What to enter |
   |---|---|
   | `username` | Your Instagram username, without `@`. It must be the account you use in step 2. |
   | `since_date` | Reels posted before this date (`YYYY-MM-DD`, UTC) are ignored. |
   | `max_reels_per_run` | The most Reels to upload in one run. |
   | `privacy_status` | Leave it as `"private"` until the test in step 5 works. |

3. If you changed the file, save it to GitHub:

   ```bash
   git add config.yml
   git commit -m "Update settings"
   git push
   ```

## Step 2: Instagram token and account ID

### Create the Meta app

1. Open [Meta Business settings](https://business.facebook.com/settings) and create a business
   portfolio if you don't have one.
2. In that portfolio, go to **Accounts > Instagram accounts** and add your Instagram account.
   An account can belong to only one portfolio.
3. Open [Meta apps](https://developers.facebook.com/apps/) and click **Create App**.
4. Enter an app name and contact email. Choose the use case **Manage messaging & content on
   Instagram**.
5. Choose the same business portfolio, then finish creating the app.

### Generate the token

1. In the app, open **Use cases > Manage messaging & content on Instagram > Customize > API setup
   with Unified login**. If that tab is missing, the app isn't connected to a business portfolio.
2. Under **Configure your app**, click **Create new configuration**. The permissions must include
   `instagram_basic`, the one this project uses. Check the token expiration in the preview;
   choose one that never expires if it is offered.
3. Make sure the configuration is selected. If it isn't, click **Use this configuration**.
4. Under **Generate access tokens**, click **Add account** and invite your Instagram account as an
   **Instagram Tester**.
5. In a browser, log in to [instagram.com](https://www.instagram.com) with that account. Go to
   **Settings > Website permissions > Apps and websites > Tester Invites** and accept.
6. Go back to the Meta page and refresh it. Click **Generate token** next to your account, finish
   the login and copy the token. Meta shows it **only once**. This is `IG_ACCESS_TOKEN`.

You can leave the app in Development mode, because it only reads your own account.

### Find the account ID

These commands work in the macOS and Linux terminal. Run them **one at a time**.

1. Run this, paste the token and press Enter. Nothing appears while you paste.

   ```bash
   read -rs IG_TOKEN
   ```

2. Then run:

   ```bash
   curl -s -H "Authorization: Bearer $IG_TOKEN" "https://graph.facebook.com/v26.0/me/assigned_instagram_accounts?fields=id,username"
   ```

3. In the reply, find your username. The number in `id` beside it is `IG_ACCOUNT_ID`.

## Step 3: YouTube credentials

### Create the Google credentials

1. Sign in to Google with the account that manages your YouTube channel, then open the
   [Personal mode setup page](https://console.cloud.google.com/auth/overview/personal).
   Personal mode lets only this Google account sign in. It needs no app verification, and its
   access doesn't end after 7 days as it does for an app in "Testing".
2. Choose or create a Personal mode project, then choose **Desktop app** as the application type.
3. Accept the terms and click **Continue**.
4. Click **Download JSON** before you close the window. The full secret can't be shown again.
5. Rename the file to exactly `client_secrets.json`, **then** move it into the project folder.
   Git ignores only that exact name, so any other name could be uploaded by mistake.
6. Open [YouTube Data API v3](https://console.cloud.google.com/apis/library/youtube.googleapis.com),
   select the same project at the top and click **Enable** if it isn't already on.

Already have an **External** Google app? It can't be switched to Personal mode. It also works, but
its status must be **In production** before you continue. While it says "Testing", access ends after
7 days.

### Get the refresh token

1. Copy your channel ID from
   [youtube.com/account_advanced](https://www.youtube.com/account_advanced). It starts with `UC`.
2. In the project folder, run:

   ```bash
   python3 -m venv .venv
   .venv/bin/pip install -r requirements.txt
   .venv/bin/python setup_youtube.py
   ```

   On Windows, use `python` instead of `python3`, and `.venv\Scripts\` instead of `.venv/bin/`.

3. Paste the channel ID when asked. A Google sign-in page opens in your browser.
4. Sign in with the same Google account, choose your channel if asked, and allow **both** YouTube
   permissions.
5. Go back to the terminal. If the channel matches, it prints the four `YOUTUBE_` values. If it
   says `WRONG CHANNEL`, run the script again and choose the right one.

## Step 4: Save the values in GitHub

In your GitHub repository, open **Settings > Secrets and variables > Actions**. Use these exact
names, and paste only the value, without the name, `=` or quotes.

On the **Secrets** tab, click **New repository secret** for each of these:

- `IG_ACCESS_TOKEN`
- `YOUTUBE_CLIENT_ID`
- `YOUTUBE_CLIENT_SECRET`
- `YOUTUBE_REFRESH_TOKEN`

On the **Variables** tab, click **New repository variable** for each of these:

- `IG_ACCOUNT_ID`
- `YOUTUBE_EXPECTED_CHANNEL_ID`

Don't add `SYNC_ENABLED` yet.

## Step 5: Test with a private upload

1. In the **Actions** tab, open **Diagnose YouTube channel (read-only)** and click
   **Run workflow**. It uploads nothing. A green run means the right channel is connected.
2. Post a Reel with your own audio, up to 3 minutes long.
3. In **Actions**, open **Reels to Shorts** and click **Run workflow**. This uploads **every** new
   Reel posted since `since_date`, up to `max_reels_per_run`, not only the test one.
4. When the run is green, open [YouTube Studio](https://studio.youtube.com). The video should be
   there as **Private**.

If a run is red, open it and read the log, then see [If something fails](#if-something-fails).

## Step 6: Go live

1. In `config.yml`, change `privacy_status` to `"public"` and save it to GitHub. Run `git pull`
   before you edit on your computer, because the test run saved a change to GitHub.
2. In **Settings > Secrets and variables > Actions > Variables**, add `SYNC_ENABLED` with the value
   `true`. This turns on the schedule.

New Reels are now uploaded as public. Videos already uploaded as private stay private; change those
in YouTube Studio.

To pause, change `SYNC_ENABLED` to `false`.

## Good to know

- `data/synced.json` is the upload history. Don't delete it, or Reels will be uploaded again.
- The workflow saves that file to GitHub, so always run `git pull` before you edit on your computer.
- The schedule is every 30 minutes, but GitHub may start a run late.
- Reels longer than `max_duration` (180 seconds) are skipped.
- The first line of the caption, without hashtags, becomes the title. The full caption becomes the
  description.
- Instagram may not hand over Reels with licensed music. Those are tried 10 times, then skipped.
  To try one again, delete its entry under `skipped_reels` in `data/synced.json`.

## If something fails

| Message in the log | What to do |
|---|---|
| `Missing GitHub Actions secret`, `Missing Instagram credential` or `Missing Actions variable` | Add the missing value from step 4. Check its spelling and tab. |
| `Official Instagram API returned HTTP ...` | Check `IG_ACCESS_TOKEN` and `IG_ACCOUNT_ID`. If they look right, generate a new token in step 2. |
| `IG_ACCOUNT_ID must be the numeric...` | Use the number from "Find the account ID", not the username. |
| `Unified Login token/account ID does not resolve to @...` | `username` in `config.yml` and `IG_ACCOUNT_ID` must belong to the same account. |
| `Upload paused` | Add `YOUTUBE_EXPECTED_CHANNEL_ID` on the **Variables** tab. It starts with `UC`. |
| `OAuth credentials authorize a different YouTube channel` | Run `setup_youtube.py` again, choose the right channel and update `YOUTUBE_REFRESH_TOKEN`. |
| `YouTube OAuth token could not be refreshed` | Run `setup_youtube.py` again and update `YOUTUBE_REFRESH_TOKEN`. |
| `Cannot verify authorized YouTube channel (HTTP 403)` | Check that YouTube Data API v3 is enabled in the Google project from step 3. |
| `client_user_mismatch` on Google's page | Sign in with the Google account that created the Personal mode project. |
| `Address already in use` from `setup_youtube.py` | Close the program that is using port 8080, then run it again. |
| Run is green but nothing was uploaded | The log says `Nothing to sync`. Check `since_date` and that the Reel is on the right account. |

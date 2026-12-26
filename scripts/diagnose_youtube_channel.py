"""Read-only check: which YouTube channel do the saved credentials belong to?

Never prints secrets and never uploads, edits or deletes videos.
"""

import os
import sys

from src.youtube import get_authenticated_service


def main():
    youtube = get_authenticated_service()
    try:
        result = youtube.channels().list(part="snippet", mine=True).execute()
    except Exception as exc:
        print(f"Channel lookup failed ({type(exc).__name__}). Run setup_youtube.py again.")
        sys.exit(1)

    channels = result.get("items", [])
    if not channels:
        print("These credentials have no YouTube channel.")
        sys.exit(1)
    for channel in channels:
        title = channel.get("snippet", {}).get("title", "(unnamed)")
        print(f"Authorized channel: {title} | ID: {channel.get('id')}")

    expected = os.environ.get("YOUTUBE_EXPECTED_CHANNEL_ID", "").strip()
    if expected not in {channel.get("id") for channel in channels}:
        print(f"Does NOT match YOUTUBE_EXPECTED_CHANNEL_ID ({expected or 'not set'}).")
        sys.exit(1)
    print("Matches YOUTUBE_EXPECTED_CHANNEL_ID.")


if __name__ == "__main__":
    main()

"""One-time Google sign-in. Run on your own computer (it opens a browser):

    python scripts/google_auth.py path/to/client_secret.json

It prints GOOGLE_CLIENT_ID, GOOGLE_CLIENT_SECRET and GOOGLE_REFRESH_TOKEN to save as GitHub secrets.
"""

import json
import sys

from google_auth_oauthlib.flow import InstalledAppFlow

SCOPES = [
    "https://www.googleapis.com/auth/gmail.readonly",
    "https://www.googleapis.com/auth/calendar.readonly",
]


def main() -> None:
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    path = sys.argv[1]
    flow = InstalledAppFlow.from_client_secrets_file(path, SCOPES)
    creds = flow.run_local_server(port=0, access_type="offline", prompt="consent")
    with open(path, encoding="utf-8") as f:
        info = json.load(f)
    info = info.get("installed") or info.get("web") or {}
    print("\nSave these as GitHub secrets (Settings > Secrets and variables > Actions):\n")
    print(f"GOOGLE_CLIENT_ID={info.get('client_id')}")
    print(f"GOOGLE_CLIENT_SECRET={info.get('client_secret')}")
    print(f"GOOGLE_REFRESH_TOKEN={creds.refresh_token}")


if __name__ == "__main__":
    main()

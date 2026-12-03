"""One-time Microsoft (Outlook) sign-in using a device code; works from any terminal:

    python scripts/microsoft_auth.py --client-id <your Azure app's Application (client) ID>

It prints MS_CLIENT_ID and MS_REFRESH_TOKEN to save as GitHub secrets.
"""

import argparse
import sys

import msal

SCOPES = ["Mail.Read", "Calendars.Read", "User.Read"]


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--client-id", required=True)
    parser.add_argument("--tenant", default="common", help="'common' works for personal and work accounts")
    args = parser.parse_args()

    app = msal.PublicClientApplication(args.client_id, authority=f"https://login.microsoftonline.com/{args.tenant}")
    flow = app.initiate_device_flow(scopes=SCOPES)
    if "user_code" not in flow:
        sys.exit(f"Could not start sign-in: {flow.get('error_description', flow)}")
    print(flow["message"])
    result = app.acquire_token_by_device_flow(flow)
    if "refresh_token" not in result:
        sys.exit(f"Sign-in failed: {result.get('error')}: {result.get('error_description')}")
    print("\nSave these as GitHub secrets (Settings > Secrets and variables > Actions):\n")
    print(f"MS_CLIENT_ID={args.client_id}")
    print(f"MS_REFRESH_TOKEN={result['refresh_token']}")


if __name__ == "__main__":
    main()

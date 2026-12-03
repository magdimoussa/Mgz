"""Daily briefing entry point.

    python -m assistant.main              # fetch, summarize, send to WhatsApp
    python -m assistant.main --dry-run    # fetch and summarize, print instead of sending
    python -m assistant.main --show-data  # also print what was fetched (no Claude call, no send)
"""

import argparse
import sys
import traceback
from datetime import datetime, time, timedelta, timezone

from .config import Config, load_config
from .models import Email, Event


def collect(cfg: Config, now: datetime) -> tuple[list[Email], list[Event], list[str]]:
    since = now - timedelta(hours=cfg.lookback_hours)
    local_today = now.astimezone(cfg.timezone).date()
    day_start = datetime.combine(local_today, time.min, tzinfo=cfg.timezone)
    window_end = day_start + timedelta(days=2)  # today + tomorrow

    emails: list[Email] = []
    events: list[Event] = []
    notes: list[str] = []

    if cfg.google_enabled:
        from . import google_source

        try:
            emails += google_source.fetch_emails(cfg, since)
        except Exception as exc:  # keep going with the other sources
            traceback.print_exc()
            notes.append(f"Gmail could not be read ({type(exc).__name__}).")
        try:
            events += google_source.fetch_events(cfg, day_start, window_end)
        except Exception as exc:
            traceback.print_exc()
            notes.append(f"Google Calendar could not be read ({type(exc).__name__}).")

    if cfg.microsoft_enabled:
        from . import microsoft_source

        try:
            token = microsoft_source.get_access_token(cfg)
            try:
                emails += microsoft_source.fetch_emails(cfg, token, since)
            except Exception as exc:
                traceback.print_exc()
                notes.append(f"Outlook mail could not be read ({type(exc).__name__}).")
            try:
                events += microsoft_source.fetch_events(cfg, token, day_start, window_end)
            except Exception as exc:
                traceback.print_exc()
                notes.append(f"Outlook calendar could not be read ({type(exc).__name__}).")
        except Exception as exc:
            traceback.print_exc()
            notes.append(f"Microsoft sign-in failed ({type(exc).__name__}); run scripts/microsoft_auth.py again.")

    return emails, events, notes


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Send a daily email + calendar briefing to WhatsApp.")
    parser.add_argument("--dry-run", action="store_true", help="print the briefing instead of sending it")
    parser.add_argument("--show-data", action="store_true", help="print the fetched data and stop")
    args = parser.parse_args(argv)

    cfg = load_config()
    if not (cfg.google_enabled or cfg.microsoft_enabled):
        print("No accounts configured. Set the GOOGLE_* and/or MS_* settings (see README).", file=sys.stderr)
        return 2

    now = datetime.now(timezone.utc)
    emails, events, notes = collect(cfg, now)
    print(f"Fetched {len(emails)} emails and {len(events)} events. Problems: {len(notes)}")

    if args.show_data:
        from .summarizer import render_inputs

        print(render_inputs(cfg, now, emails, events, notes))
        return 0

    # Even if every source failed we still send: a briefing that says "Gmail could not be
    # read" is how you find out a login expired.
    from .summarizer import summarize

    result = summarize(cfg, now, emails, events, notes)

    if args.dry_run:
        print("\n----- BRIEFING -----\n" + result.briefing)
        print("\n----- HEADLINE -----\n" + result.headline)
        return 0

    from .whatsapp import send_briefing

    send_briefing(cfg, result.briefing, result.headline)
    return 0


if __name__ == "__main__":
    sys.exit(main())

"""Sends the briefing to WhatsApp through Twilio.

WhatsApp only lets a business send free-form text within 24 hours of the user's last message to it.
Outside that window, only a pre-approved template can be sent. So:
  - window open  -> send the full briefing (split into WhatsApp-sized parts)
  - window closed -> send the approved template with the one-line headline, which asks the user to
                     reply; their reply reopens the window for the following days.
Replying anything (even a thumbs-up) to each morning's message keeps full briefings arriving.
"""

import json
from datetime import datetime, timedelta, timezone

from twilio.rest import Client

from .config import Config

MAX_PART = 1500  # Twilio's WhatsApp body limit is 1,600 characters; keep headroom.
WINDOW = timedelta(hours=23, minutes=45)


def split_message(text: str, limit: int = MAX_PART) -> list[str]:
    parts: list[str] = []
    current = ""
    for line in text.splitlines():
        while len(line) > limit:  # a single giant line: hard-wrap it
            if current:
                parts.append(current)
                current = ""
            parts.append(line[:limit])
            line = line[limit:]
        candidate = f"{current}\n{line}" if current else line
        if len(candidate) > limit:
            parts.append(current)
            current = line
        else:
            current = candidate
    if current.strip():
        parts.append(current)
    if len(parts) > 1:
        parts = [f"{p}\n({i}/{len(parts)})" for i, p in enumerate(parts, 1)]
    return parts


def _window_open(client: Client, cfg: Config, now: datetime) -> bool:
    last_inbound = client.messages.list(from_=cfg.whatsapp_to, to=cfg.twilio_whatsapp_from, limit=1)
    if not last_inbound or not last_inbound[0].date_sent:
        return False
    return now - last_inbound[0].date_sent < WINDOW


def send_briefing(cfg: Config, briefing: str, headline: str) -> list[str]:
    missing = [
        n
        for n, v in {
            "TWILIO_ACCOUNT_SID": cfg.twilio_account_sid,
            "TWILIO_AUTH_TOKEN": cfg.twilio_auth_token,
            "TWILIO_WHATSAPP_FROM": cfg.twilio_whatsapp_from,
            "WHATSAPP_TO": cfg.whatsapp_to,
        }.items()
        if not v
    ]
    if missing:
        raise RuntimeError(f"Missing WhatsApp settings: {', '.join(missing)}")

    client = Client(cfg.twilio_account_sid, cfg.twilio_auth_token)
    now = datetime.now(timezone.utc)

    if _window_open(client, cfg, now) or not cfg.twilio_content_sid:
        if not cfg.twilio_content_sid:
            print(
                "Note: no TWILIO_CONTENT_SID set. If you haven't messaged the WhatsApp number in the last "
                "24 hours, WhatsApp will reject this message (Twilio error 63016)."
            )
        sids = []
        for part in split_message(briefing):
            msg = client.messages.create(from_=cfg.twilio_whatsapp_from, to=cfg.whatsapp_to, body=part)
            sids.append(msg.sid)
        print(f"Sent full briefing in {len(sids)} part(s).")
        return sids

    msg = client.messages.create(
        from_=cfg.twilio_whatsapp_from,
        to=cfg.whatsapp_to,
        content_sid=cfg.twilio_content_sid,
        content_variables=json.dumps({"1": headline[:900]}),
    )
    print("24-hour window closed: sent the template message with the headline.")
    return [msg.sid]

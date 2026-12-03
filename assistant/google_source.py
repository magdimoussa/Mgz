"""Gmail + Google Calendar, read-only, using a stored OAuth refresh token."""

from datetime import date, datetime, time, timezone
from email.utils import parseaddr

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build

from .config import Config
from .models import Email, Event

SCOPES = [
    "https://www.googleapis.com/auth/gmail.readonly",
    "https://www.googleapis.com/auth/calendar.readonly",
]

_CATEGORY_LABELS = {
    "CATEGORY_PROMOTIONS": "Promotions",
    "CATEGORY_SOCIAL": "Social",
    "CATEGORY_UPDATES": "Updates",
    "CATEGORY_FORUMS": "Forums",
    "CATEGORY_PERSONAL": "Primary",
}


def _credentials(cfg: Config) -> Credentials:
    creds = Credentials(
        token=None,
        refresh_token=cfg.google_refresh_token,
        client_id=cfg.google_client_id,
        client_secret=cfg.google_client_secret,
        token_uri="https://oauth2.googleapis.com/token",
        scopes=SCOPES,
    )
    creds.refresh(Request())
    return creds


def _sender(raw: str) -> str:
    name, addr = parseaddr(raw)
    return f"{name} <{addr}>" if name and addr else (addr or raw)


def fetch_emails(cfg: Config, since: datetime) -> list[Email]:
    service = build("gmail", "v1", credentials=_credentials(cfg), cache_discovery=False)
    query = f"in:inbox after:{int(since.timestamp())}"
    ids: list[str] = []
    page_token = None
    while len(ids) < cfg.max_emails_per_account:
        resp = (
            service.users()
            .messages()
            .list(userId="me", q=query, maxResults=min(100, cfg.max_emails_per_account), pageToken=page_token)
            .execute()
        )
        ids += [m["id"] for m in resp.get("messages", [])]
        page_token = resp.get("nextPageToken")
        if not page_token:
            break

    emails: list[Email] = []
    for msg_id in ids[: cfg.max_emails_per_account]:
        msg = (
            service.users()
            .messages()
            .get(userId="me", id=msg_id, format="metadata", metadataHeaders=["From", "Subject"])
            .execute()
        )
        headers = {h["name"].lower(): h["value"] for h in msg.get("payload", {}).get("headers", [])}
        labels = set(msg.get("labelIds", []))
        category = next((v for k, v in _CATEGORY_LABELS.items() if k in labels), None)
        emails.append(
            Email(
                account="Gmail",
                sender=_sender(headers.get("from", "(unknown)")),
                subject=headers.get("subject", "(no subject)"),
                received=datetime.fromtimestamp(int(msg["internalDate"]) / 1000, tz=timezone.utc),
                preview=msg.get("snippet", ""),
                unread="UNREAD" in labels,
                important="IMPORTANT" in labels or "STARRED" in labels,
                category=category,
            )
        )
    return emails


def _parse_when(when: dict, tz) -> tuple[datetime, bool]:
    if "dateTime" in when:
        return datetime.fromisoformat(when["dateTime"].replace("Z", "+00:00")), False
    return datetime.combine(date.fromisoformat(when["date"]), time.min, tzinfo=tz), True


def fetch_events(cfg: Config, start: datetime, end: datetime) -> list[Event]:
    service = build("calendar", "v3", credentials=_credentials(cfg), cache_discovery=False)
    events: list[Event] = []
    for cal_id in cfg.google_calendar_ids:
        resp = (
            service.events()
            .list(
                calendarId=cal_id,
                timeMin=start.isoformat(),
                timeMax=end.isoformat(),
                singleEvents=True,
                orderBy="startTime",
                maxResults=100,
            )
            .execute()
        )
        for item in resp.get("items", []):
            if item.get("status") == "cancelled":
                continue
            me = next((a for a in item.get("attendees", []) if a.get("self")), None)
            if me and me.get("responseStatus") == "declined":
                continue
            s, all_day = _parse_when(item["start"], cfg.timezone)
            e, _ = _parse_when(item["end"], cfg.timezone)
            events.append(
                Event(
                    account="Google Calendar",
                    title=item.get("summary", "(no title)"),
                    start=s,
                    end=e,
                    all_day=all_day,
                    location=item.get("location") or item.get("hangoutLink"),
                    organizer=(item.get("organizer") or {}).get("email"),
                    response=me.get("responseStatus") if me else None,
                )
            )
    return events

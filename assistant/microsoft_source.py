"""Outlook mail + calendar (personal or work Microsoft account) through Microsoft Graph, read-only."""

from datetime import datetime, time, timezone

import msal
import requests

from .config import Config
from .models import Email, Event

GRAPH = "https://graph.microsoft.com/v1.0"
SCOPES = ["Mail.Read", "Calendars.Read", "User.Read"]


class MicrosoftAuthError(RuntimeError):
    pass


def get_access_token(cfg: Config) -> str:
    app = msal.PublicClientApplication(cfg.ms_client_id, authority=f"https://login.microsoftonline.com/{cfg.ms_tenant}")
    result = app.acquire_token_by_refresh_token(cfg.ms_refresh_token, scopes=SCOPES)
    if "access_token" not in result:
        raise MicrosoftAuthError(
            f"{result.get('error')}: {result.get('error_description')}. "
            "Re-run scripts/microsoft_auth.py and update the MS_REFRESH_TOKEN secret."
        )
    # Microsoft hands back a fresh refresh token on every use. Save it so the
    # GitHub workflow can rotate the secret and the login never lapses.
    new_rt = result.get("refresh_token")
    if new_rt and cfg.ms_refresh_token_out:
        with open(cfg.ms_refresh_token_out, "w", encoding="utf-8") as f:
            f.write(new_rt)
    return result["access_token"]


def _get(token: str, url: str, params: dict | None = None, headers: dict | None = None) -> dict:
    resp = requests.get(
        url,
        params=params,
        headers={"Authorization": f"Bearer {token}", **(headers or {})},
        timeout=30,
    )
    resp.raise_for_status()
    return resp.json()


def _graph_dt(value: str) -> datetime:
    # Graph returns 7 fractional digits ("2026-12-03T08:00:00.0000000"); Python takes 6.
    return datetime.fromisoformat(value[:26]).replace(tzinfo=timezone.utc)


def fetch_emails(cfg: Config, token: str, since: datetime) -> list[Email]:
    since_utc = since.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    data = _get(
        token,
        f"{GRAPH}/me/mailFolders/inbox/messages",
        params={
            "$filter": f"receivedDateTime ge {since_utc}",
            "$orderby": "receivedDateTime desc",
            "$select": "subject,from,receivedDateTime,bodyPreview,isRead,importance,flag",
            "$top": str(min(cfg.max_emails_per_account, 100)),
        },
    )
    emails = []
    for m in data.get("value", [])[: cfg.max_emails_per_account]:
        addr = (m.get("from") or {}).get("emailAddress", {})
        sender = f"{addr.get('name')} <{addr.get('address')}>" if addr.get("name") else addr.get("address", "(unknown)")
        emails.append(
            Email(
                account="Outlook",
                sender=sender,
                subject=m.get("subject") or "(no subject)",
                received=datetime.fromisoformat(m["receivedDateTime"].replace("Z", "+00:00")),
                preview=(m.get("bodyPreview") or "")[:300],
                unread=not m.get("isRead", True),
                important=m.get("importance") == "high" or (m.get("flag") or {}).get("flagStatus") == "flagged",
            )
        )
    return emails


def fetch_events(cfg: Config, token: str, start: datetime, end: datetime) -> list[Event]:
    data = _get(
        token,
        f"{GRAPH}/me/calendarView",
        params={
            "startDateTime": start.astimezone(timezone.utc).isoformat(),
            "endDateTime": end.astimezone(timezone.utc).isoformat(),
            "$select": "subject,start,end,isAllDay,location,organizer,responseStatus,isCancelled",
            "$orderby": "start/dateTime",
            "$top": "100",
        },
        headers={"Prefer": 'outlook.timezone="UTC"'},
    )
    events = []
    for ev in data.get("value", []):
        if ev.get("isCancelled") or (ev.get("responseStatus") or {}).get("response") == "declined":
            continue
        all_day = bool(ev.get("isAllDay"))
        s, e = _graph_dt(ev["start"]["dateTime"]), _graph_dt(ev["end"]["dateTime"])
        if all_day:  # all-day events are calendar dates, not instants
            s = datetime.combine(s.date(), time.min, tzinfo=cfg.timezone)
            e = datetime.combine(e.date(), time.min, tzinfo=cfg.timezone)
        events.append(
            Event(
                account="Outlook Calendar",
                title=ev.get("subject") or "(no title)",
                start=s,
                end=e,
                all_day=all_day,
                location=(ev.get("location") or {}).get("displayName") or None,
                organizer=((ev.get("organizer") or {}).get("emailAddress") or {}).get("address"),
                response=(ev.get("responseStatus") or {}).get("response"),
            )
        )
    return events

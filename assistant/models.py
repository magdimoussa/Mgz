"""Plain data shapes shared by every source, so the summarizer never cares where an item came from."""

from dataclasses import dataclass
from datetime import datetime


@dataclass
class Email:
    account: str  # e.g. "Gmail" or "Outlook"
    sender: str
    subject: str
    received: datetime
    preview: str
    unread: bool
    important: bool
    category: str | None = None  # Gmail tab (Promotions, Social, ...) when known


@dataclass
class Event:
    account: str
    title: str
    start: datetime
    end: datetime
    all_day: bool
    location: str | None = None
    organizer: str | None = None
    response: str | None = None  # accepted / tentative / needsAction ...

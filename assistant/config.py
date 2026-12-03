"""Settings, read from environment variables (GitHub Actions secrets in production, a .env file locally)."""

import os
from dataclasses import dataclass
from zoneinfo import ZoneInfo


def _env(name: str, default: str | None = None) -> str | None:
    value = os.environ.get(name, default)
    return value.strip() if isinstance(value, str) and value.strip() else default


def _load_dotenv(path: str = ".env") -> None:
    """Tiny .env loader for local runs; real environment variables always win."""
    if not os.path.exists(path):
        return
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, _, value = line.partition("=")
            os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


@dataclass
class Config:
    timezone: ZoneInfo
    owner_name: str
    lookback_hours: int
    max_emails_per_account: int

    # Google (Gmail + Calendar). Enabled when all three are set.
    google_client_id: str | None
    google_client_secret: str | None
    google_refresh_token: str | None
    google_calendar_ids: list[str]

    # Microsoft (Outlook mail + calendar). Enabled when both are set.
    ms_client_id: str | None
    ms_refresh_token: str | None
    ms_tenant: str
    ms_refresh_token_out: str | None  # where to write a rotated refresh token

    # Claude
    claude_model: str

    # Twilio WhatsApp
    twilio_account_sid: str | None
    twilio_auth_token: str | None
    twilio_whatsapp_from: str | None  # e.g. whatsapp:+14155238886
    whatsapp_to: str | None  # e.g. whatsapp:+201xxxxxxxxx
    twilio_content_sid: str | None  # approved template, used outside the 24h window

    @property
    def google_enabled(self) -> bool:
        return bool(self.google_client_id and self.google_client_secret and self.google_refresh_token)

    @property
    def microsoft_enabled(self) -> bool:
        return bool(self.ms_client_id and self.ms_refresh_token)


def _whatsapp_addr(value: str | None) -> str | None:
    if value and not value.startswith("whatsapp:"):
        return f"whatsapp:{value}"
    return value


def load_config() -> Config:
    _load_dotenv()
    return Config(
        timezone=ZoneInfo(_env("TIMEZONE", "Africa/Cairo")),
        owner_name=_env("OWNER_NAME", "there"),
        lookback_hours=int(_env("LOOKBACK_HOURS", "24")),
        max_emails_per_account=int(_env("MAX_EMAILS_PER_ACCOUNT", "60")),
        google_client_id=_env("GOOGLE_CLIENT_ID"),
        google_client_secret=_env("GOOGLE_CLIENT_SECRET"),
        google_refresh_token=_env("GOOGLE_REFRESH_TOKEN"),
        google_calendar_ids=[c.strip() for c in _env("GOOGLE_CALENDAR_IDS", "primary").split(",") if c.strip()],
        ms_client_id=_env("MS_CLIENT_ID"),
        ms_refresh_token=_env("MS_REFRESH_TOKEN"),
        ms_tenant=_env("MS_TENANT", "common"),
        ms_refresh_token_out=_env("MS_REFRESH_TOKEN_OUT"),
        claude_model=_env("CLAUDE_MODEL", "claude-opus-5-5"),
        twilio_account_sid=_env("TWILIO_ACCOUNT_SID"),
        twilio_auth_token=_env("TWILIO_AUTH_TOKEN"),
        twilio_whatsapp_from=_whatsapp_addr(_env("TWILIO_WHATSAPP_FROM")),
        whatsapp_to=_whatsapp_addr(_env("WHATSAPP_TO")),
        twilio_content_sid=_env("TWILIO_CONTENT_SID"),
    )

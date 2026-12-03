import os
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

os.environ.setdefault("TIMEZONE", "Africa/Cairo")

from assistant.config import load_config  # noqa: E402
from assistant.microsoft_source import _graph_dt  # noqa: E402
from assistant.models import Email, Event  # noqa: E402
from assistant.summarizer import render_inputs  # noqa: E402
from assistant.whatsapp import MAX_PART, split_message  # noqa: E402


def test_short_message_is_one_part():
    assert split_message("hello\nworld") == ["hello\nworld"]


def test_long_message_splits_on_lines_and_numbers_parts():
    text = "\n".join(f"- item {i} " + "x" * 80 for i in range(60))
    parts = split_message(text)
    assert len(parts) > 1
    assert all(len(p) <= MAX_PART + 10 for p in parts)
    assert parts[0].endswith(f"(1/{len(parts)})")
    rejoined = "\n".join(p.rsplit("\n", 1)[0] for p in parts)
    assert rejoined == text


def test_giant_line_is_hard_wrapped():
    parts = split_message("y" * 4000)
    assert len(parts) == 3
    assert all(len(p) <= MAX_PART + 10 for p in parts)


def test_graph_datetime_with_seven_fraction_digits():
    dt = _graph_dt("2026-12-03T08:30:00.0000000")
    assert dt == datetime(2026, 12, 3, 8, 30, tzinfo=timezone.utc)


def test_render_inputs_uses_local_time_and_marks_flags():
    cfg = load_config()
    cairo = ZoneInfo("Africa/Cairo")
    now = datetime(2026, 12, 3, 6, 0, tzinfo=timezone.utc)
    emails = [
        Email("Gmail", "Boss <boss@x.com>", "Q4 numbers", now - timedelta(hours=2), "Need by noon", True, True),
        Email("Outlook", "Shop <deals@y.com>", "Sale!", now - timedelta(hours=5), "50% off", False, False, "Promotions"),
    ]
    events = [Event("Outlook Calendar", "Standup", datetime(2026, 12, 3, 7, 0, tzinfo=timezone.utc),
                    datetime(2026, 12, 3, 7, 15, tzinfo=timezone.utc), False, response="accepted")]
    text = render_inputs(cfg, now, emails, events, ["Gmail could not be read (HttpError)."])
    assert "Thu 03 Dec 09:00-09:15 | Standup" in text  # 07:00 UTC is 09:00 Cairo
    assert 'flags="UNREAD,IMPORTANT"' in text
    assert "tab:Promotions" in text
    assert "Gmail could not be read" in text
    assert text.index("Q4 numbers") < text.index("Sale!")  # newest first
    assert now.astimezone(cairo).hour == 8

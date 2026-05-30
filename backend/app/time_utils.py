from __future__ import annotations

from datetime import datetime, timedelta


def parse_time(value: str) -> datetime:
    """Parse HH:MM (24-hour) into a datetime anchor on an arbitrary day."""
    value = value.strip()
    for fmt in ("%H:%M", "%H:%M:%S"):
        try:
            parsed = datetime.strptime(value, fmt)
            return parsed.replace(year=2000, month=1, day=1)
        except ValueError:
            continue
    raise ValueError(f"Invalid time format: {value!r}. Expected HH:MM (24-hour).")


def format_time(dt: datetime) -> str:
    return dt.strftime("%H:%M")


def minutes_between(start: datetime, end: datetime) -> int:
    return int((end - start).total_seconds() // 60)


def add_minutes(dt: datetime, minutes: int) -> datetime:
    return dt + timedelta(minutes=minutes)

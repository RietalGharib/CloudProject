"""Time helpers. The database stores UTC (timestamptz); pages show lab local time."""
from datetime import date, datetime, time, timedelta, timezone
from zoneinfo import ZoneInfo

from flask import current_app

WEEKDAY_NAMES = {1: "Monday", 2: "Tuesday", 3: "Wednesday", 4: "Thursday", 5: "Friday", 6: "Saturday", 7: "Sunday"}


def lab_tz():
    return ZoneInfo(current_app.config["APP_TIMEZONE"])


def now_utc():
    return datetime.now(timezone.utc)


def local_today():
    return now_utc().astimezone(lab_tz()).date()


def at_local(day: date, t: time, tz) -> datetime:
    return datetime.combine(day, t, tzinfo=tz)


def local_day_bounds(day: date, tz):
    """[start, end) of a lab-local calendar day as aware datetimes."""
    return at_local(day, time(0), tz), at_local(day + timedelta(days=1), time(0), tz)


def parse_date(value, default):
    try:
        return date.fromisoformat(value) if value else default
    except ValueError:
        return default


def parse_time(value):
    """'HH:MM' -> time, or None if missing/invalid."""
    try:
        return time.fromisoformat(value) if value else None
    except ValueError:
        return None

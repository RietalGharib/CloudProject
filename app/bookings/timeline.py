"""Positions for the horizontal day timelines on the booking and schedule pages.

Everything is computed server-side as left/width percentages, so the pages
need no JavaScript.
"""
from datetime import datetime, time, timedelta

DEFAULT_HOURS = (8, 18)


def hour_span(window_groups, default=DEFAULT_HOURS):
    """(first_hour, last_hour) covering every opening window, rounded out to whole hours."""
    windows = [w for group in window_groups for w in group]
    if not windows:
        return default
    first = min(w["opens_at"] for w in windows).hour
    last = max(w["closes_at"].hour + (1 if w["closes_at"].minute else 0) for w in windows)
    return first, max(last, first + 1)


class Timeline:
    def __init__(self, day, tz, first_hour, last_hour):
        self.day = day
        self.tz = tz
        self.start = datetime.combine(day, time(first_hour), tz)
        self.end = datetime.combine(day, time(0), tz) + timedelta(hours=last_hour)
        self._seconds = (self.end - self.start).total_seconds()
        self.ticks = [
            {"label": f"{h:02d}:00", "left": self._percent(datetime.combine(day, time(0), tz) + timedelta(hours=h))}
            for h in range(first_hour, last_hour + 1)
        ]

    def _percent(self, moment):
        return round((moment - self.start).total_seconds() / self._seconds * 100, 3)

    def place(self, starts_at, ends_at):
        """{'left', 'width'} in percent, clipped to the visible hours; None if fully outside."""
        start, end = max(starts_at, self.start), min(ends_at, self.end)
        if end <= start:
            return None
        return {"left": self._percent(start), "width": round(self._percent(end) - self._percent(start), 3)}

    def place_window(self, window):
        return self.place(
            datetime.combine(self.day, window["opens_at"], self.tz),
            datetime.combine(self.day, window["closes_at"], self.tz),
        )

    def now_marker(self, now):
        return self._percent(now) if self.start <= now <= self.end else None


def slot_options(day, tz, windows, bookings, now, step_minutes=15):
    """Start and end <select> options for one device on one day.

    A start time is disabled when an existing booking covers the 15 minutes
    after it or when it has already passed. The server re-checks everything;
    this only spares students obvious errors.
    """
    step = timedelta(minutes=step_minutes)
    starts, ends = [], []
    for w in windows:
        t = datetime.combine(day, w["opens_at"], tz)
        close = datetime.combine(day, w["closes_at"], tz)
        while t < close:
            taken = any(b["starts_at"] < t + step and t < b["ends_at"] for b in bookings)
            starts.append({"value": f"{t:%H:%M}", "disabled": taken or t <= now, "taken": taken})
            ends.append({"value": f"{t + step:%H:%M}"})
            t += step
    return starts, ends

"""Technician lab schedule (task 1.7): every device's bookings by day or week."""
from datetime import timedelta

from flask import Blueprint, flash, g, redirect, render_template, request, url_for

from app import db
from app.auth import role_required
from app.bookings import service
from app.bookings.timeline import Timeline, hour_span
from app.errors import RuleViolation
from app.security import safe_next
from app.timeutil import lab_tz, local_day_bounds, local_today, now_utc, parse_date

bp = Blueprint("technician", __name__, url_prefix="/technician")


@bp.get("/schedule")
@role_required("technician")
def schedule():
    tz, now, today = lab_tz(), now_utc(), local_today()
    day = parse_date(request.args.get("date"), today)
    view = "week" if request.args.get("view") == "week" else "day"
    equipment_id = request.args.get("equipment", type=int)
    include_cancelled = request.args.get("cancelled") == "1"

    with db.transaction() as conn:
        devices = service.active_equipment(conn)
        shown = [d for d in devices if equipment_id in (None, d["id"])]
        if view == "day":
            days = [day]
            windows = service.windows_for_all(conn, day.isoweekday())
        else:
            week_start = day - timedelta(days=day.isoweekday() % 7)   # lab week runs Sunday-Saturday
            days = [week_start + timedelta(days=i) for i in range(7)]
            windows = {}
        range_start, range_end = local_day_bounds(days[0], tz)[0], local_day_bounds(days[-1], tz)[1]
        bookings = service.bookings_in_range(conn, range_start, range_end, equipment_id=equipment_id,
                                             include_cancelled=include_cancelled)

    confirmed = [b for b in bookings if b["status"] == "confirmed"]
    context = dict(
        view=view, day=day, today=today, days=days, devices=devices, shown=shown,
        equipment_id=equipment_id, include_cancelled=include_cancelled, bookings=bookings,
        step=timedelta(days=1 if view == "day" else 7),
        summary=_summary(confirmed, now, today in days),
    )
    if view == "day":
        timeline = Timeline(day, tz, *hour_span([windows.get(d["id"], []) for d in shown]))
        context.update(timeline=timeline, now_left=timeline.now_marker(now),
                       rows=[_day_row(d, windows.get(d["id"], []), confirmed, timeline, now) for d in shown])
    else:
        context.update(week_cells=_week_cells(shown, days, confirmed, tz))
    return render_template("technician/schedule.html", **context)


@bp.post("/bookings/<int:booking_id>/cancel")
@role_required("technician")
def cancel(booking_id):
    back = safe_next(request.form.get("next"), url_for("technician.schedule"))
    try:
        with db.transaction() as conn:
            service.cancel_booking(conn, booking_id=booking_id, actor=g.user,
                                   reason=request.form.get("reason"), now=now_utc())
    except RuleViolation as error:
        flash(str(error), "error")
    else:
        flash("Booking cancelled. The student will see your reason on their bookings page.", "success")
    return redirect(back)


def _day_row(device, windows, bookings, timeline, now):
    own = [b for b in bookings if b["equipment_id"] == device["id"]]
    blocks = []
    for b in own:
        spot = timeline.place(b["starts_at"], b["ends_at"])
        if spot:
            blocks.append({**spot, "booking": b, "live": b["starts_at"] <= now < b["ends_at"]})
    return {
        "device": device,
        "windows": [p for p in (timeline.place_window(w) for w in windows) if p],
        "closed": not windows,
        "blocks": blocks,
    }


def _week_cells(devices, days, bookings, tz):
    cells = {(d["id"], day): [] for d in devices for day in days}
    for b in bookings:
        key = (b["equipment_id"], b["starts_at"].astimezone(tz).date())
        if key in cells:
            cells[key].append(b)
    return cells


def _summary(confirmed, now, showing_today):
    in_use = {b["equipment_id"] for b in confirmed if b["starts_at"] <= now < b["ends_at"]}
    upcoming = [b for b in confirmed if b["starts_at"] > now]
    return {
        "total": len(confirmed),
        "students": len({b["user_id"] for b in confirmed}),
        "in_use_now": len(in_use) if showing_today else None,
        "next": upcoming[0] if upcoming else None,
    }

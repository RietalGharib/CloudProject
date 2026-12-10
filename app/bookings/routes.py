"""Student booking pages (task 1.6): book a slot, list and cancel bookings."""
from datetime import timedelta

from flask import Blueprint, flash, g, redirect, render_template, request, url_for

from app import db
from app.auth import role_required
from app.bookings import service
from app.bookings.timeline import Timeline, hour_span, slot_options
from app.errors import RuleViolation
from app.timeutil import WEEKDAY_NAMES, at_local, lab_tz, local_today, now_utc, parse_date, parse_time

bp = Blueprint("bookings", __name__)


@bp.get("/bookings/new")
@role_required("student")
def new():
    tz, now, today = lab_tz(), now_utc(), local_today()
    max_day = today + timedelta(days=service.MAX_DAYS_AHEAD)
    day = min(max(parse_date(request.args.get("date"), today), today), max_day)
    requested_id = request.args.get("equipment", type=int)

    with db.transaction() as conn:
        devices = service.equipment_for_student(conn, g.user["id"])
        selected = next((d for d in devices if d["id"] == requested_id), devices[0] if devices else None)
        windows, day_bookings, open_days = [], [], []
        if selected:
            open_days = service.open_weekdays(conn, selected["id"])
            if "date" not in request.args:
                day = _next_open_day(today, open_days)
            windows = service.windows_for_weekday(conn, selected["id"], day.isoweekday())
            day_bookings = service.bookings_on_day(conn, day, tz, equipment_id=selected["id"])

    timeline = Timeline(day, tz, *hour_span([windows]))
    placed_windows = [p for p in (timeline.place_window(w) for w in windows) if p]
    placed_bookings = []
    for b in day_bookings:
        spot = timeline.place(b["starts_at"], b["ends_at"])
        if spot:
            placed_bookings.append({**spot, "mine": b["user_id"] == g.user["id"],
                                    "starts_at": b["starts_at"], "ends_at": b["ends_at"]})
    start_options, end_options = slot_options(day, tz, windows, day_bookings, now)

    return render_template(
        "bookings/new.html",
        devices=devices, selected=selected, day=day, today=today, max_day=max_day,
        weekday_name=WEEKDAY_NAMES[day.isoweekday()], open_days=[WEEKDAY_NAMES[d] for d in open_days],
        windows=windows, day_bookings=day_bookings, timeline=timeline,
        placed_windows=placed_windows, placed_bookings=placed_bookings,
        now_left=timeline.now_marker(now), start_options=start_options, end_options=end_options,
        pre_start=request.args.get("start"), pre_end=request.args.get("end"),
        prev_day=day - timedelta(days=1), next_day=day + timedelta(days=1),
    )


def _next_open_day(today, open_weekdays):
    """Today if the device opens today, else the next day it does (looking one week ahead)."""
    for offset in range(7):
        day = today + timedelta(days=offset)
        if day.isoweekday() in open_weekdays:
            return day
    return today


@bp.post("/bookings")
@role_required("student")
def create():
    tz = lab_tz()
    form = request.form
    equipment_id = form.get("equipment_id", type=int)
    day = parse_date(form.get("date"), None)
    start, end = parse_time(form.get("start")), parse_time(form.get("end"))
    back = url_for("bookings.new", equipment=equipment_id, date=day.isoformat() if day else None,
                   start=form.get("start"), end=form.get("end"))
    if not (equipment_id and day and start and end):
        flash("Choose a device, a date, a start time and an end time.", "error")
        return redirect(back)
    try:
        with db.transaction() as conn:
            booking_id = service.create_booking(
                conn, user_id=g.user["id"], equipment_id=equipment_id,
                starts_at=at_local(day, start, tz), ends_at=at_local(day, end, tz),
                purpose=form.get("purpose"), tz=tz, now=now_utc(),
            )
    except RuleViolation as error:
        flash(str(error), "error")
        return redirect(back)
    flash(f"Booking confirmed for {day:%a} {day.day} {day:%b}, {start:%H:%M}-{end:%H:%M}.", "success")
    return redirect(url_for("bookings.mine", highlight=booking_id))


@bp.get("/bookings")
@role_required("student")
def mine():
    with db.transaction() as conn:
        upcoming, history = service.bookings_for_user(conn, g.user["id"], now_utc())
    return render_template("bookings/mine.html", upcoming=upcoming, history=history,
                           highlight=request.args.get("highlight", type=int))


@bp.post("/bookings/<int:booking_id>/cancel")
@role_required("student")
def cancel(booking_id):
    try:
        with db.transaction() as conn:
            service.cancel_booking(conn, booking_id=booking_id, actor=g.user, reason=None, now=now_utc())
    except RuleViolation as error:
        flash(str(error), "error")
    else:
        flash("Booking cancelled. The slot is free for others now.", "success")
    return redirect(url_for("bookings.mine"))

"""Small JSON API for bookings, used by curl-based tests (T1) and scripts.

Uses the same session cookie as the web pages; POST requests must send the
CSRF token in the X-CSRF-Token header.
"""
from datetime import datetime

from flask import Blueprint, g, jsonify, request

from app import db
from app.bookings import service
from app.errors import RuleViolation
from app.timeutil import lab_tz, local_today, now_utc, parse_date

bp = Blueprint("bookings_api", __name__, url_prefix="/api")


@bp.before_request
def require_login():
    if g.user is None:
        return jsonify(error="Sign in first."), 401


@bp.get("/equipment/<int:equipment_id>/schedule")
def schedule(equipment_id):
    tz = lab_tz()
    day = parse_date(request.args.get("date"), local_today())
    with db.transaction() as conn:
        windows = service.windows_for_weekday(conn, equipment_id, day.isoweekday())
        bookings = service.bookings_on_day(conn, day, tz, equipment_id=equipment_id)
    is_technician = g.user["role"] == "technician"
    return jsonify(
        equipment_id=equipment_id,
        date=day.isoformat(),
        timezone=str(tz),
        windows=[{"opens_at": f"{w['opens_at']:%H:%M}", "closes_at": f"{w['closes_at']:%H:%M}"} for w in windows],
        bookings=[
            {
                "id": b["id"],
                "starts_at": b["starts_at"].isoformat(),
                "ends_at": b["ends_at"].isoformat(),
                "mine": b["user_id"] == g.user["id"],
                # Students see that a slot is taken, not who took it.
                **({"student": b["student_name"]} if is_technician else {}),
            }
            for b in bookings
        ],
    )


@bp.post("/bookings")
def create():
    if g.user["role"] != "student":
        return jsonify(error="Only students can book equipment."), 403
    body = request.get_json(silent=True) or {}
    try:
        starts_at = datetime.fromisoformat(body["starts_at"])
        ends_at = datetime.fromisoformat(body["ends_at"])
        equipment_id = int(body["equipment_id"])
    except (KeyError, TypeError, ValueError):
        return jsonify(error="Send equipment_id, starts_at and ends_at (ISO 8601 with a UTC offset)."), 400
    if starts_at.tzinfo is None or ends_at.tzinfo is None:
        return jsonify(error="starts_at and ends_at need a UTC offset, e.g. 2026-12-07T10:00:00+02:00."), 400
    try:
        with db.transaction() as conn:
            booking_id = service.create_booking(
                conn, user_id=g.user["id"], equipment_id=equipment_id, starts_at=starts_at, ends_at=ends_at,
                purpose=body.get("purpose"), tz=lab_tz(), now=now_utc(),
            )
    except RuleViolation as error:
        return jsonify(error=str(error)), error.http_status
    return jsonify(id=booking_id), 201

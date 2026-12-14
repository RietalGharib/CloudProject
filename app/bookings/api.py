"""Small JSON API for bookings, used by curl-based tests (T1), scripts and the
MCP server (bonus).

Two ways to sign in:
  * the web session cookie; POST requests then need the CSRF token in the
    X-CSRF-Token header, or
  * "Authorization: Bearer <token>" with a personal API token
    (app/api_tokens.py); no CSRF token needed.
Either way the request acts as that user, with that user's role.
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
        return jsonify(error="Sign in first, or send a valid API token."), 401, {"WWW-Authenticate": "Bearer"}


def _iso(moment):
    """ISO 8601 in the lab's time zone (e.g. 14:30+02:00, not 12:30+00:00): the
    same instant, but the clock time matches what people see, so AI clients
    reading these values don't report UTC times as local ones."""
    return moment.astimezone(lab_tz()).isoformat() if moment is not None else None


@bp.get("/me")
def me():
    return jsonify(id=g.user["id"], email=g.user["email"], full_name=g.user["full_name"], role=g.user["role"])


@bp.get("/equipment")
def equipment():
    """Active devices. Students also get their SOP status for each device."""
    with db.transaction() as conn:
        if g.user["role"] == "student":
            rows = service.equipment_for_student(conn, g.user["id"])
        else:
            rows = service.active_equipment(conn)
    return jsonify(equipment=[
        {
            "id": r["id"], "name": r["name"], "category": r["category"], "location": r["location"],
            **({
                "description": r["description"],
                "max_booking_minutes": r["max_booking_minutes"],
                # none | acknowledged | stale (only an older version acknowledged) | required
                "sop_state": r["sop_state"],
                "sop_title": r["sop_title"],
                "sop_version": r["version_number"],
            } if "sop_state" in r else {}),
        }
        for r in rows
    ])


@bp.get("/bookings/mine")
def my_bookings():
    if g.user["role"] != "student":
        return jsonify(error="Only students have bookings. Technicians use the lab schedule."), 403
    with db.transaction() as conn:
        upcoming, history = service.bookings_for_user(conn, g.user["id"], now_utc())

    def view(b):
        return {
            "id": b["id"], "equipment": b["equipment_name"], "location": b["location"],
            "starts_at": _iso(b["starts_at"]), "ends_at": _iso(b["ends_at"]), "purpose": b["purpose"],
            "status": b["status"], "cancel_reason": b["cancel_reason"],
        }

    return jsonify(upcoming=[view(b) for b in upcoming], history=[view(b) for b in history[:20]])


@bp.post("/bookings/<int:booking_id>/cancel")
def cancel(booking_id):
    body = request.get_json(silent=True) or {}
    reason = body.get("reason")
    if reason is not None and (not isinstance(reason, str) or len(reason) > 500):
        return jsonify(error="reason must be text of at most 500 characters."), 400
    try:
        with db.transaction() as conn:
            service.cancel_booking(conn, booking_id=booking_id, actor=g.user, reason=reason, now=now_utc())
    except RuleViolation as error:
        return jsonify(error=str(error)), error.http_status
    return jsonify(id=booking_id, status="cancelled")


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
                "starts_at": _iso(b["starts_at"]),
                "ends_at": _iso(b["ends_at"]),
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
    purpose = body.get("purpose")
    if purpose is not None and not isinstance(purpose, str):
        return jsonify(error="purpose must be text."), 400
    if starts_at.tzinfo is None or ends_at.tzinfo is None:
        return jsonify(error="starts_at and ends_at need a UTC offset, e.g. 2026-12-07T10:00:00+02:00."), 400
    try:
        with db.transaction() as conn:
            booking_id = service.create_booking(
                conn, user_id=g.user["id"], equipment_id=equipment_id, starts_at=starts_at, ends_at=ends_at,
                purpose=purpose, tz=lab_tz(), now=now_utc(),
            )
    except RuleViolation as error:
        return jsonify(error=str(error)), error.http_status
    return jsonify(id=booking_id), 201

"""Booking rules (task 1.4) and the queries behind the booking pages.

Overlap is prevented in three layers (measured in
docs/decisions/D4-booking-conflict-enforcement.md):
  1. create_booking() locks the device's equipment row (FOR UPDATE), so
     requests for the SAME device are processed one at a time. Without this,
     simultaneous conflicting INSERTs make PostgreSQL's exclusion-constraint
     check deadlock, and one request fails after a 1-second wait.
  2. find_conflicts() then looks for an overlapping booking, so the student
     gets a useful message ("overlaps 10:00-11:00").
  3. The no_overlapping_bookings exclusion constraint in db/schema.sql is the
     final guarantee, even for code or manual SQL that skips steps 1 and 2.

Every function takes an open connection and runs inside the caller's
transaction, so routes and tests decide when to commit.
"""
from datetime import timedelta

from psycopg import errors

from app.errors import Forbidden, NotFound, RuleViolation
from app.sop_gate.service import require_current_acknowledgement
from app.timeutil import WEEKDAY_NAMES, local_day_bounds

SLOT_MINUTES = 15            # bookings start and end on a 15-minute grid
MAX_DAYS_AHEAD = 60          # how far ahead students may book
MAX_PURPOSE_CHARS = 500


class InvalidSlot(RuleViolation):
    pass


class EquipmentUnavailable(RuleViolation):
    pass


class OutsideAvailability(RuleViolation):
    pass


class BookingConflict(RuleViolation):
    http_status = 409

    def __init__(self, conflicts, tz):
        self.conflicts = conflicts
        spans = ", ".join(
            f"{c['starts_at'].astimezone(tz):%H:%M}-{c['ends_at'].astimezone(tz):%H:%M}" for c in conflicts
        )
        if spans:
            message = f"That time overlaps an existing booking ({spans}). Choose a slot outside it."
        else:
            message = "Someone booked an overlapping slot a moment ago. Please choose another time."
        super().__init__(message)


# --------------------------------------------------------------------------- rules

def create_booking(conn, *, user_id, equipment_id, starts_at, ends_at, purpose, tz, now):
    """Validate and insert a confirmed booking. Returns the new booking id.

    starts_at / ends_at must be timezone-aware. tz is the lab time zone that
    availability windows are written in. now is injected for testability.
    """
    _check_slot_shape(starts_at, ends_at, tz, now)
    purpose = (purpose or "").strip() or None
    if purpose and len(purpose) > MAX_PURPOSE_CHARS:
        raise InvalidSlot(f"Keep the purpose under {MAX_PURPOSE_CHARS} characters.")
    # Layer 1: one booking transaction per device at a time (held until commit).
    equipment = conn.execute(
        "SELECT id, name, max_booking_minutes, is_active FROM equipment WHERE id = %s FOR UPDATE",
        (equipment_id,),
    ).fetchone()
    if equipment is None:
        raise NotFound("That device does not exist.")
    if not equipment["is_active"]:
        raise EquipmentUnavailable(f"{equipment['name']} is out of service and cannot be booked.")
    minutes = int((ends_at - starts_at).total_seconds() // 60)
    if minutes > equipment["max_booking_minutes"]:
        raise InvalidSlot(
            f"{equipment['name']} can be booked for at most {equipment['max_booking_minutes']} minutes at a time."
        )
    _check_availability(conn, equipment_id, starts_at, ends_at, tz)
    sop_version = require_current_acknowledgement(conn, user_id=user_id, equipment_id=equipment_id)

    conflicts = find_conflicts(conn, equipment_id, starts_at, ends_at)     # layer 2
    if conflicts:
        raise BookingConflict(conflicts, tz)
    try:
        # Layer 3 fires here only if something bypassed layers 1-2. The
        # savepoint keeps the outer transaction usable to report the clash.
        with conn.transaction():
            row = conn.execute(
                """
                INSERT INTO bookings (equipment_id, user_id, sop_version_id, slot, purpose)
                VALUES (%s, %s, %s, tstzrange(%s, %s, '[)'), %s)
                RETURNING id
                """,
                (equipment_id, user_id, sop_version["id"], starts_at, ends_at, purpose),
            ).fetchone()
    except errors.ExclusionViolation:
        raise BookingConflict(find_conflicts(conn, equipment_id, starts_at, ends_at), tz) from None
    return row["id"]


def find_conflicts(conn, equipment_id, starts_at, ends_at):
    return conn.execute(
        """
        SELECT id, user_id, lower(slot) AS starts_at, upper(slot) AS ends_at
        FROM bookings
        WHERE equipment_id = %s
          AND status = 'confirmed'
          AND slot && tstzrange(%s, %s, '[)')
        ORDER BY lower(slot)
        """,
        (equipment_id, starts_at, ends_at),
    ).fetchall()


def cancel_booking(conn, *, booking_id, actor, reason, now):
    """Cancel a confirmed booking.

    Students may cancel their own bookings before they start. Technicians may
    cancel any booking but must give a reason, which the student then sees.
    """
    booking = conn.execute(
        "SELECT id, user_id, status::text AS status, lower(slot) AS starts_at FROM bookings WHERE id = %s FOR UPDATE",
        (booking_id,),
    ).fetchone()
    if booking is None:
        raise NotFound("That booking does not exist.")
    reason = (reason or "").strip() or None
    if actor["role"] == "technician":
        if reason is None:
            raise RuleViolation("Give a reason so the student knows why their booking was cancelled.")
    elif booking["user_id"] != actor["id"]:
        raise Forbidden("You can only cancel your own bookings.")
    elif booking["starts_at"] <= now:
        raise RuleViolation("This booking has already started, so it can no longer be cancelled.")
    if booking["status"] != "confirmed":
        raise RuleViolation("This booking is already cancelled.")
    conn.execute(
        """
        UPDATE bookings
        SET status = 'cancelled', cancelled_at = %s, cancelled_by = %s, cancel_reason = %s
        WHERE id = %s
        """,
        (now, actor["id"], reason, booking_id),
    )


def _check_slot_shape(starts_at, ends_at, tz, now):
    if starts_at.tzinfo is None or ends_at.tzinfo is None:
        raise ValueError("starts_at and ends_at must be timezone-aware")
    if ends_at <= starts_at:
        raise InvalidSlot("The end time must be after the start time.")
    for moment in (starts_at.astimezone(tz), ends_at.astimezone(tz)):
        if moment.minute % SLOT_MINUTES or moment.second or moment.microsecond:
            raise InvalidSlot(f"Bookings start and end on {SLOT_MINUTES}-minute steps (e.g. 10:00, 10:15).")
    if starts_at <= now:
        raise InvalidSlot("That time has already passed. Choose a future slot.")
    if starts_at > now + timedelta(days=MAX_DAYS_AHEAD):
        raise InvalidSlot(f"Bookings can be made up to {MAX_DAYS_AHEAD} days ahead.")


def _check_availability(conn, equipment_id, starts_at, ends_at, tz):
    local_start, local_end = starts_at.astimezone(tz), ends_at.astimezone(tz)
    if local_start.date() != local_end.date():
        raise OutsideAvailability("A booking must start and end on the same day.")
    weekday = local_start.isoweekday()
    windows = windows_for_weekday(conn, equipment_id, weekday)
    if any(w["opens_at"] <= local_start.time() and local_end.time() <= w["closes_at"] for w in windows):
        return
    day_name = WEEKDAY_NAMES[weekday]
    if not windows:
        raise OutsideAvailability(f"This device is not available for booking on {day_name}s.")
    hours = ", ".join(f"{w['opens_at']:%H:%M}-{w['closes_at']:%H:%M}" for w in windows)
    raise OutsideAvailability(f"On {day_name}s this device can only be booked within {hours}.")


# ----------------------------------------------------------------- page queries

def windows_for_weekday(conn, equipment_id, weekday):
    return conn.execute(
        """
        SELECT opens_at, closes_at FROM equipment_availability
        WHERE equipment_id = %s AND weekday = %s
        ORDER BY opens_at
        """,
        (equipment_id, weekday),
    ).fetchall()


def open_weekdays(conn, equipment_id):
    """ISO weekday numbers the device opens on, in lab-week order (Sunday first)."""
    rows = conn.execute(
        "SELECT DISTINCT weekday FROM equipment_availability WHERE equipment_id = %s",
        (equipment_id,),
    ).fetchall()
    return sorted((r["weekday"] for r in rows), key=lambda d: d % 7)


def equipment_for_student(conn, user_id):
    """Active devices with the student's SOP status for each.

    sop_state is one of: none (no SOP published), acknowledged, stale
    (acknowledged an older version only), required (never acknowledged).
    """
    return conn.execute(
        """
        SELECT e.id, e.name, e.category, e.location, e.description, e.max_booking_minutes,
               s.id AS sop_version_id, s.version_number, s.title AS sop_title, s.uploaded_at AS sop_uploaded_at,
               a.acknowledged_at,
               CASE
                   WHEN s.id IS NULL THEN 'none'
                   WHEN a.user_id IS NOT NULL THEN 'acknowledged'
                   WHEN EXISTS (
                       SELECT 1 FROM sop_acknowledgements a2
                       JOIN sop_versions s2 ON s2.id = a2.sop_version_id
                       WHERE a2.user_id = %(uid)s AND s2.equipment_id = e.id
                   ) THEN 'stale'
                   ELSE 'required'
               END AS sop_state
        FROM equipment e
        LEFT JOIN sop_versions s ON s.equipment_id = e.id AND s.is_active
        LEFT JOIN sop_acknowledgements a ON a.sop_version_id = s.id AND a.user_id = %(uid)s
        WHERE e.is_active
        ORDER BY e.category, e.name
        """,
        {"uid": user_id},
    ).fetchall()


def bookings_on_day(conn, day, tz, equipment_id=None, include_cancelled=False):
    """Bookings overlapping one lab-local day, with student and device names."""
    return bookings_in_range(conn, *local_day_bounds(day, tz), equipment_id=equipment_id,
                             include_cancelled=include_cancelled)


def bookings_in_range(conn, range_start, range_end, *, equipment_id=None, include_cancelled=False):
    return conn.execute(
        """
        SELECT b.id, b.equipment_id, e.name AS equipment_name, b.user_id, u.full_name AS student_name,
               u.email AS student_email, lower(b.slot) AS starts_at, upper(b.slot) AS ends_at,
               b.purpose, b.status::text AS status, b.cancel_reason, sv.version_number AS sop_version_number
        FROM bookings b
        JOIN equipment e ON e.id = b.equipment_id
        JOIN users u ON u.id = b.user_id
        JOIN sop_versions sv ON sv.id = b.sop_version_id
        WHERE b.slot && tstzrange(%(start)s, %(end)s, '[)')
          AND (%(equipment_id)s::bigint IS NULL OR b.equipment_id = %(equipment_id)s)
          AND (%(include_cancelled)s OR b.status = 'confirmed')
        ORDER BY lower(b.slot), e.name
        """,
        {"start": range_start, "end": range_end, "equipment_id": equipment_id,
         "include_cancelled": include_cancelled},
    ).fetchall()


def bookings_for_user(conn, user_id, now):
    rows = conn.execute(
        """
        SELECT b.id, e.name AS equipment_name, e.location, lower(b.slot) AS starts_at, upper(b.slot) AS ends_at,
               b.purpose, b.status::text AS status, b.cancel_reason, sv.version_number AS sop_version_number
        FROM bookings b
        JOIN equipment e ON e.id = b.equipment_id
        JOIN sop_versions sv ON sv.id = b.sop_version_id
        WHERE b.user_id = %s
        ORDER BY lower(b.slot)
        """,
        (user_id,),
    ).fetchall()
    upcoming = [r for r in rows if r["status"] == "confirmed" and r["ends_at"] > now]
    history = [r for r in rows if r not in upcoming]
    history.reverse()
    return upcoming, history[:50]


def active_equipment(conn):
    return conn.execute(
        "SELECT id, name, category, location FROM equipment WHERE is_active ORDER BY category, name"
    ).fetchall()


def windows_for_all(conn, weekday):
    rows = conn.execute(
        "SELECT equipment_id, opens_at, closes_at FROM equipment_availability WHERE weekday = %s ORDER BY opens_at",
        (weekday,),
    ).fetchall()
    by_device = {}
    for r in rows:
        by_device.setdefault(r["equipment_id"], []).append(r)
    return by_device

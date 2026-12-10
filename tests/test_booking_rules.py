"""Task 1.4: booking conflict check and slot rules."""
from datetime import time, timedelta

import psycopg
import pytest

from app.bookings import service
from app.bookings.service import BookingConflict, EquipmentUnavailable, InvalidSlot, OutsideAvailability
from app.errors import Forbidden, RuleViolation
from tests.conftest import BOOK_DAY, CAIRO, NOW, at


@pytest.fixture
def setup(world):
    technician = world.user("technician")
    student = world.user()
    device, version = world.ready_device(student, technician)
    return world, technician, student, device, version


def book(conn, student, device, start, end, now=NOW):
    return service.create_booking(conn, user_id=student["id"], equipment_id=device["id"], starts_at=start,
                                  ends_at=end, purpose="test", tz=CAIRO, now=now)


def test_books_a_free_slot(conn, setup):
    _, _, student, device, version = setup
    booking_id = book(conn, student, device, at(10), at(11))
    row = conn.execute("SELECT status::text AS status, sop_version_id FROM bookings WHERE id = %s",
                       (booking_id,)).fetchone()
    assert row == {"status": "confirmed", "sop_version_id": version["id"]}


@pytest.mark.parametrize("start, end", [
    ((10, 0), (11, 0)),     # exactly the same slot
    ((9, 30), (10, 30)),    # overlaps the start
    ((10, 30), (11, 30)),   # overlaps the end
    ((10, 15), (10, 45)),   # inside it
    ((9, 0), (12, 0)),      # surrounds it
])
def test_rejects_overlapping_slots(conn, setup, start, end):
    world, _, student, device, version = setup
    other = world.user()
    world.ack(other, version)
    book(conn, student, device, at(10), at(11))
    with pytest.raises(BookingConflict) as raised:
        book(conn, other, device, at(*start), at(*end))
    assert "10:00-11:00" in str(raised.value)


def test_back_to_back_bookings_do_not_conflict(conn, setup):
    _, _, student, device, _ = setup
    book(conn, student, device, at(10), at(11))
    book(conn, student, device, at(11), at(12))     # [10:00, 11:00) and [11:00, 12:00) touch but don't overlap
    book(conn, student, device, at(9), at(10))


def test_cancelled_booking_frees_its_slot(conn, setup):
    _, _, student, device, _ = setup
    first = book(conn, student, device, at(10), at(11))
    service.cancel_booking(conn, booking_id=first, actor=student, reason=None, now=NOW)
    book(conn, student, device, at(10), at(11))


def test_same_time_on_another_device_is_fine(conn, setup):
    world, technician, student, device, _ = setup
    other_device, _ = world.ready_device(student, technician)
    book(conn, student, device, at(10), at(11))
    book(conn, student, other_device, at(10), at(11))


def test_database_rejects_overlap_even_if_app_check_is_skipped(conn, setup):
    """The exclusion constraint is the real guarantee, independent of Python code."""
    _, _, student, device, version = setup
    book(conn, student, device, at(10), at(11))
    with pytest.raises(psycopg.errors.ExclusionViolation):
        conn.execute(
            "INSERT INTO bookings (equipment_id, user_id, sop_version_id, slot) VALUES (%s, %s, %s, tstzrange(%s, %s, '[)'))",
            (device["id"], student["id"], version["id"], at(10, 30), at(11, 30)),
        )


@pytest.mark.parametrize("start, end, message", [
    ((8, 0), (9, 0), "within 09:00-17:00"),
    ((16, 30), (17, 30), "within 09:00-17:00"),
])
def test_rejects_slots_outside_opening_hours(conn, setup, start, end, message):
    _, _, student, device, _ = setup
    with pytest.raises(OutsideAvailability, match=message):
        book(conn, student, device, at(*start), at(*end))


def test_rejects_slot_spanning_a_closed_gap(conn, world):
    technician, student = world.user("technician"), world.user()
    cabinet, _ = world.ready_device(student, technician,
                                    windows=((time(9), time(13)), (time(14), time(17))))
    book(conn, student, cabinet, at(9), at(13))
    book(conn, student, cabinet, at(14), at(15))
    with pytest.raises(OutsideAvailability, match="09:00-13:00, 14:00-17:00"):
        book(conn, student, cabinet, at(12), at(14, 30))


def test_rejects_closed_weekday(conn, setup):
    _, _, student, device, _ = setup
    friday = BOOK_DAY + timedelta(days=4)
    with pytest.raises(OutsideAvailability, match="Fridays"):
        book(conn, student, device, at(10, day=friday), at(11, day=friday))


@pytest.mark.parametrize("start, end, message", [
    ((11, 0), (10, 0), "end time must be after"),
    ((10, 10), (11, 0), "15-minute steps"),
    ((10, 0), (15, 0), "at most 240 minutes"),
])
def test_rejects_badly_shaped_slots(conn, setup, start, end, message):
    _, _, student, device, _ = setup
    with pytest.raises(InvalidSlot, match=message):
        book(conn, student, device, at(*start), at(*end))


def test_rejects_past_and_far_future_slots(conn, setup):
    _, _, student, device, _ = setup
    with pytest.raises(InvalidSlot, match="already passed"):
        book(conn, student, device, at(10), at(11), now=at(10, 5))
    far = BOOK_DAY + timedelta(days=70)
    with pytest.raises(InvalidSlot, match="up to 60 days"):
        book(conn, student, device, at(10, day=far), at(11, day=far))


def test_rejects_inactive_device(conn, world):
    technician, student = world.user("technician"), world.user()
    device, _ = world.ready_device(student, technician, active=False)
    with pytest.raises(EquipmentUnavailable):
        book(conn, student, device, at(10), at(11))


def test_cancellation_rules(conn, setup):
    world, technician, student, device, _ = setup
    stranger = world.user()
    booking_id = book(conn, student, device, at(10), at(11))

    with pytest.raises(Forbidden):
        service.cancel_booking(conn, booking_id=booking_id, actor=stranger, reason=None, now=NOW)
    with pytest.raises(RuleViolation, match="already started"):
        service.cancel_booking(conn, booking_id=booking_id, actor=student, reason=None, now=at(10, 30))
    with pytest.raises(RuleViolation, match="Give a reason"):
        service.cancel_booking(conn, booking_id=booking_id, actor=technician, reason="  ", now=NOW)

    service.cancel_booking(conn, booking_id=booking_id, actor=technician, reason="Rotor inspection", now=NOW)
    row = conn.execute("SELECT status::text AS status, cancel_reason, cancelled_by FROM bookings WHERE id = %s",
                       (booking_id,)).fetchone()
    assert row == {"status": "cancelled", "cancel_reason": "Rotor inspection", "cancelled_by": technician["id"]}
    with pytest.raises(RuleViolation, match="already cancelled"):
        service.cancel_booking(conn, booking_id=booking_id, actor=technician, reason="again", now=NOW)

"""Task 1.5: version-specific SOP acknowledgement gate."""
import psycopg
import pytest

from app.bookings import service as bookings
from app.sop_gate import service as gate
from tests.conftest import CAIRO, NOW, at


def book(conn, student, device, start=None, end=None):
    return bookings.create_booking(conn, user_id=student["id"], equipment_id=device["id"],
                                   starts_at=start or at(10), ends_at=end or at(11),
                                   purpose=None, tz=CAIRO, now=NOW)


@pytest.fixture
def people(world):
    return world.user("technician"), world.user()


def test_device_without_sop_cannot_be_booked(conn, world, people):
    _, student = people
    device = world.device()
    with pytest.raises(gate.NoActiveSop):
        book(conn, student, device)


def test_booking_needs_acknowledgement_of_active_version(conn, world, people):
    technician, student = people
    device = world.device()
    version = world.sop(device, technician)
    with pytest.raises(gate.SopNotAcknowledged) as raised:
        book(conn, student, device)
    assert raised.value.version["id"] == version["id"]

    gate.acknowledge(conn, user_id=student["id"], sop_version_id=version["id"])
    booking_id = book(conn, student, device)
    stored = conn.execute("SELECT sop_version_id FROM bookings WHERE id = %s", (booking_id,)).fetchone()
    assert stored["sop_version_id"] == version["id"]


def test_new_version_makes_old_acknowledgement_stale_but_keeps_existing_bookings(conn, world, people):
    technician, student = people
    device, v1 = world.ready_device(student, technician)
    existing = book(conn, student, device, at(10), at(11))

    v2 = world.sop(device, technician, title="Revised procedure")

    with pytest.raises(gate.SopNotAcknowledged) as raised:
        book(conn, student, device, at(12), at(13))
    assert raised.value.version["version_number"] == 2

    still = conn.execute("SELECT status::text AS status, sop_version_id FROM bookings WHERE id = %s",
                         (existing,)).fetchone()
    assert still == {"status": "confirmed", "sop_version_id": v1["id"]}

    gate.acknowledge(conn, user_id=student["id"], sop_version_id=v2["id"])
    book(conn, student, device, at(12), at(13))


def test_old_version_cannot_be_acknowledged(conn, world, people):
    technician, student = people
    device = world.device()
    v1 = world.sop(device, technician)
    world.sop(device, technician)
    with pytest.raises(gate.SopVersionNotActive):
        gate.acknowledge(conn, user_id=student["id"], sop_version_id=v1["id"])


def test_acknowledging_twice_is_harmless(conn, world, people):
    technician, student = people
    device = world.device()
    version = world.sop(device, technician)
    _, first = gate.acknowledge(conn, user_id=student["id"], sop_version_id=version["id"])
    _, second = gate.acknowledge(conn, user_id=student["id"], sop_version_id=version["id"])
    assert (first, second) == (True, False)


def test_publishing_keeps_exactly_one_active_version(conn, world, people):
    technician, _ = people
    device = world.device()
    for _ in range(3):
        world.sop(device, technician)
    rows = conn.execute(
        "SELECT version_number, is_active FROM sop_versions WHERE equipment_id = %s ORDER BY version_number",
        (device["id"],),
    ).fetchall()
    assert [(r["version_number"], r["is_active"]) for r in rows] == [(1, False), (2, False), (3, True)]


def test_database_refuses_booking_without_acknowledgement(conn, world, people):
    """Foreign key booking_requires_acknowledgement backs up the Python check."""
    technician, student = people
    device = world.device()
    version = world.sop(device, technician)
    with pytest.raises(psycopg.errors.ForeignKeyViolation, match="booking_requires_acknowledgement"):
        conn.execute(
            "INSERT INTO bookings (equipment_id, user_id, sop_version_id, slot) VALUES (%s, %s, %s, tstzrange(%s, %s, '[)'))",
            (device["id"], student["id"], version["id"], at(10), at(11)),
        )


def test_database_refuses_sop_version_from_another_device(conn, world, people):
    technician, student = people
    device_a, version_a = world.ready_device(student, technician)
    device_b, _ = world.ready_device(student, technician)
    with pytest.raises(psycopg.errors.ForeignKeyViolation, match="booking_sop_matches_equipment"):
        conn.execute(
            "INSERT INTO bookings (equipment_id, user_id, sop_version_id, slot) VALUES (%s, %s, %s, tstzrange(%s, %s, '[)'))",
            (device_b["id"], student["id"], version_a["id"], at(10), at(11)),
        )


def test_database_allows_only_one_active_version(conn, world, people):
    technician, _ = people
    device = world.device()
    world.sop(device, technician)
    with pytest.raises(psycopg.errors.UniqueViolation, match="sop_one_active_version_per_equipment"):
        conn.execute(
            "INSERT INTO sop_versions (equipment_id, version_number, title, s3_key, uploaded_by, is_active) "
            "VALUES (%s, 99, 'rogue', 'x', %s, TRUE)",
            (device["id"], technician["id"]),
        )

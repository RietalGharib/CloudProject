"""Task 1.4 under load: many students submit the same slot at the same instant."""
import threading

import psycopg
from psycopg.rows import dict_row

from app.bookings import service
from tests.conftest import CAIRO, NOW, at

ATTEMPTS = 12


def test_only_one_of_many_simultaneous_requests_wins(conn, world, database):
    technician = world.user("technician")
    device = world.device()
    version = world.sop(device, technician)
    students = [world.user() for _ in range(ATTEMPTS)]
    for student in students:
        world.ack(student, version)
    conn.commit()

    barrier = threading.Barrier(ATTEMPTS)
    outcomes = []
    lock = threading.Lock()

    def attempt(student):
        with psycopg.connect(database, row_factory=dict_row) as own:
            barrier.wait()   # release every request at the same moment
            try:
                with own.transaction():
                    service.create_booking(own, user_id=student["id"], equipment_id=device["id"],
                                           starts_at=at(10), ends_at=at(11), purpose=None, tz=CAIRO, now=NOW)
                result = "booked"
            except service.BookingConflict:
                result = "conflict"
        with lock:
            outcomes.append(result)

    threads = [threading.Thread(target=attempt, args=(s,)) for s in students]
    for t in threads:
        t.start()
    for t in threads:
        t.join(timeout=30)

    assert sorted(outcomes) == ["booked"] + ["conflict"] * (ATTEMPTS - 1)
    stored = conn.execute("SELECT count(*) AS n FROM bookings WHERE equipment_id = %s", (device["id"],)).fetchone()
    assert stored["n"] == 1

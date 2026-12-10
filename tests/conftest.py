"""Shared test fixtures. Tests run against a real PostgreSQL because the
booking rules depend on PostgreSQL features (exclusion constraints, ranges).

Start one locally with:
  docker run -d --name biolab-pg -e POSTGRES_USER=biolab -e POSTGRES_PASSWORD=biolab-local \
      -e POSTGRES_DB=biolab -p 127.0.0.1:55432:5432 postgres:16-alpine
  docker exec biolab-pg psql -U biolab -c "CREATE DATABASE biolab_test"
and point TEST_DATABASE_URL at it (the default below matches that command).
Use 127.0.0.1, not localhost: on Windows with Docker Desktop, "localhost"
tries IPv6 ::1 first and each connection stalls for seconds.
"""
import os
from datetime import date, datetime, time, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

import psycopg
import pytest
from psycopg.rows import dict_row

from app.sop_gate.service import publish_sop_version

ROOT = Path(__file__).resolve().parents[1]
TEST_DATABASE_URL = os.environ.get(
    "TEST_DATABASE_URL", "postgresql://biolab:biolab-local@127.0.0.1:55432/biolab_test"
)
CAIRO = ZoneInfo("Africa/Cairo")
WORKDAYS = (7, 1, 2, 3, 4)          # Sunday-Thursday, ISO numbering
TABLES = "bookings, sop_acknowledgements, sop_versions, equipment_availability, equipment, users"

# Fixed clock for rule tests: Sunday 6 Dec 2026, 08:00 in Cairo. BOOK_DAY is the Monday after.
NOW = datetime(2026, 12, 6, 8, 0, tzinfo=CAIRO)
BOOK_DAY = date(2026, 12, 7)


def at(hour, minute=0, day=BOOK_DAY):
    return datetime.combine(day, time(hour, minute), tzinfo=CAIRO)


def next_workday(after=None):
    """The next Sunday-Thursday after today in Cairo (for tests that use the real clock)."""
    day = (after or datetime.now(CAIRO).date()) + timedelta(days=1)
    while day.isoweekday() not in WORKDAYS:
        day += timedelta(days=1)
    return day


@pytest.fixture(scope="session")
def database():
    """Rebuild the schema from db/schema.sql once per test run."""
    with psycopg.connect(TEST_DATABASE_URL, autocommit=True) as conn:
        conn.execute("DROP SCHEMA public CASCADE")
        conn.execute("CREATE SCHEMA public")
        conn.execute((ROOT / "db" / "schema.sql").read_text(encoding="utf-8"))
    return TEST_DATABASE_URL


@pytest.fixture
def conn(database):
    with psycopg.connect(database, row_factory=dict_row) as connection:
        connection.execute(f"TRUNCATE {TABLES} RESTART IDENTITY CASCADE")
        connection.commit()
        yield connection
        connection.rollback()


class World:
    """Small factory for test data. Call conn.commit() when other connections must see it."""

    def __init__(self, conn):
        self.conn = conn
        self._n = 0

    def _next(self):
        self._n += 1
        return self._n

    def user(self, role="student", name=None):
        n = self._next()
        return self.conn.execute(
            """
            INSERT INTO users (email, full_name, role, password_hash)
            VALUES (%s, %s, %s, 'test-hash')
            RETURNING id, email, full_name, role::text AS role
            """,
            (f"{role}{n}@biolab.test", name or f"{role.title()} {n}", role),
        ).fetchone()

    def device(self, name=None, max_minutes=240, active=True, windows=((time(9), time(17)),), weekdays=WORKDAYS):
        n = self._next()
        device = self.conn.execute(
            """
            INSERT INTO equipment (name, category, location, max_booking_minutes, is_active)
            VALUES (%s, 'Centrifuge', 'Lab B204', %s, %s) RETURNING id, name
            """,
            (name or f"Device {n}", max_minutes, active),
        ).fetchone()
        for weekday in weekdays:
            for opens, closes in windows:
                self.conn.execute(
                    "INSERT INTO equipment_availability (equipment_id, weekday, opens_at, closes_at) VALUES (%s, %s, %s, %s)",
                    (device["id"], weekday, opens, closes),
                )
        return device

    def sop(self, device, uploader, title="Operating procedure"):
        return publish_sop_version(
            self.conn, equipment_id=device["id"], title=title,
            s3_key=f"sops/equipment-{device['id']}/sop.pdf", s3_version_id=f"test-{self._next()}",
            uploaded_by=uploader["id"],
        )

    def ack(self, user, version):
        self.conn.execute(
            "INSERT INTO sop_acknowledgements (user_id, sop_version_id) VALUES (%s, %s)",
            (user["id"], version["id"]),
        )

    def ready_device(self, student, technician, **device_args):
        """A device with an active SOP that the student has acknowledged."""
        device = self.device(**device_args)
        version = self.sop(device, technician)
        self.ack(student, version)
        return device, version


@pytest.fixture
def world(conn):
    return World(conn)

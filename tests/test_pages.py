"""Tasks 1.6 and 1.7: the booking pages, technician schedule and JSON API, through Flask's test client."""
from datetime import datetime, time

import pytest

from app import create_app
from tests.conftest import CAIRO, next_workday

TOKEN = "test-csrf-token"


@pytest.fixture
def app(database):
    app = create_app({
        "TESTING": True,
        "SECRET_KEY": "test-secret",
        "DATABASE_URL": database,
        "DB_POOL_MAX": 4,
        "APP_TIMEZONE": "Africa/Cairo",
        "ENABLE_DEV_LOGIN": True,
    })
    yield app
    app.extensions["db_pool"].close()


@pytest.fixture
def lab(conn, world):
    technician = world.user("technician", name="Amira Technician")
    student = world.user(name="Omar Student")
    other = world.user(name="Laila Student")
    device = world.device(name="PCR thermocycler PCR-01")
    version = world.sop(device, technician, title="Thermocycler safety")
    conn.commit()
    return {"technician": technician, "student": student, "other": other, "device": device,
            "version": version, "day": next_workday()}


def sign_in(client, user):
    with client.session_transaction() as session:
        session["user_id"] = user["id"]
        session["csrf_token"] = TOKEN


def post_booking(client, lab, start="10:00", end="11:00"):
    return client.post("/bookings", data={
        "csrf_token": TOKEN, "equipment_id": lab["device"]["id"], "date": lab["day"].isoformat(),
        "start": start, "end": end, "purpose": "Practical",
    }, follow_redirects=True)


def acknowledge(client, lab):
    return client.post("/acknowledgements", data={
        "csrf_token": TOKEN, "sop_version_id": lab["version"]["id"], "confirm": "1", "next": "/bookings/new",
    }, follow_redirects=True)


def test_anonymous_visitors_are_sent_to_login(app, lab):
    response = app.test_client().get("/bookings/new")
    assert response.status_code == 302
    assert "/login" in response.headers["Location"]


def test_student_flow_acknowledge_book_and_cancel(app, lab):
    client = app.test_client()
    sign_in(client, lab["student"])

    page = client.get(f"/bookings/new?equipment={lab['device']['id']}&date={lab['day'].isoformat()}")
    assert page.status_code == 200
    assert b"Safety acknowledgement needed" in page.data
    assert b"<fieldset disabled>" in page.data

    blocked = post_booking(client, lab)
    assert b"read and acknowledge SOP version 1" in blocked.data

    acked = acknowledge(client, lab)
    assert b"Acknowledgement recorded for SOP version 1" in acked.data

    booked = post_booking(client, lab)
    assert b"Booking confirmed" in booked.data
    assert b"PCR thermocycler PCR-01" in booked.data

    upcoming = client.get("/bookings")
    booking_id = int(upcoming.data.split(b'action="/bookings/')[1].split(b"/cancel")[0])
    cancelled = client.post(f"/bookings/{booking_id}/cancel", data={"csrf_token": TOKEN}, follow_redirects=True)
    assert b"Booking cancelled" in cancelled.data


def test_overlap_is_reported_on_the_page(app, lab, conn):
    conn.execute("INSERT INTO sop_acknowledgements (user_id, sop_version_id) VALUES (%s, %s), (%s, %s)",
                 (lab["student"]["id"], lab["version"]["id"], lab["other"]["id"], lab["version"]["id"]))
    conn.commit()
    first, second = app.test_client(), app.test_client()
    sign_in(first, lab["student"])
    sign_in(second, lab["other"])
    assert b"Booking confirmed" in post_booking(first, lab, "10:00", "11:00").data
    response = post_booking(second, lab, "10:30", "11:30")
    assert b"overlaps an existing booking (10:00-11:00)" in response.data
    # The other student's name is never shown to a student.
    page = second.get(f"/bookings/new?equipment={lab['device']['id']}&date={lab['day'].isoformat()}")
    assert b"Omar Student" not in page.data
    assert b"(taken)" in page.data


def test_forms_without_csrf_token_are_rejected(app, lab):
    client = app.test_client()
    sign_in(client, lab["student"])
    response = client.post("/acknowledgements", data={"sop_version_id": lab["version"]["id"], "confirm": "1"})
    assert response.status_code == 400


def test_students_cannot_open_the_technician_schedule(app, lab):
    client = app.test_client()
    sign_in(client, lab["student"])
    assert client.get("/technician/schedule").status_code == 403


def test_technician_schedule_day_and_week_views(app, lab, conn):
    conn.execute("INSERT INTO sop_acknowledgements (user_id, sop_version_id) VALUES (%s, %s)",
                 (lab["student"]["id"], lab["version"]["id"]))
    conn.commit()
    student = app.test_client()
    sign_in(student, lab["student"])
    post_booking(student, lab, "13:00", "14:30")

    tech = app.test_client()
    sign_in(tech, lab["technician"])
    day = lab["day"].isoformat()
    day_view = tech.get(f"/technician/schedule?date={day}")
    assert day_view.status_code == 200
    assert b"Omar Student" in day_view.data and b"13:00" in day_view.data
    week_view = tech.get(f"/technician/schedule?date={day}&view=week")
    assert week_view.status_code == 200
    assert b"13:00\xe2\x80\x9314:30" in week_view.data


def test_technician_cancellation_needs_reason_and_student_sees_it(app, lab, conn):
    conn.execute("INSERT INTO sop_acknowledgements (user_id, sop_version_id) VALUES (%s, %s)",
                 (lab["student"]["id"], lab["version"]["id"]))
    conn.commit()
    student = app.test_client()
    sign_in(student, lab["student"])
    post_booking(student, lab)
    booking_id = conn.execute("SELECT id FROM bookings").fetchone()["id"]

    tech = app.test_client()
    sign_in(tech, lab["technician"])
    no_reason = tech.post(f"/technician/bookings/{booking_id}/cancel", data={"csrf_token": TOKEN, "reason": ""},
                          follow_redirects=True)
    assert b"Give a reason" in no_reason.data
    done = tech.post(f"/technician/bookings/{booking_id}/cancel",
                     data={"csrf_token": TOKEN, "reason": "Block heater fault"}, follow_redirects=True)
    assert b"Booking cancelled" in done.data
    assert b"Cancelled by the lab: Block heater fault" in student.get("/bookings").data


def test_json_api_returns_201_then_409(app, lab, conn):
    conn.execute("INSERT INTO sop_acknowledgements (user_id, sop_version_id) VALUES (%s, %s)",
                 (lab["student"]["id"], lab["version"]["id"]))
    conn.commit()
    client = app.test_client()
    sign_in(client, lab["student"])
    body = {
        "equipment_id": lab["device"]["id"],
        "starts_at": datetime.combine(lab["day"], time(9), CAIRO).isoformat(),
        "ends_at": datetime.combine(lab["day"], time(10), CAIRO).isoformat(),
    }
    headers = {"X-CSRF-Token": TOKEN}
    created = client.post("/api/bookings", json=body, headers=headers)
    assert created.status_code == 201
    again = client.post("/api/bookings", json=body, headers=headers)
    assert again.status_code == 409
    schedule = client.get(f"/api/equipment/{lab['device']['id']}/schedule?date={lab['day'].isoformat()}").get_json()
    assert schedule["bookings"][0]["mine"] is True
    assert "student" not in schedule["bookings"][0]
    assert client.post("/api/bookings", json=body).status_code == 400      # no CSRF header

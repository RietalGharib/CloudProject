import pytest

from app import create_app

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
def equipment_lab(conn, world):
    technician = world.user("technician", name="Equipment Technician")
    student = world.user("student", name="Equipment Student")
    device = world.device(name="PCR Equipment Test")
    conn.commit()

    return {
        "technician": technician,
        "student": student,
        "device": device,
    }


def sign_in(client, user):
    with client.session_transaction() as session:
        session["user_id"] = user["id"]
        session["csrf_token"] = TOKEN


def post_data(**overrides):
    data = {
        "csrf_token": TOKEN,
        "name": "New Lab Equipment",
        "category": "Microscope",
        "location": "Lab A101",
        "description": "Test description",
        "max_booking_minutes": "240",
    }
    data.update(overrides)
    return data


def test_anonymous_user_is_redirected_to_login(app):
    response = app.test_client().get("/equipment/")
    assert response.status_code == 302
    assert "/login" in response.headers["Location"]


def test_student_cannot_access_equipment_management(app, equipment_lab):
    client = app.test_client()
    sign_in(client, equipment_lab["student"])

    response = client.get("/equipment/")
    assert response.status_code == 403


def test_technician_can_view_equipment(app, equipment_lab):
    client = app.test_client()
    sign_in(client, equipment_lab["technician"])

    response = client.get("/equipment/")

    assert response.status_code == 200
    assert b"Equipment Management" in response.data
    assert b"PCR Equipment Test" in response.data


def test_technician_can_add_equipment(app, equipment_lab, conn):
    client = app.test_client()
    sign_in(client, equipment_lab["technician"])

    response = client.post(
        "/equipment/add",
        data=post_data(),
        follow_redirects=True,
    )

    assert response.status_code == 200
    assert b"Equipment added successfully." in response.data

    device = conn.execute(
        "SELECT * FROM equipment WHERE name = %s",
        ("New Lab Equipment",),
    ).fetchone()

    assert device is not None
    assert device["category"] == "Microscope"
    assert device["location"] == "Lab A101"
    assert device["description"] == "Test description"
    assert device["max_booking_minutes"] == 240


@pytest.mark.parametrize(
    "overrides",
    [
        {"name": ""},
        {"category": ""},
        {"location": ""},
        {"max_booking_minutes": "10"},
        {"max_booking_minutes": "721"},
        {"max_booking_minutes": "invalid"},
    ],
)
def test_add_rejects_invalid_equipment_data(app, equipment_lab, conn, overrides):
    client = app.test_client()
    sign_in(client, equipment_lab["technician"])

    response = client.post(
        "/equipment/add",
        data=post_data(**overrides),
        follow_redirects=True,
    )

    assert response.status_code == 200
    assert b"Equipment added successfully." not in response.data

    count = conn.execute(
        "SELECT COUNT(*) AS total FROM equipment WHERE name = %s",
        ("New Lab Equipment",),
    ).fetchone()["total"]

    assert count == 0


def test_technician_can_edit_equipment(app, equipment_lab, conn):
    client = app.test_client()
    sign_in(client, equipment_lab["technician"])

    device_id = equipment_lab["device"]["id"]

    response = client.post(
        f"/equipment/{device_id}/edit",
        data=post_data(
            name="Updated PCR Equipment",
            category="PCR",
            location="Lab C202",
            description="Updated description",
            max_booking_minutes="180",
        ),
        follow_redirects=True,
    )

    assert response.status_code == 200
    assert b"Equipment updated successfully." in response.data

    device = conn.execute(
        "SELECT * FROM equipment WHERE id = %s",
        (device_id,),
    ).fetchone()

    assert device["name"] == "Updated PCR Equipment"
    assert device["category"] == "PCR"
    assert device["location"] == "Lab C202"
    assert device["description"] == "Updated description"
    assert device["max_booking_minutes"] == 180


def test_technician_can_deactivate_and_activate_equipment(
    app, equipment_lab, conn
):
    client = app.test_client()
    sign_in(client, equipment_lab["technician"])

    device_id = equipment_lab["device"]["id"]

    deactivated = client.post(
        f"/equipment/{device_id}/toggle",
        data={"csrf_token": TOKEN},
        follow_redirects=True,
    )

    assert deactivated.status_code == 200
    assert b"deactivated" in deactivated.data

    active = conn.execute(
        "SELECT is_active FROM equipment WHERE id = %s",
        (device_id,),
    ).fetchone()
    assert active["is_active"] is False

    activated = client.post(
        f"/equipment/{device_id}/toggle",
        data={"csrf_token": TOKEN},
        follow_redirects=True,
    )

    assert activated.status_code == 200
    assert b"activated" in activated.data

    active = conn.execute(
        "SELECT is_active FROM equipment WHERE id = %s",
        (device_id,),
    ).fetchone()
    assert active["is_active"] is True


def test_equipment_post_without_csrf_is_rejected(app, equipment_lab):
    client = app.test_client()
    sign_in(client, equipment_lab["technician"])

    response = client.post(
        "/equipment/add",
        data={
            "name": "No CSRF Equipment",
            "category": "Test",
            "location": "Lab A",
            "max_booking_minutes": "240",
        },
    )

    assert response.status_code == 400


def test_toggle_nonexistent_equipment(app, equipment_lab):
    client = app.test_client()
    sign_in(client, equipment_lab["technician"])

    response = client.post(
        "/equipment/999999/toggle",
        data={"csrf_token": TOKEN},
        follow_redirects=True,
    )

    assert response.status_code == 200
    assert b"Equipment not found." in response.data

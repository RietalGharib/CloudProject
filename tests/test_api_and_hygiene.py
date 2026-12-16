"""Additional API, CLI, config, routing, and repository hygiene tests (Bundle 6)."""
from datetime import date, datetime, time
from pathlib import Path

import pytest

from app import config, create_app, timeutil
from tests.conftest import CAIRO, next_workday

ROOT = Path(__file__).resolve().parents[1]
TOKEN = "test-csrf-token"


@pytest.fixture
def app(database):
    app = create_app({
        "TESTING": True,
        "SECRET_KEY": "test-secret",
        "DATABASE_URL": database,
        "DB_POOL_MAX": 4,
        "APP_TIMEZONE": "Africa/Cairo",
        "ENABLE_DEV_LOGIN": False,
    })
    yield app
    app.extensions["db_pool"].close()


@pytest.fixture
def lab(conn, world):
    technician = world.user("technician", name="Amira Technician")
    student = world.user(name="Omar Student")
    other = world.user(name="Laila Student")
    device = world.device(name="Centrifuge CF-02")
    version = world.sop(device, technician, title="Centrifuge safety")
    conn.commit()
    return {
        "technician": technician,
        "student": student,
        "other": other,
        "device": device,
        "version": version,
        "day": next_workday(),
    }


def sign_in(client, user):
    with client.session_transaction() as session:
        session["user_id"] = user["id"]
        session["csrf_token"] = TOKEN


def test_api_requires_authentication(app, lab):
    client = app.test_client()
    assert client.get(f"/api/equipment/{lab['device']['id']}/schedule").status_code == 401
    with client.session_transaction() as session:
        session["csrf_token"] = TOKEN
    res = client.post("/api/bookings", json={}, headers={"X-CSRF-Token": TOKEN})
    assert res.status_code == 401


def test_api_blocks_technician_from_creating_booking(app, lab):
    client = app.test_client()
    sign_in(client, lab["technician"])
    body = {
        "equipment_id": lab["device"]["id"],
        "starts_at": datetime.combine(lab["day"], time(10), CAIRO).isoformat(),
        "ends_at": datetime.combine(lab["day"], time(11), CAIRO).isoformat(),
    }
    res = client.post("/api/bookings", json=body, headers={"X-CSRF-Token": TOKEN})
    assert res.status_code == 403
    assert "Only students" in res.get_json()["error"]


@pytest.mark.parametrize(
    "payload",
    [
        {},
        {"equipment_id": "not-an-int", "starts_at": "2026-12-07T10:00:00+02:00", "ends_at": "2026-12-07T11:00:00+02:00"},
        {"equipment_id": 1, "starts_at": "2026-12-07T10:00:00", "ends_at": "2026-12-07T11:00:00"},
    ],
)
def test_api_rejects_malformed_or_naive_booking_payloads(app, lab, payload):
    client = app.test_client()
    sign_in(client, lab["student"])
    res = client.post("/api/bookings", json=payload, headers={"X-CSRF-Token": TOKEN})
    assert res.status_code == 400


def test_api_enforces_sop_gate_before_booking(app, lab):
    client = app.test_client()
    sign_in(client, lab["student"])
    body = {
        "equipment_id": lab["device"]["id"],
        "starts_at": datetime.combine(lab["day"], time(10), CAIRO).isoformat(),
        "ends_at": datetime.combine(lab["day"], time(11), CAIRO).isoformat(),
    }
    res = client.post("/api/bookings", json=body, headers={"X-CSRF-Token": TOKEN})
    assert res.status_code == 422
    assert "SOP" in res.get_json()["error"]


def test_api_schedule_exposes_student_name_only_to_technicians(app, lab, conn):
    conn.execute(
        "INSERT INTO sop_acknowledgements (user_id, sop_version_id) VALUES (%s, %s)",
        (lab["student"]["id"], lab["version"]["id"]),
    )
    conn.commit()

    student_client = app.test_client()
    sign_in(student_client, lab["student"])
    body = {
        "equipment_id": lab["device"]["id"],
        "starts_at": datetime.combine(lab["day"], time(11), CAIRO).isoformat(),
        "ends_at": datetime.combine(lab["day"], time(12), CAIRO).isoformat(),
    }
    assert student_client.post("/api/bookings", json=body, headers={"X-CSRF-Token": TOKEN}).status_code == 201

    other_client = app.test_client()
    sign_in(other_client, lab["other"])
    other_schedule = other_client.get(
        f"/api/equipment/{lab['device']['id']}/schedule?date={lab['day'].isoformat()}"
    ).get_json()
    assert other_schedule["bookings"][0]["mine"] is False
    assert "student" not in other_schedule["bookings"][0]

    tech_client = app.test_client()
    sign_in(tech_client, lab["technician"])
    tech_schedule = tech_client.get(
        f"/api/equipment/{lab['device']['id']}/schedule?date={lab['day'].isoformat()}"
    ).get_json()
    assert tech_schedule["bookings"][0]["student"] == "Omar Student"


def test_index_redirects_by_authentication_and_role(app, lab):
    anon = app.test_client()
    res = anon.get("/")
    assert res.status_code == 302
    assert res.headers["Location"].endswith("/login")

    student = app.test_client()
    sign_in(student, lab["student"])
    res = student.get("/")
    assert res.status_code == 302
    assert res.headers["Location"].endswith("/bookings/new")

    tech = app.test_client()
    sign_in(tech, lab["technician"])
    res = tech.get("/")
    assert res.status_code == 302
    assert res.headers["Location"].endswith("/technician/schedule")


def test_sop_acknowledge_requires_checkbox_and_valid_version(app, lab):
    client = app.test_client()
    sign_in(client, lab["student"])

    no_checkbox = client.post(
        "/acknowledgements",
        data={"csrf_token": TOKEN, "sop_version_id": lab["version"]["id"], "next": "/bookings/new"},
        follow_redirects=True,
    )
    assert b"Tick the box" in no_checkbox.data

    bad_version = client.post(
        "/acknowledgements",
        data={"csrf_token": TOKEN, "sop_version_id": 999999, "confirm": "1", "next": "/bookings/new"},
        follow_redirects=True,
    )
    assert bad_version.status_code == 200
    assert b"Acknowledgement recorded" not in bad_version.data


def test_cli_list_users_and_unknown_set_password(app, lab):
    runner = app.test_cli_runner()
    listed = runner.invoke(args=["list-users"])
    assert listed.exit_code == 0
    assert "Amira Technician" in listed.output
    assert "Omar Student" in listed.output
    assert "test-hash" not in listed.output

    missing = runner.invoke(
        args=["set-password", "nobody@biolab.test"],
        env={"BIOLAB_PASSWORD": "new-valid-password"},
    )
    assert missing.exit_code != 0
    assert "No account with email" in missing.output


def test_config_from_environment_validates_required_vars_and_flags(monkeypatch):
    monkeypatch.delenv("SECRET_KEY", raising=False)
    monkeypatch.delenv("DATABASE_URL", raising=False)
    with pytest.raises(RuntimeError, match="SECRET_KEY, DATABASE_URL"):
        config.from_environment()

    monkeypatch.setenv("SECRET_KEY", "a" * 64)
    monkeypatch.setenv("DATABASE_URL", "postgresql://biolab:pw@db:5432/biolab")
    monkeypatch.delenv("ENABLE_DEV_LOGIN", raising=False)
    cfg = config.from_environment()
    assert cfg["ENABLE_DEV_LOGIN"] is False
    assert cfg["SESSION_COOKIE_HTTPONLY"] is True
    assert cfg["SESSION_COOKIE_SAMESITE"] == "Lax"
    assert cfg["APP_TIMEZONE"] == "Africa/Cairo"

    monkeypatch.setenv("ENABLE_DEV_LOGIN", "true")
    assert config.from_environment()["ENABLE_DEV_LOGIN"] is True


def test_timeutil_parse_helpers_handle_invalid_values():
    fallback = date(2026, 12, 7)
    assert timeutil.parse_date("2026-12-10", fallback) == date(2026, 12, 10)
    assert timeutil.parse_date("not-a-date", fallback) == fallback
    assert timeutil.parse_date("", fallback) == fallback
    assert timeutil.parse_time("09:30") == time(9, 30)
    assert timeutil.parse_time("25:99") is None
    assert timeutil.parse_time("") is None


def test_env_example_matches_contract_keys_and_disables_dev_login():
    text = (ROOT / ".env.example").read_text(encoding="utf-8")
    values = {}
    for line in text.splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        values[k.strip()] = v.strip()

    required_keys = {
        "POSTGRES_USER",
        "POSTGRES_PASSWORD",
        "POSTGRES_DB",
        "DATABASE_URL",
        "SECRET_KEY",
        "APP_TIMEZONE",
        "AWS_REGION",
        "S3_BUCKET",
        "PRESIGNED_URL_TTL_SECONDS",
        "DB_POOL_MAX",
        "ENABLE_DEV_LOGIN",
    }
    assert required_keys.issubset(values.keys())
    assert values["ENABLE_DEV_LOGIN"] == "0"


def test_compose_keeps_db_port_unpublished_and_mounts_schema():
    text = (ROOT / "compose.yaml").read_text(encoding="utf-8")
    assert "./db/schema.sql:/docker-entrypoint-initdb.d/01-schema.sql:ro" in text
    db_section = text.split("  db:\n", 1)[1].split("  app:\n", 1)[0]
    assert "\n    ports:" not in db_section

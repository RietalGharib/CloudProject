"""Bonus (MCP server): personal API tokens and the JSON endpoints the MCP tools use.

What must hold for the MCP server to be safe:
  * a token acts as exactly one user, with that user's role;
  * a missing, wrong or revoked token gets 401, even with a signed-in session;
  * one student's token can never read or change another student's bookings;
  * tokens open the JSON API only, never the HTML pages;
  * only a hash is stored.
"""
from datetime import datetime, time

import pytest

from app import api_tokens, create_app
from tests.conftest import CAIRO, next_workday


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
    omar = world.user(name="Omar Student")
    laila = world.user(name="Laila Student")
    device = world.device(name="PCR thermocycler PCR-01")
    version = world.sop(device, technician, title="Thermocycler safety")
    world.ack(omar, version)
    world.ack(laila, version)
    tokens = {
        who: api_tokens.create_token(conn, user_id=user["id"], label=f"test-{who}")[1]
        for who, user in (("omar", omar), ("laila", laila), ("technician", technician))
    }
    conn.commit()
    return {"technician": technician, "omar": omar, "laila": laila, "device": device,
            "day": next_workday(), "tokens": tokens}


def bearer(token):
    return {"Authorization": f"Bearer {token}"}


def slot(lab, hour):
    return {
        "equipment_id": lab["device"]["id"],
        "starts_at": datetime.combine(lab["day"], time(hour), CAIRO).isoformat(),
        "ends_at": datetime.combine(lab["day"], time(hour + 1), CAIRO).isoformat(),
    }


def test_token_identifies_its_user(app, lab):
    me = app.test_client().get("/api/me", headers=bearer(lab["tokens"]["omar"]))
    assert me.status_code == 200
    assert me.get_json() == {"id": lab["omar"]["id"], "email": lab["omar"]["email"],
                             "full_name": "Omar Student", "role": "student"}


@pytest.mark.parametrize("headers", [
    {},                                                    # no token
    {"Authorization": "Bearer blp_not-a-real-token"},      # wrong token
    {"Authorization": "Bearer "},                          # empty token
    {"Authorization": "Basic b21hcjpwYXNzd29yZA=="},       # wrong scheme
])
def test_missing_or_invalid_token_is_rejected(app, lab, headers):
    response = app.test_client().get("/api/me", headers=headers)
    assert response.status_code == 401
    assert response.headers["WWW-Authenticate"] == "Bearer"


def test_invalid_token_wins_over_a_signed_in_session(app, lab):
    client = app.test_client()
    with client.session_transaction() as session:
        session["user_id"] = lab["omar"]["id"]
    assert client.get("/api/me").status_code == 200
    assert client.get("/api/me", headers=bearer("blp_wrong")).status_code == 401


def test_revoked_token_stops_working(app, lab, conn):
    token_id, token = api_tokens.create_token(conn, user_id=lab["omar"]["id"], label="to-revoke")
    conn.commit()
    client = app.test_client()
    assert client.get("/api/me", headers=bearer(token)).status_code == 200
    assert api_tokens.revoke_token(conn, token_id) is True
    conn.commit()
    assert client.get("/api/me", headers=bearer(token)).status_code == 401
    assert api_tokens.revoke_token(conn, token_id) is False          # already revoked


def test_only_a_hash_is_stored(lab, conn):
    stored = conn.execute("SELECT token_hash FROM api_tokens").fetchall()
    for token in lab["tokens"].values():
        assert token.startswith("blp_") and len(token) > 40
        assert all(row["token_hash"] != token for row in stored)
        assert any(row["token_hash"] == api_tokens.hash_token(token) for row in stored)


def test_tokens_do_not_open_html_pages(app, lab):
    page = app.test_client().get("/bookings", headers=bearer(lab["tokens"]["omar"]))
    assert page.status_code == 302 and "/login" in page.headers["Location"]


def test_token_post_needs_no_csrf_but_session_post_still_does(app, lab):
    client = app.test_client()
    created = client.post("/api/bookings", json=slot(lab, 9), headers=bearer(lab["tokens"]["omar"]))
    assert created.status_code == 201
    with client.session_transaction() as session:
        session["user_id"] = lab["omar"]["id"]
        session["csrf_token"] = "real-csrf-token"
    assert client.post("/api/bookings", json=slot(lab, 11)).status_code == 400        # cookie without CSRF


def test_bookings_are_scoped_to_the_tokens_user(app, lab):
    client = app.test_client()
    omar, laila = bearer(lab["tokens"]["omar"]), bearer(lab["tokens"]["laila"])
    booking_id = client.post("/api/bookings", json=slot(lab, 9), headers=omar).get_json()["id"]

    assert [b["id"] for b in client.get("/api/bookings/mine", headers=omar).get_json()["upcoming"]] == [booking_id]
    assert client.get("/api/bookings/mine", headers=laila).get_json()["upcoming"] == []
    # Laila sees that the slot is taken, not that it's Omar's.
    schedule = client.get(f"/api/equipment/{lab['device']['id']}/schedule?date={lab['day'].isoformat()}",
                          headers=laila).get_json()
    assert schedule["bookings"][0]["mine"] is False and "student" not in schedule["bookings"][0]
    # Laila can't cancel Omar's booking; Omar can.
    assert client.post(f"/api/bookings/{booking_id}/cancel", json={}, headers=laila).status_code == 403
    assert client.post(f"/api/bookings/{booking_id}/cancel", json={}, headers=omar).status_code == 200
    assert client.get("/api/bookings/mine", headers=omar).get_json()["upcoming"] == []


def test_technician_token_keeps_technician_rules(app, lab):
    client = app.test_client()
    tech = bearer(lab["tokens"]["technician"])
    assert client.post("/api/bookings", json=slot(lab, 9), headers=tech).status_code == 403
    assert client.get("/api/bookings/mine", headers=tech).status_code == 403
    booking_id = client.post("/api/bookings", json=slot(lab, 9), headers=bearer(lab["tokens"]["omar"])).get_json()["id"]
    no_reason = client.post(f"/api/bookings/{booking_id}/cancel", json={}, headers=tech)
    assert no_reason.status_code == 422 and "reason" in no_reason.get_json()["error"]
    with_reason = client.post(f"/api/bookings/{booking_id}/cancel", json={"reason": "Maintenance"}, headers=tech)
    assert with_reason.status_code == 200


def test_equipment_list_shows_sop_state_for_students(app, lab):
    rows = app.test_client().get("/api/equipment", headers=bearer(lab["tokens"]["omar"])).get_json()["equipment"]
    assert [(r["name"], r["sop_state"]) for r in rows] == [("PCR thermocycler PCR-01", "acknowledged")]


def test_bad_input_is_rejected_with_400(app, lab):
    client, omar = app.test_client(), bearer(lab["tokens"]["omar"])
    assert client.post("/api/bookings", json={"equipment_id": "x"}, headers=omar).status_code == 400
    assert client.post("/api/bookings", json={**slot(lab, 9), "purpose": 42}, headers=omar).status_code == 400
    assert client.post("/api/bookings/1/cancel", json={"reason": "x" * 501}, headers=omar).status_code == 400


def test_token_commands(app, lab, conn):
    runner = app.test_cli_runner()
    created = runner.invoke(args=["create-token", lab["omar"]["email"].upper(), "--label", "codex"])
    assert created.exit_code == 0, created.output
    token = next(line for line in created.output.splitlines() if line.startswith("blp_"))
    assert app.test_client().get("/api/me", headers=bearer(token)).get_json()["email"] == lab["omar"]["email"]

    listed = runner.invoke(args=["list-tokens", lab["omar"]["email"]])
    assert "codex" in listed.output and token not in listed.output

    token_id = int(created.output.split()[1])
    assert runner.invoke(args=["revoke-token", str(token_id)]).exit_code == 0
    assert app.test_client().get("/api/me", headers=bearer(token)).status_code == 401
    assert runner.invoke(args=["revoke-token", str(token_id)]).exit_code != 0
    assert runner.invoke(args=["create-token", "nobody@biolab.test", "--label", "x"]).exit_code != 0


def test_api_times_are_in_lab_time(app, lab):
    """AI clients read the clock time, so the API must not send UTC (12:00+00:00 for a 14:00 booking)."""
    client = app.test_client()
    created = client.post("/api/bookings", json=slot(lab, 14), headers=bearer(lab["tokens"]["omar"]))
    assert created.status_code == 201
    upcoming = client.get("/api/bookings/mine", headers=bearer(lab["tokens"]["omar"])).get_json()["upcoming"]
    expected = datetime.combine(lab["day"], time(14), CAIRO).isoformat()     # +02:00, or +03:00 in summer
    assert upcoming[0]["starts_at"] == expected
    schedule = client.get(f"/api/equipment/{lab['device']['id']}/schedule?date={lab['day'].isoformat()}",
                          headers=bearer(lab["tokens"]["laila"])).get_json()
    assert schedule["bookings"][0]["starts_at"] == expected

"""Bonus (AI agent): the portal's Assistant page.

The agent service is replaced by a small local HTTP server, so these tests need
no Gemini key. What must hold:
  * the page and endpoint exist only when AGENT_URL is set;
  * signed-out users and requests without the CSRF token are refused;
  * the agent receives a token that acts as the signed-in user, and that token
    is deleted when the request ends, also when the agent fails;
  * the browser never receives the token.
"""
import json
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

import psycopg
import pytest
from psycopg.rows import dict_row

from app import api_tokens, create_app

CSRF = "test-csrf-token"


class FakeAgent(BaseHTTPRequestHandler):
    database = None
    seen = []          # (payload, user the token belonged to at the time)
    status = 200

    def do_POST(self):
        payload = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        with psycopg.connect(self.database, row_factory=dict_row) as conn:
            user = api_tokens.user_for_token(conn, payload["token"])
        FakeAgent.seen.append((payload, user))
        if FakeAgent.status != 200:
            body = {"error": "Gemini quota used up"}
        else:
            body = {"answer": f"Hello {user['full_name']}", "tools_discovered": ["whoami"],
                    "steps": [{"tool": "whoami", "arguments": {}, "ok": True, "result": "{...}"}]}
        data = json.dumps(body).encode()
        self.send_response(FakeAgent.status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, *args):
        pass


@pytest.fixture
def agent(database):
    FakeAgent.database, FakeAgent.seen, FakeAgent.status = database, [], 200
    server = HTTPServer(("127.0.0.1", 0), FakeAgent)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{server.server_port}"
    server.shutdown()


def make_app(database, agent_url):
    return create_app({"TESTING": True, "SECRET_KEY": "test-secret", "DATABASE_URL": database, "DB_POOL_MAX": 4,
                       "APP_TIMEZONE": "Africa/Cairo", "ENABLE_DEV_LOGIN": False, "AGENT_URL": agent_url})


@pytest.fixture
def app(database, agent):
    app = make_app(database, agent)
    yield app
    app.extensions["db_pool"].close()


@pytest.fixture
def omar(conn, world):
    user = world.user(name="Omar Student")
    conn.commit()
    return user


def signed_in(app, user):
    client = app.test_client()
    with client.session_transaction() as session:
        session["user_id"] = user["id"]
        session["csrf_token"] = CSRF
    return client


def ask(client, message="who am I?", csrf=CSRF):
    return client.post("/assistant/ask", json={"message": message, "history": []}, headers={"X-CSRF-Token": csrf})


def test_page_and_nav_link_shown_when_configured(app, omar):
    client = signed_in(app, omar)
    page = client.get("/assistant/")
    assert page.status_code == 200 and b"Lab assistant" in page.data
    assert b'href="/assistant/"' in client.get("/bookings/mine").data


def test_hidden_when_not_configured(database, omar):
    app = make_app(database, "")
    try:
        client = signed_in(app, omar)
        assert client.get("/assistant/").status_code == 404
        assert ask(client).status_code == 404
        assert b'href="/assistant/"' not in client.get("/bookings/mine").data
    finally:
        app.extensions["db_pool"].close()


def test_signed_out_and_missing_csrf_are_refused(app, omar):
    assert app.test_client().get("/assistant/").status_code == 302
    assert ask(signed_in(app, omar), csrf="wrong").status_code == 400
    assert FakeAgent.seen == []


def test_agent_acts_as_the_user_and_token_is_deleted(app, omar, conn):
    resp = ask(signed_in(app, omar))
    assert resp.status_code == 200
    assert resp.get_json() == {"answer": "Hello Omar Student", "steps": [{"tool": "whoami", "ok": True}]}
    payload, user_then = FakeAgent.seen[0]
    assert user_then["id"] == omar["id"]                       # the token was Omar's while the agent ran
    assert payload["token"] not in resp.get_data(as_text=True)  # never sent to the browser
    assert api_tokens.user_for_token(conn, payload["token"]) is None   # gone afterwards
    assert api_tokens.tokens_for_user(conn, omar["id"]) == []


def test_token_deleted_even_when_agent_fails(app, omar, conn):
    FakeAgent.status = 503
    resp = ask(signed_in(app, omar))
    assert resp.status_code == 502 and resp.get_json()["error"] == "Gemini quota used up"
    assert api_tokens.tokens_for_user(conn, omar["id"]) == []


def test_agent_unreachable(database, omar, conn):
    app = make_app(database, "http://127.0.0.1:9")      # nothing listens there
    try:
        resp = ask(signed_in(app, omar))
        assert resp.status_code == 503
        assert api_tokens.tokens_for_user(conn, omar["id"]) == []
    finally:
        app.extensions["db_pool"].close()


@pytest.mark.parametrize("message", ["", "   ", "x" * 1001, 42])
def test_bad_messages(app, omar, message):
    assert ask(signed_in(app, omar), message=message).status_code == 400
    assert FakeAgent.seen == []

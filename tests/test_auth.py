"""Task 2.7: email + password login, logout, throttling and account commands."""
import pytest
from werkzeug.security import generate_password_hash

from app import auth, create_app

TOKEN = "test-csrf-token"
PASSWORD = "correct horse battery"


def make_app(database, dev_login=False):
    return create_app({
        "TESTING": True,
        "SECRET_KEY": "test-secret",
        "DATABASE_URL": database,
        "DB_POOL_MAX": 4,
        "APP_TIMEZONE": "Africa/Cairo",
        "ENABLE_DEV_LOGIN": dev_login,
    })


@pytest.fixture
def app(database):
    app = make_app(database)
    yield app
    app.extensions["db_pool"].close()


@pytest.fixture(autouse=True)
def fresh_throttle():
    auth.throttle._failures.clear()
    yield
    auth.throttle._failures.clear()


@pytest.fixture
def student(conn, world):
    user = world.user(name="Omar Student")
    # A cheap hash keeps the tests fast; production uses Werkzeug's scrypt default.
    conn.execute("UPDATE users SET password_hash = %s WHERE id = %s",
                 (generate_password_hash(PASSWORD, method="pbkdf2:sha256:1000"), user["id"]))
    conn.commit()
    return user


def client_with_csrf(app):
    client = app.test_client()
    with client.session_transaction() as session:
        session["csrf_token"] = TOKEN
    return client


def log_in(client, email, password, **extra):
    return client.post("/login", data={"csrf_token": TOKEN, "email": email, "password": password, **extra})


def session_user(client):
    with client.session_transaction() as session:
        return session.get("user_id")


# ------------------------------------------------------------------ login

def test_login_page_shows_form_and_hides_dev_login_by_default(app):
    page = app.test_client().get("/login")
    assert page.status_code == 200
    assert b'type="password"' in page.data
    assert b"Development sign-in" not in page.data


def test_correct_password_signs_in_and_opens_pages(app, student):
    client = client_with_csrf(app)
    response = log_in(client, student["email"], PASSWORD)
    assert response.status_code == 302
    assert session_user(client) == student["id"]
    assert client.get("/bookings").status_code == 200


def test_email_is_case_and_space_insensitive(app, student):
    client = client_with_csrf(app)
    response = log_in(client, f"  {student['email'].upper()} ", PASSWORD)
    assert response.status_code == 302
    assert session_user(client) == student["id"]


@pytest.mark.parametrize("email_kind", ["wrong password", "unknown email", "empty"])
def test_failed_login_gives_one_generic_message(app, student, email_kind):
    email, password = {
        "wrong password": (student["email"], "not the password"),
        "unknown email": ("nobody@biolab.test", PASSWORD),
        "empty": ("", ""),
    }[email_kind]
    client = client_with_csrf(app)
    response = log_in(client, email, password)
    assert response.status_code == 401
    assert auth.LOGIN_FAILED.encode() in response.data
    assert session_user(client) is None


def test_failed_login_keeps_the_typed_email(app, student):
    response = log_in(client_with_csrf(app), student["email"], "nope")
    assert f'value="{student["email"]}"'.encode() in response.data


def test_next_is_followed_but_only_on_this_site(app, student):
    client = client_with_csrf(app)
    assert log_in(client, student["email"], PASSWORD, next="/bookings").headers["Location"] == "/bookings"
    client = client_with_csrf(app)
    assert log_in(client, student["email"], PASSWORD, next="//evil.example/x").headers["Location"] == "/"


def test_login_starts_a_fresh_session(app, student):
    client = client_with_csrf(app)
    with client.session_transaction() as session:
        session["planted"] = "by an attacker"
    log_in(client, student["email"], PASSWORD)
    with client.session_transaction() as session:
        assert "planted" not in session


def test_login_requires_csrf_token(app, student):
    response = app.test_client().post("/login", data={"email": student["email"], "password": PASSWORD})
    assert response.status_code == 400


def test_signed_in_user_visiting_login_is_redirected(app, student):
    client = client_with_csrf(app)
    log_in(client, student["email"], PASSWORD)
    assert client.get("/login").status_code == 302


def test_logout_ends_the_session(app, student):
    client = client_with_csrf(app)
    log_in(client, student["email"], PASSWORD)
    with client.session_transaction() as session:
        session["csrf_token"] = TOKEN
    response = client.post("/logout", data={"csrf_token": TOKEN})
    assert response.status_code == 302
    assert session_user(client) is None
    assert client.get("/bookings").status_code == 302


# ------------------------------------------------------------- throttling

def test_sixth_attempt_is_refused_even_with_the_right_password(app, student):
    client = client_with_csrf(app)
    for _ in range(auth.LoginThrottle.MAX_FAILURES):
        assert log_in(client, student["email"], "guess").status_code == 401
    response = log_in(client, student["email"], PASSWORD)
    assert response.status_code == 429
    assert b"Too many failed sign-in attempts" in response.data
    assert session_user(client) is None


def test_success_resets_the_failure_count(app, student):
    client = client_with_csrf(app)
    for _ in range(auth.LoginThrottle.MAX_FAILURES - 1):
        log_in(client, student["email"], "guess")
    assert log_in(client, student["email"], PASSWORD).status_code == 302
    client = client_with_csrf(app)
    for _ in range(auth.LoginThrottle.MAX_FAILURES - 1):
        assert log_in(client, student["email"], "guess").status_code == 401


def test_throttle_window_expires():
    throttle = auth.LoginThrottle()
    key = ("1.2.3.4", "a@b.test")
    for t in range(throttle.MAX_FAILURES):
        throttle.failed(key, now=1000 + t)
    assert throttle.retry_after(key, now=1010) > 0
    assert throttle.retry_after(key, now=1000 + throttle.WINDOW + 10) == 0


# ------------------------------------------------------------- dev login

def test_dev_login_is_404_when_disabled(app, student):
    response = client_with_csrf(app).post("/login/dev", data={"csrf_token": TOKEN, "user_id": student["id"]})
    assert response.status_code == 404


def test_dev_login_works_only_when_enabled(database, student):
    app = make_app(database, dev_login=True)
    try:
        assert b"Development sign-in" in app.test_client().get("/login").data
        client = client_with_csrf(app)
        response = client.post("/login/dev", data={"csrf_token": TOKEN, "user_id": student["id"]})
        assert response.status_code == 302
        assert session_user(client) == student["id"]
    finally:
        app.extensions["db_pool"].close()


# ------------------------------------------------------------- CLI commands

def test_create_user_then_log_in(app, conn):
    runner = app.test_cli_runner()
    result = runner.invoke(args=["create-user", "New.Tech@BioLab.test", "--name", "New Tech", "--role", "technician"],
                           input=f"{PASSWORD}\n{PASSWORD}\n")
    assert result.exit_code == 0, result.output
    assert "Created technician new.tech@biolab.test" in result.output
    assert PASSWORD not in result.output
    stored = conn.execute("SELECT password_hash FROM users WHERE email = 'new.tech@biolab.test'").fetchone()
    assert stored["password_hash"].startswith("scrypt:")
    response = log_in(client_with_csrf(app), "new.tech@biolab.test", PASSWORD)
    assert response.status_code == 302


def test_create_user_rejects_duplicates_and_short_passwords(app, student):
    runner = app.test_cli_runner()
    dup = runner.invoke(args=["create-user", student["email"], "--name", "X", "--role", "student"],
                        env={"BIOLAB_PASSWORD": PASSWORD})
    assert dup.exit_code != 0 and "already exists" in dup.output
    short = runner.invoke(args=["create-user", "s@biolab.test", "--name", "X", "--role", "student"],
                          env={"BIOLAB_PASSWORD": "short"})
    assert short.exit_code != 0 and "at least 8 characters" in short.output


def test_set_password_changes_the_password(app, student):
    runner = app.test_cli_runner()
    result = runner.invoke(args=["set-password", student["email"]], env={"BIOLAB_PASSWORD": "a new password"})
    assert result.exit_code == 0, result.output
    assert log_in(client_with_csrf(app), student["email"], PASSWORD).status_code == 401
    assert log_in(client_with_csrf(app), student["email"], "a new password").status_code == 302
    missing = runner.invoke(args=["set-password", "ghost@biolab.test"], env={"BIOLAB_PASSWORD": "whatever123"})
    assert missing.exit_code != 0 and "No account" in missing.output

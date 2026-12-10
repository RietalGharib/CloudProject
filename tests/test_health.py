"""Task 4.7: GET /health, the probe behind the Compose health check (T2, T8)."""
import pytest

from app import create_app


def make_app(database_url):
    return create_app({
        "TESTING": True,
        "SECRET_KEY": "test-secret",
        "DATABASE_URL": database_url,
        "DB_POOL_MAX": 2,
        "APP_TIMEZONE": "Africa/Cairo",
    })


@pytest.fixture
def client(database):
    app = make_app(database)
    yield app.test_client()
    app.extensions["db_pool"].close()


def test_health_ok_when_database_answers(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.get_json() == {"status": "ok", "database": "ok"}
    assert response.headers["Cache-Control"] == "no-store"


def test_health_needs_no_login(client):
    # No session cookie at all: must not redirect to /login.
    assert client.get("/health").status_code == 200


def test_health_503_when_database_unreachable():
    # Nothing listens on port 1, so every connection attempt fails fast.
    app = make_app("postgresql://nobody:nothing@127.0.0.1:1/none?connect_timeout=1")
    try:
        response = app.test_client().get("/health")
    finally:
        app.extensions["db_pool"].close(timeout=0)
    assert response.status_code == 503
    assert response.get_json() == {"status": "degraded", "database": "error"}

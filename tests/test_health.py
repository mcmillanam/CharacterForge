import psycopg

from app import db
from app.main import app


def test_liveness():
    """The application should report that it is alive."""

    with app.test_client() as client:
        response = client.get("/healthz")

    assert response.status_code == 200
    assert response.get_json()["status"] == "healthy"


def test_readiness(client):
    """Readiness should pass when PostgreSQL is available."""

    response = client.get("/ready")

    assert response.status_code == 200
    assert response.get_json()["status"] == "ready"


def test_readiness_database_unavailable(monkeypatch):
    """Readiness should fail when PostgreSQL is unavailable."""

    def failed_connection():
        raise psycopg.OperationalError("Simulated connection failure")

    monkeypatch.setattr(db, "get_connection", failed_connection)

    with app.test_client() as client:
        response = client.get("/ready")

    assert response.status_code == 503
    assert response.get_json()["status"] == "not ready"


def test_liveness_database_unavailable(monkeypatch):
    """Liveness should remain healthy during a database failure."""

    def failed_connection():
        raise psycopg.OperationalError("Simulated connection failure")

    monkeypatch.setattr(db, "get_connection", failed_connection)

    with app.test_client() as client:
        response = client.get("/healthz")

    assert response.status_code == 200
    assert response.get_json()["status"] == "healthy"

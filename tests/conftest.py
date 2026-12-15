import pytest

from app.db import get_connection, init_db
from app.main import app


def reset_test_database():
    """Remove all records from the testing database."""

    with get_connection() as conn, conn.cursor() as cursor:
        cursor.execute("SELECT current_database() AS database;")

        database = cursor.fetchone()["database"]

        # Safety check: never truncate the development database.
        if database != "characterforge_test":
            raise RuntimeError("Refusing to reset a non-testing database.")

        cursor.execute("TRUNCATE TABLE characters RESTART IDENTITY;")


@pytest.fixture
def client(monkeypatch):
    """Create a Flask test client with an isolated database."""

    # Redirect connections to the testing database.
    monkeypatch.setenv("POSTGRES_DB", "characterforge_test")

    # Enable Flask testing mode.
    monkeypatch.setitem(app.config, "TESTING", True)

    # Create the database schema if necessary.
    init_db()

    # Start each test with an empty database.
    reset_test_database()

    try:
        with app.test_client() as test_client:
            yield test_client

    finally:
        # Clean up after each test.
        reset_test_database()

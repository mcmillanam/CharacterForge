import os

import psycopg
from dotenv import load_dotenv
from psycopg.rows import dict_row

# Load local environment variables from .env
load_dotenv()


def get_connection():
    """Establish a connection to PostgreSQL."""

    return psycopg.connect(
        host=os.getenv("DB_HOST", "127.0.0.1"),
        port=int(os.getenv("DB_PORT", "5433")),
        dbname=os.environ["POSTGRES_DB"],
        user=os.environ["POSTGRES_USER"],
        password=os.environ["POSTGRES_PASSWORD"],
        connect_timeout=3,
        row_factory=dict_row,
    )


def init_db():
    """Create the characters table if it does not exist."""

    with get_connection() as conn, conn.cursor() as cursor:
        cursor.execute("""
                CREATE TABLE IF NOT EXISTS characters (
                    id INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
                    name VARCHAR(100) NOT NULL,
                    race VARCHAR(50) NOT NULL,
                    character_class VARCHAR(50) NOT NULL,
                    level INTEGER NOT NULL DEFAULT 1 CHECK (level >= 1),
                    health INTEGER NOT NULL DEFAULT 100 CHECK (health >= 0),
                    mana INTEGER NOT NULL DEFAULT 50 CHECK (mana >= 0),
                    strength INTEGER NOT NULL DEFAULT 10 CHECK (strength >= 0),
                    dexterity INTEGER NOT NULL DEFAULT 10 CHECK (dexterity >= 0),
                    intelligence INTEGER NOT NULL DEFAULT 10
                        CHECK (intelligence >= 0),
                    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
                );
            """)


def database_ready():
    """Check whether PostgreSQL is available."""

    try:
        with get_connection() as conn, conn.cursor() as cursor:
            cursor.execute("SELECT 1 AS ready;")
            result = cursor.fetchone()

            return result is not None and result["ready"] == 1

    except psycopg.Error:
        return False


if __name__ == "__main__":
    init_db()
    print("Database initialized successfully.")

    if database_ready():
        print("PostgreSQL connection is healthy.")
    else:
        raise SystemExit("PostgreSQL connection failed.")

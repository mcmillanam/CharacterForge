import psycopg
from flask import Flask, jsonify, render_template, request

from app.db import database_ready, get_connection

app = Flask(__name__)


# -----------------------------
# Character validation
# -----------------------------


def validate_character(data):
    """Validate character information before saving it."""

    if not isinstance(data, dict):
        raise TypeError("A JSON object is required.")

    character = {}

    # Validate required text fields
    text_fields = {
        "name": 100,
        "race": 50,
        "character_class": 50,
    }

    for field, max_length in text_fields.items():
        value = data.get(field)

        if not isinstance(value, str) or not value.strip():
            raise ValueError(f"{field} is required.")

        if len(value.strip()) > max_length:
            raise ValueError(f"{field} is too long.")

        character[field] = value.strip()

    # Validate numerical attributes
    defaults = {
        "level": 1,
        "health": 100,
        "mana": 50,
        "strength": 10,
        "dexterity": 10,
        "intelligence": 10,
    }

    for field, default in defaults.items():
        value = data.get(field, default)
        minimum = 1 if field == "level" else 0

        if type(value) is not int:
            raise ValueError(f"{field} must be an integer.")

        if not minimum <= value <= 1000000:
            raise ValueError(f"{field} is outside the allowed range.")

        character[field] = value

    return character


# -----------------------------
# Dashboard
# -----------------------------


@app.get("/")
def index():
    """Display the CharacterForge dashboard."""

    return render_template("index.html")


# -----------------------------
# Health endpoints
# -----------------------------


@app.get("/healthz")
def health():
    """Check whether the application is running."""

    return jsonify({"status": "healthy"}), 200


@app.get("/ready")
def ready():
    """Check whether PostgreSQL is available."""

    if database_ready():
        return jsonify({"status": "ready"}), 200

    return jsonify({"status": "not ready"}), 503


# -----------------------------
# Retrieve all characters
# -----------------------------


@app.get("/api/characters")
def list_characters():
    """Retrieve every character from PostgreSQL."""

    with get_connection() as conn, conn.cursor() as cursor:
        cursor.execute("SELECT * FROM characters ORDER BY id;")
        characters = cursor.fetchall()

    return jsonify(characters), 200


# -----------------------------
# Retrieve one character
# -----------------------------


@app.get("/api/characters/<int:character_id>")
def get_character(character_id):
    """Retrieve a character using its ID."""

    with get_connection() as conn, conn.cursor() as cursor:
        cursor.execute(
            "SELECT * FROM characters WHERE id = %s;",
            (character_id,),
        )

        character = cursor.fetchone()

    if character is None:
        return jsonify({"error": "Character not found."}), 404

    return jsonify(character), 200


# -----------------------------
# Create a character
# -----------------------------


@app.post("/api/characters")
def create_character():
    """Create a new RPG character."""

    try:
        character = validate_character(request.get_json(silent=True))
    except (ValueError, TypeError) as error:
        return jsonify({"error": str(error)}), 400

    with get_connection() as conn, conn.cursor() as cursor:
        cursor.execute(
            """
            INSERT INTO characters (
                name,
                race,
                character_class,
                level,
                health,
                mana,
                strength,
                dexterity,
                intelligence
            )
            VALUES (
                %(name)s,
                %(race)s,
                %(character_class)s,
                %(level)s,
                %(health)s,
                %(mana)s,
                %(strength)s,
                %(dexterity)s,
                %(intelligence)s
            )
            RETURNING *;
            """,
            character,
        )

        new_character = cursor.fetchone()

    app.logger.info("Character created: ID %s", new_character["id"])

    return jsonify(new_character), 201


# -----------------------------
# Update a character
# -----------------------------


@app.put("/api/characters/<int:character_id>")
def update_character(character_id):
    """Replace the editable attributes of a character."""

    try:
        character = validate_character(request.get_json(silent=True))
    except ValueError as error:
        return jsonify({"error": str(error)}), 400

    character["id"] = character_id

    with get_connection() as conn, conn.cursor() as cursor:
        cursor.execute(
            """
            UPDATE characters
            SET
                name = %(name)s,
                race = %(race)s,
                character_class = %(character_class)s,
                level = %(level)s,
                health = %(health)s,
                mana = %(mana)s,
                strength = %(strength)s,
                dexterity = %(dexterity)s,
                intelligence = %(intelligence)s
            WHERE id = %(id)s
            RETURNING *;
            """,
            character,
        )

        updated_character = cursor.fetchone()

    if updated_character is None:
        return jsonify({"error": "Character not found."}), 404

    app.logger.info("Character updated: ID %s", character_id)

    return jsonify(updated_character), 200


# -----------------------------
# Delete a character
# -----------------------------


@app.delete("/api/characters/<int:character_id>")
def delete_character(character_id):
    """Delete a character from PostgreSQL."""

    with get_connection() as conn, conn.cursor() as cursor:
        cursor.execute(
            """
            DELETE FROM characters
            WHERE id = %s
            RETURNING id;
            """,
            (character_id,),
        )

        deleted_character = cursor.fetchone()

    if deleted_character is None:
        return jsonify({"error": "Character not found."}), 404

    app.logger.info("Character deleted: ID %s", character_id)

    return jsonify({"message": "Character deleted."}), 200


# -----------------------------
# Level up a character
# -----------------------------


@app.post("/api/characters/<int:character_id>/level-up")
def level_up(character_id):
    """Increase a character's level and attributes."""

    with get_connection() as conn, conn.cursor() as cursor:
        cursor.execute(
            """
            UPDATE characters
            SET
                level = level + 2,
                health = health + 10,
                mana = mana + 5,
                strength = strength + 2,
                dexterity = dexterity + 2,
                intelligence = intelligence + 2
            WHERE id = %s
            RETURNING *;
            """,
            (character_id,),
        )

        character = cursor.fetchone()

    if character is None:
        return jsonify({"error": "Character not found."}), 404

    app.logger.info("Character leveled up: ID %s", character_id)

    return jsonify(character), 200


# -----------------------------
# Database error handling
# -----------------------------


@app.errorhandler(psycopg.Error)
def handle_database_error(error):
    """Return a controlled response when a database operation fails."""

    app.logger.error(
        "Database operation failed: %s",
        type(error).__name__,
    )

    return jsonify({"error": "Database operation failed."}), 503

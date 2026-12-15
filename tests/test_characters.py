def sample_character():
    """Return sample character information."""

    return {
        "name": "Test Warrior",
        "race": "Human",
        "character_class": "Warrior",
        "level": 1,
        "health": 100,
        "mana": 50,
        "strength": 15,
        "dexterity": 10,
        "intelligence": 8,
    }


def test_dashboard(client):
    """The application dashboard should load."""

    response = client.get("/")

    assert response.status_code == 200
    assert b"CharacterForge" in response.data


def test_create_character(client):
    """A valid character should be created."""

    response = client.post(
        "/api/characters",
        json=sample_character(),
    )

    assert response.status_code == 201

    character = response.get_json()

    assert character["name"] == "Test Warrior"
    assert character["level"] == 1
    assert character["id"] is not None


def test_list_characters(client):
    """The application should retrieve saved characters."""

    created = client.post(
        "/api/characters",
        json=sample_character(),
    )

    assert created.status_code == 201

    response = client.get("/api/characters")

    assert response.status_code == 200

    characters = response.get_json()

    assert len(characters) == 1
    assert characters[0]["name"] == "Test Warrior"


def test_get_character(client):
    """A character should be retrievable using its ID."""

    created = client.post(
        "/api/characters",
        json=sample_character(),
    )

    assert created.status_code == 201

    character_id = created.get_json()["id"]

    response = client.get(f"/api/characters/{character_id}")

    assert response.status_code == 200
    assert response.get_json()["id"] == character_id


def test_update_character(client):
    """Character attributes should be editable."""

    created = client.post(
        "/api/characters",
        json=sample_character(),
    )

    assert created.status_code == 201

    character_id = created.get_json()["id"]

    updated_data = sample_character()
    updated_data["name"] = "Veteran Warrior"
    updated_data["level"] = 5

    response = client.put(
        f"/api/characters/{character_id}",
        json=updated_data,
    )

    assert response.status_code == 200

    character = response.get_json()

    assert character["name"] == "Veteran Warrior"
    assert character["level"] == 5

    saved = client.get(f"/api/characters/{character_id}")

    assert saved.status_code == 200
    assert saved.get_json()["level"] == 5


def test_level_up_character(client):
    """Leveling up should increase character attributes."""

    created = client.post(
        "/api/characters",
        json=sample_character(),
    )

    assert created.status_code == 201

    character_id = created.get_json()["id"]

    response = client.post(f"/api/characters/{character_id}/level-up")

    assert response.status_code == 200

    character = response.get_json()

    assert character["level"] == 2
    assert character["health"] == 110
    assert character["mana"] == 55
    assert character["strength"] == 17
    assert character["dexterity"] == 12
    assert character["intelligence"] == 10


def test_delete_character(client):
    """Deleted characters should no longer exist."""

    created = client.post(
        "/api/characters",
        json=sample_character(),
    )

    assert created.status_code == 201

    character_id = created.get_json()["id"]

    response = client.delete(f"/api/characters/{character_id}")

    assert response.status_code == 200

    response = client.get(f"/api/characters/{character_id}")

    assert response.status_code == 404


def test_invalid_character_name(client):
    """An empty character name should be rejected."""

    character = sample_character()
    character["name"] = ""

    response = client.post(
        "/api/characters",
        json=character,
    )

    assert response.status_code == 400


def test_invalid_character_level(client):
    """A negative character level should be rejected."""

    character = sample_character()
    character["level"] = -5

    response = client.post(
        "/api/characters",
        json=character,
    )

    assert response.status_code == 400


def test_character_not_found(client):
    """A nonexistent character should return HTTP 404."""

    response = client.get("/api/characters/999999")

    assert response.status_code == 404

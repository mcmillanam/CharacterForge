import pytest

from app.main import validate_character


def test_default_character_attributes():
    """Verify that missing attributes receive default values."""

    character = validate_character(
        {
            "name": "Test Warrior",
            "race": "Human",
            "character_class": "Warrior",
        }
    )

    assert character["level"] == 1
    assert character["health"] == 100
    assert character["mana"] == 50
    assert character["strength"] == 10
    assert character["dexterity"] == 10
    assert character["intelligence"] == 10


def test_invalid_data_type():
    """Reject data that is not a dictionary."""

    with pytest.raises(TypeError, match="A JSON object is required"):
        validate_character("Invalid data")


def test_missing_name():
    """Reject characters without a name."""

    with pytest.raises(ValueError, match="name is required"):
        validate_character(
            {
                "race": "Human",
                "character_class": "Warrior",
            }
        )


def test_negative_level():
    """Reject characters with an invalid level."""

    with pytest.raises(ValueError, match="level is outside"):
        validate_character(
            {
                "name": "Test Warrior",
                "race": "Human",
                "character_class": "Warrior",
                "level": -1,
            }
        )

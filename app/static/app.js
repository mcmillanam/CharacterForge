const form = document.getElementById("character-form");
const characterList = document.getElementById("character-list");
const message = document.getElementById("message");
const submitButton = document.getElementById("submit-button");
const cancelButton = document.getElementById("cancel-button");

let editingId = null;

const numericFields = [
    "level",
    "health",
    "mana",
    "strength",
    "dexterity",
    "intelligence"
];


// Send requests to our Flask API
async function apiRequest(url, method = "GET", data = null) {
    const options = { method };

    if (data !== null) {
        options.headers = {
            "Content-Type": "application/json"
        };

        options.body = JSON.stringify(data);
    }

    const response = await fetch(url, options);
    const result = await response.json();

    if (!response.ok) {
        throw new Error(result.error || "Request failed.");
    }

    return result;
}


// Display success or error messages
function showMessage(text, isError = false) {
    message.textContent = text;
    message.classList.toggle("error", isError);
    message.hidden = false;
}


// Check application and database readiness
async function checkServer() {
    const status = document.getElementById("server-status");

    try {
        await apiRequest("/ready");

        status.textContent = "● Server and database online";
        status.className = "online";

    } catch (error) {
        status.textContent = "● Server or database unavailable";
        status.className = "offline";
    }
}


// Update the dashboard statistics
function updateDashboard(characters) {
    document.getElementById("total-characters").textContent =
        characters.length;

    const totalLevels = characters.reduce(
        (total, character) => total + character.level,
        0
    );

    const average = characters.length
        ? (totalLevels / characters.length).toFixed(1)
        : 0;

    const highest = characters.reduce(
        (max, character) => Math.max(max, character.level),
        0
    );

    document.getElementById("average-level").textContent = average;
    document.getElementById("highest-level").textContent = highest;
}


// Create a character statistic row
function createStat(label, value, className = "") {
    const row = document.createElement("div");
    row.className = "character-stat";

    const title = document.createElement("span");
    title.textContent = label;

    const stat = document.createElement("strong");
    stat.textContent = value;
    stat.className = className;

    row.append(title, stat);

    return row;
}


// Create an action button
function createButton(text, className, handler) {
    const button = document.createElement("button");

    button.type = "button";
    button.textContent = text;
    button.className = className;

    button.addEventListener("click", async () => {
        button.disabled = true;

        try {
            await handler();
        } finally {
            button.disabled = false;
        }
    });

    return button;
}


// Display one character
function createCharacterCard(character) {
    const card = document.createElement("article");
    card.className = "character-card";

    const name = document.createElement("h3");
    name.textContent = character.name;

    const subtitle = document.createElement("p");
    subtitle.className = "character-subtitle";
    subtitle.textContent =
        `${character.race} | ${character.character_class}`;

    card.append(name, subtitle);

    card.append(
        createStat("Level", character.level),
        createStat("Health (HP)", character.health, "health"),
        createStat("Mana (MP)", character.mana, "mana"),
        createStat("Strength", character.strength),
        createStat("Dexterity", character.dexterity),
        createStat("Intelligence", character.intelligence)
    );

    const actions = document.createElement("div");
    actions.className = "actions";

    actions.append(
        createButton("Level Up", "level-up",
            () => levelUp(character.id)),

        createButton("Edit", "secondary",
            () => editCharacter(character)),

        createButton("Delete", "danger",
            () => deleteCharacter(character.id))
    );

    card.append(actions);

    return card;
}


// Retrieve characters from PostgreSQL through Flask
async function loadCharacters() {
    try {
        const characters = await apiRequest("/api/characters");

        characterList.replaceChildren();

        if (characters.length === 0) {
            characterList.textContent =
                "No characters yet. Create your first adventurer!";
        }

        for (const character of characters) {
            characterList.append(createCharacterCard(character));
        }

        updateDashboard(characters);

    } catch (error) {
        showMessage(error.message, true);
    }
}


// Reset the character form
function resetForm() {
    editingId = null;

    form.reset();

    document.getElementById("form-title").textContent =
        "Create Character";

    submitButton.textContent = "Create Character";
    cancelButton.hidden = true;
}


// Create or update a character
form.addEventListener("submit", async (event) => {
    event.preventDefault();

    const data = Object.fromEntries(new FormData(form));

    for (const field of numericFields) {
        data[field] = Number(data[field]);
    }

    submitButton.disabled = true;

    try {
        if (editingId === null) {
            await apiRequest("/api/characters", "POST", data);

            showMessage("Character created successfully!");

        } else {
            await apiRequest(
                `/api/characters/${editingId}`,
                "PUT",
                data
            );

            showMessage("Character updated successfully!");
        }

        resetForm();
        await loadCharacters();

    } catch (error) {
        showMessage(error.message, true);

    } finally {
        submitButton.disabled = false;
    }
});


// Populate the form for editing
function editCharacter(character) {
    editingId = character.id;

    const fields = [
        "name",
        "race",
        "character_class",
        ...numericFields
    ];

    for (const field of fields) {
        const control = form.elements.namedItem(field);
        control.value = character[field];
    }

    document.getElementById("form-title").textContent =
        `Edit ${character.name}`;

    submitButton.textContent = "Save Changes";
    cancelButton.hidden = false;

    form.scrollIntoView({
        behavior: "smooth"
    });
}


// Cancel editing
cancelButton.addEventListener("click", resetForm);


// Increase a character's level
async function levelUp(id) {
    try {
        const character = await apiRequest(
            `/api/characters/${id}/level-up`,
            "POST"
        );

        if (editingId === id) {
            resetForm();
        }

        showMessage(
            `${character.name} reached level ${character.level}!`
        );

        await loadCharacters();

    } catch (error) {
        showMessage(error.message, true);
    }
}


// Delete a character
async function deleteCharacter(id) {
    if (!confirm("Are you sure you want to delete this character?")) {
        return;
    }

    try {
        await apiRequest(`/api/characters/${id}`, "DELETE");

        if (editingId === id) {
            resetForm();
        }

        showMessage("Character deleted successfully!");

        await loadCharacters();

    } catch (error) {
        showMessage(error.message, true);
    }
}


// Initial page load
checkServer();
loadCharacters();

// Update server status every five seconds
setInterval(checkServer, 5000);

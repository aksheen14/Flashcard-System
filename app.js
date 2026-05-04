let decks = {};
let currentDeckId = null;
let currentIndex = 0;
let isBackVisible = false;

const defaultDeck = {
  id: "spanish-basics",
  name: "Spanish Basics",
  cards: [
    {
      id: 1,
      front: "What is the Spanish word for apple?",
      back: "Manzana",
      difficulty: "Easy",
      note: "Remember the final -a for feminine nouns.",
    },
    {
      id: 2,
      front: "Which verb means to learn in Spanish?",
      back: "Aprender",
      difficulty: "Medium",
      note: "A-pren-der. It's a regular -er verb.",
    },
    {
      id: 3,
      front: "How do you say library in Spanish?",
      back: "Biblioteca",
      difficulty: "Medium",
      note: "Not biblioteca, but biblioteca. Two i's!",
    },
    {
      id: 4,
      front: "What is the front side of a flashcard?",
      back: "The question or prompt.",
      difficulty: "Easy",
      note: "The front gives you the clue you need to recall the answer.",
    },
    {
      id: 5,
      front: "What does SRS stand for?",
      back: "Spaced Repetition System.",
      difficulty: "Hard",
      note: "SRS helps you review cards just before you forget them.",
    },
  ],
};

const progressLabel = document.getElementById("progress-label");
const cardState = document.getElementById("card-state");
const cardText = document.getElementById("card-text");
const cardSubtitle = document.getElementById("card-subtitle");
const difficultyPill = document.getElementById("difficulty-pill");
const flashcard = document.getElementById("flashcard");
const flipButton = document.getElementById("flip-button");
const deleteButton = document.getElementById("delete-button");
const ratingButtons = document.querySelectorAll(".rating-button");
const sessionNote = document.getElementById("session-note");
const correctBtn = document.querySelector(".correct-btn");
const incorrectBtn = document.querySelector(".incorrect-btn");
const fileInput = document.getElementById("file-input");
const uploadMessage = document.getElementById("upload-message");
const manualForm = document.getElementById("manual-form");
const frontInput = document.getElementById("front-input");
const backInput = document.getElementById("back-input");
const noteInput = document.getElementById("note-input");
const difficultyInput = document.getElementById("difficulty-input");
const deckSelect = document.getElementById("deck-select");
const newDeckBtn = document.getElementById("new-deck-btn");
const deckName = document.getElementById("deck-name");
const confidencePanel = document.querySelector(".confidence-panel");
let currentCorrectness = null;
let showUploadPanel = false;
const uploadPanel = document.querySelector(".upload-panel");
const uploadGrid = document.querySelector(".upload-grid");
const cardStage = document.querySelector(".card-stage");
const deleteDeckBtn = document.getElementById("delete-deck-btn");
const finishUploadBtn = document.getElementById("finish-upload-btn");

function getCurrentDeck() {
  return decks[currentDeckId] || null;
}

function getCurrentCards() {
  const deck = getCurrentDeck();
  return deck ? deck.cards : [];
}

function saveDecks() {
  localStorage.setItem("decks", JSON.stringify(decks));
  localStorage.setItem("currentDeckId", currentDeckId);
}

function loadDecks() {
  const saved = localStorage.getItem("decks");
  const savedDeckId = localStorage.getItem("currentDeckId");

  if (saved) {
    try {
      decks = JSON.parse(saved);
      currentDeckId = savedDeckId || Object.keys(decks)[0];
    } catch {
      decks = { [defaultDeck.id]: defaultDeck };
      currentDeckId = defaultDeck.id;
    }
  } else {
    decks = { [defaultDeck.id]: defaultDeck };
    currentDeckId = defaultDeck.id;
  }
}

function updateDeckSelector() {
  deckSelect.innerHTML = "";
  Object.entries(decks).forEach(([id, deck]) => {
    const option = document.createElement("option");
    option.value = id;
    option.textContent = deck.name + " (" + deck.cards.length + ")";
    option.selected = id === currentDeckId;
    deckSelect.appendChild(option);
  });
}

function switchDeck(deckId) {
  currentDeckId = deckId;
  currentIndex = 0;
  isBackVisible = false;
  showUploadPanel = false;
  saveDecks();
  updateDeckSelector();
  deckName.textContent = getCurrentDeck().name;
  renderCard();
}

function createNewDeck() {
  const name = prompt("Enter deck name:");
  if (!name) return;

  const id = "deck-" + Date.now();
  decks[id] = {
    id: id,
    name: name,
    cards: [],
  };
  currentDeckId = id;
  currentIndex = 0;
  isBackVisible = false;
  showUploadPanel = true;
  saveDecks();
  updateDeckSelector();
  deckName.textContent = name;
  renderCard();
}

function deleteDeck(deckId) {
  if (Object.keys(decks).length === 1) {
    alert("You must have at least one deck.");
    return;
  }
  if (!confirm('Delete "' + decks[deckId].name + '"?')) return;

  delete decks[deckId];
  currentDeckId = Object.keys(decks)[0];
  currentIndex = 0;
  isBackVisible = false;
  saveDecks();
  updateDeckSelector();
  deckName.textContent = getCurrentDeck().name;
  renderCard();
}

function renderCard() {
  const cards = getCurrentCards();

  if (!cards.length) {
    progressLabel.textContent = "0 / 0";
    difficultyPill.textContent = "—";
    cardState.textContent = "No cards";
    cardText.textContent = "Upload a JSON file or add a card manually to begin.";
    cardSubtitle.textContent = "You can also connect this UI to a backend later.";
    ratingButtons.forEach(function(button) { button.disabled = true; });
    deleteButton.disabled = true;
    confidencePanel.classList.add("hidden");
    if (showUploadPanel) {
      uploadPanel.classList.remove("hidden");
      uploadGrid.classList.remove("hidden");
      cardStage.classList.add("hidden");
    } else {
      uploadPanel.classList.add("hidden");
      uploadGrid.classList.add("hidden");
      cardStage.classList.remove("hidden");
    }
    return;
  }

  if (showUploadPanel) {
    uploadPanel.classList.remove("hidden");
    uploadGrid.classList.remove("hidden");
    cardStage.classList.add("hidden");
  } else {
    uploadPanel.classList.add("hidden");
    uploadGrid.classList.add("hidden");
    cardStage.classList.remove("hidden");
  }

  const card = cards[currentIndex];
  progressLabel.textContent = (currentIndex + 1) + " / " + cards.length;
  difficultyPill.textContent = card.difficulty;
  ratingButtons.forEach(function(button) { button.disabled = false; });
  deleteButton.disabled = false;
  confidencePanel.classList.add("hidden");
  currentCorrectness = null;
  sessionNote.textContent = "Did you get it right? Select Yes or No.";

  if (isBackVisible) {
    cardState.textContent = "Back";
    cardText.textContent = card.back;
    cardSubtitle.textContent = card.note;
    flashcard.classList.add("show-back");
  } else {
    cardState.textContent = "Front";
    cardText.textContent = card.front;
    cardSubtitle.textContent = "Tap Flip to reveal the answer.";
    flashcard.classList.remove("show-back");
  }
}

function nextCard() {
  const cards = getCurrentCards();
  currentIndex += 1;
  isBackVisible = false;
  if (currentIndex >= cards.length) {
    currentIndex = 0;
    sessionNote.textContent = "Nice job! You finished the session. You can now connect this UI to a backend and swap the cards for live content.";
  }
  renderCard();
}

function deleteCard() {
  const cards = getCurrentCards();
  if (!cards.length) return;

  if (!confirm("Delete this card?")) return;

  const card = cards[currentIndex];
  const idx = cards.findIndex(function(c) { return c.id === card.id; });
  cards.splice(idx, 1);
  saveDecks();

  if (currentIndex >= cards.length && currentIndex > 0) {
    currentIndex--;
  }
  isBackVisible = false;
  renderCard();
}

function normalizeDifficulty(value) {
  const normalized = String(value || "Easy").trim();
  return ["Easy", "Medium", "Hard"].includes(normalized) ? normalized : "Easy";
}

function getNextCardId() {
  const cards = getCurrentCards();
  return cards.reduce(function(max, card) { return Math.max(max, card.id || 0); }, 0) + 1;
}

function showUploadMessage(text, type) {
  if (!type) type = "info";
  uploadMessage.textContent = text;
  uploadMessage.className = "upload-message upload-message--" + type;
}

function addCards(newCards) {
  const cards = getCurrentCards();
  const validCards = newCards
    .filter(function(item) { return item && typeof item === "object"; })
    .map(function(raw) {
      const front = String(raw.front || "").trim();
      const back = String(raw.back || "").trim();
      if (!front || !back) return null;
      return {
        id: getNextCardId(),
        front: front,
        back: back,
        difficulty: normalizeDifficulty(raw.difficulty),
        note: String(raw.note || "").trim(),
      };
    })
    .filter(Boolean);

  if (!validCards.length) {
    showUploadMessage("No valid flashcards were found. Each card needs a front and a back.", "error");
    return;
  }

  cards.push.apply(cards, validCards);
  saveDecks();
  currentIndex = cards.length - validCards.length;
  isBackVisible = false;
  showUploadPanel = true;
  renderCard();
  showUploadMessage("Added " + validCards.length + " new card" + (validCards.length === 1 ? "" : "s") + ".", "success");
}

fileInput.addEventListener("change", function(event) {
  const file = event.target.files?.[0];
  if (!file) return;

  if (!file.type.includes("json") && !file.name.endsWith(".json")) {
    showUploadMessage("Please upload a JSON file.", "error");
    event.target.value = "";
    return;
  }

  const reader = new FileReader();
  reader.onload = function() {
    try {
      const data = JSON.parse(reader.result);
      const cardsToAdd = Array.isArray(data) ? data : [data];
      addCards(cardsToAdd);
    } catch {
      showUploadMessage("Invalid JSON file. Please upload a valid array of cards.", "error");
    }
    event.target.value = "";
  };
  reader.readAsText(file);
});

manualForm.addEventListener("submit", function(event) {
  event.preventDefault();
  addCards([
    {
      front: frontInput.value,
      back: backInput.value,
      difficulty: difficultyInput.value,
      note: noteInput.value,
    },
  ]);
  frontInput.value = "";
  backInput.value = "";
  noteInput.value = "";
  difficultyInput.value = "Easy";
});

flipButton.addEventListener("click", function() {
  isBackVisible = !isBackVisible;
  renderCard();
});

deleteButton.addEventListener("click", deleteCard);

ratingButtons.forEach(function(button) {
  button.addEventListener("click", function() {
    if (currentCorrectness === null) {
      sessionNote.textContent = "First tell me if you got it right, then choose your confidence level.";
      return;
    }

    const rating = button.dataset.rating;
    const cards = getCurrentCards();
    const card = cards[currentIndex];
    card.lastRating = rating;
    card.correct = currentCorrectness;

    sessionNote.textContent =
      'Marked correct and rated "' + rating + '" for: ' + card.front;

    saveDecks();
    currentCorrectness = null;
    confidencePanel.classList.add("hidden");

    setTimeout(function() {
      nextCard();
      sessionNote.textContent = "Did you get it right? Select Yes or No.";
    }, 450);
  });
});

correctBtn.addEventListener("click", function() {
  currentCorrectness = true;
  confidencePanel.classList.remove("hidden");
  sessionNote.textContent = "Great! Now select your confidence level.";
});

incorrectBtn.addEventListener("click", function() {
  currentCorrectness = false;
  const cards = getCurrentCards();
  const card = cards[currentIndex];
  card.correct = false;
  sessionNote.textContent = 'Marked incorrect for: ' + card.front;
  saveDecks();
  setTimeout(function() {
    nextCard();
    sessionNote.textContent = "Did you get it right? Select Yes or No.";
  }, 450);
});

deckSelect.addEventListener("change", function(e) {
  switchDeck(e.target.value);
});

newDeckBtn.addEventListener("click", createNewDeck);

finishUploadBtn.addEventListener("click", function() {
  showUploadPanel = false;
  renderCard();
});

deleteDeckBtn.addEventListener("click", function() {
  deleteDeck(currentDeckId);
});

loadDecks();
updateDeckSelector();
deckName.textContent = getCurrentDeck().name;
renderCard();

# Flashcard-System

This branch contains a static frontend prototype for a flashcard memorizer app.

## Run the frontend locally

1. Open `index.html` directly in your browser.
2. Or run a simple web server from this folder:

```powershell
cd c:\Users\RRCFAMILY\Flashcard-System
python -m http.server 8000
```

Then open `http://localhost:8000`.

## Upload your own flashcards

- Use the file upload area to import a JSON deck.
- Or add cards directly using the manual card form.
- Cards are saved locally in your browser so your deck persists on refresh.

## What’s included

- `index.html` — the page structure and review experience
- `styles.css` — responsive styling and card layout
- `app.js` — sample flashcard logic, card flipping, and rating buttons

## Next step

This UI is built from scratch and can be connected later to the backend via `/review` and `/submit` endpoints.

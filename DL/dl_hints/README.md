# DL Hints Module

This folder is Trinabh's part of the project: generating helpful hints for flashcards.

The goal is not to build the frontend or backend yet. The goal is to provide a small Python module that the backend can call later.

## Responsibility

Given a flashcard question and answer, return progressive hints that help the learner without immediately revealing the answer.

This module uses a Hugging Face transformer text-generation model to create hints from the flashcard, related cards, deck name, and ML difficulty rating.

Example:

```python
from dl_hints import ContextCard, FlashcardPrompt, HintGenerator

generator = HintGenerator()
prompt = FlashcardPrompt(
    question="What process do plants use to convert sunlight into energy?",
    answer="photosynthesis",
    deck_name="Plant biology",
    difficulty=8,
    context_cards=(
        ContextCard(
            question="What pigment absorbs sunlight in plants?",
            answer="chlorophyll",
        ),
    ),
)

hints = generator.generate_hints(prompt)
model_prompt = generator.build_model_prompt(prompt)
```

Expected output shape:

```python
[
    Hint(level=1, text="Think about how plants make usable energy.", hint_type="model", source="deep_learning:google/flan-t5-base"),
    Hint(level=2, text="It involves sunlight and green pigments.", hint_type="model", source="deep_learning:google/flan-t5-base"),
    Hint(level=3, text="The answer starts with P.", hint_type="model", source="deep_learning:google/flan-t5-base"),
]
```

`build_model_prompt()` returns the prompt text passed into the transformer model.

## Model Setup

Install the DL dependencies before running model inference:

```bash
pip install -r DL/requirements.txt
```

The default model is `google/flan-t5-base`. It was chosen as the project default because FLAN-T5 is instruction-tuned for text-to-text tasks, and `base` gives better hint quality than `small` while staying more practical than `large` for local development. The first run may download model weights from Hugging Face.

If the model dependencies or weights are unavailable, `HintGenerator` can fall back to rule-based hints so the rest of the app can still run during development.

## Backend Contract

The backend should eventually pass:

- `question`: the front of the flashcard
- `answer`: the correct answer
- `deck_name`: optional deck name
- `difficulty`: ML-calculated card difficulty from 1 to 10
- `context_cards`: optional nearby cards from the same deck or topic

The module returns a list of `Hint` objects:

- `level`: hint difficulty/order
- `text`: hint shown to the user
- `hint_type`: `model` for transformer output, or a fallback category if model inference is unavailable
- `source`: identifies whether the hint came from the deep learning model or the fallback logic

## DL Implementation

The current implementation uses transformer inference through the `transformers` library.

Implementation flow:

1. Build a model prompt from the card question, answer, deck name, related cards, and ML difficulty.
2. Run the prompt through a text-to-text transformer model.
3. Parse the model response into individual hints.
4. Hide the full answer if the model accidentally includes it.
5. Return structured `Hint` objects for backend integration.

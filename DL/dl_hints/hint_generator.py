"""Hint generation interface for the flashcard system.

This module intentionally has no frontend or backend dependencies. The backend
can later import HintGenerator and call generate_hints for each flashcard.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable
import re


@dataclass(frozen=True)
class ContextCard:
    """Nearby card information that helps the model stay on topic."""

    question: str
    answer: str | None = None


@dataclass(frozen=True)
class FlashcardPrompt:
    """Input needed to produce hints for one flashcard."""

    question: str
    answer: str
    deck_name: str | None = None
    difficulty: int = 5
    context_cards: tuple[ContextCard, ...] = ()


@dataclass(frozen=True)
class Hint:
    """One hint returned to a learner."""

    level: int
    text: str
    hint_type: str
    source: str = "deep_learning"


class HintGenerator:
    """Generate progressive hints for a flashcard answer.

    Current status:
    - Uses a transformer text-generation model when model dependencies are installed.
    - Keeps the API stable for backend integration.
    - Falls back to deterministic hints only when model inference is unavailable.
    """

    def __init__(
        self,
        model_name: str = "google/flan-t5-base",
        model_pipeline: Callable[..., list[dict[str, Any]]] | None = None,
        use_model: bool = True,
        allow_rule_fallback: bool = True,
    ) -> None:
        self.model_name = model_name
        self._model_pipeline = model_pipeline
        self.use_model = use_model
        self.allow_rule_fallback = allow_rule_fallback

    def generate_hints(self, prompt: FlashcardPrompt, max_hints: int = 3) -> list[Hint]:
        question = prompt.question.strip()
        answer = prompt.answer.strip()

        if not question:
            raise ValueError("question must not be empty")
        if not answer:
            raise ValueError("answer must not be empty")
        self._validate_difficulty(prompt.difficulty)
        if max_hints < 1:
            return []

        if self.use_model:
            try:
                return self._generate_model_hints(prompt, max_hints)
            except (ImportError, OSError, RuntimeError, ValueError):
                if not self.allow_rule_fallback:
                    raise

        return self._generate_rule_hints(prompt, max_hints)

    def _generate_model_hints(self, prompt: FlashcardPrompt, max_hints: int) -> list[Hint]:
        model_pipeline = self._get_model_pipeline()
        model_prompt = self.build_model_prompt(prompt, max_hints)
        result = model_pipeline(
            model_prompt,
            max_new_tokens=180,
            do_sample=False,
        )

        generated_text = self._read_generated_text(result)
        hint_texts = self._parse_model_output(generated_text, prompt.answer, max_hints)

        if len(hint_texts) < max_hints:
            raise ValueError("model did not return enough usable hints")

        return [
            Hint(
                level=index + 1,
                text=text,
                hint_type="model",
                source=f"deep_learning:{self.model_name}",
            )
            for index, text in enumerate(hint_texts[:max_hints])
        ]

    def _generate_rule_hints(self, prompt: FlashcardPrompt, max_hints: int) -> list[Hint]:
        question = prompt.question.strip()
        answer = prompt.answer.strip()
        candidates = [
            self._concept_hint(question, prompt.deck_name),
            self._difficulty_hint(prompt.difficulty),
            self._first_letter_hint(answer),
            self._shape_hint(answer),
        ]

        return [
            Hint(level=index + 1, text=text, hint_type=hint_type, source="rule_fallback")
            for index, (hint_type, text) in enumerate(candidates[:max_hints])
        ]

    def build_model_prompt(self, prompt: FlashcardPrompt, max_hints: int = 3) -> str:
        """Create the text prompt used by the transformer hint model."""

        question = prompt.question.strip()
        answer = prompt.answer.strip()

        if not question:
            raise ValueError("question must not be empty")
        if not answer:
            raise ValueError("answer must not be empty")
        self._validate_difficulty(prompt.difficulty)

        difficulty_note = self._difficulty_note(prompt.difficulty)
        deck_context = self._deck_context(prompt)
        card_context = self._card_context(prompt)

        return "\n".join(
            [
                "Task: Generate topic-aware study hints for a flashcard app.",
                "Use the current card, nearby deck context, and ML difficulty rating.",
                "The hints must guide the learner toward the answer without revealing the answer.",
                "",
                "Current card:",
                f"- Front of card: {question}",
                f"- Back of card: {answer}",
                f"Deck context: {deck_context}",
                f"Related cards: {card_context}",
                f"ML difficulty: {prompt.difficulty}/10",
                f"Difficulty behavior: {difficulty_note}",
                "",
                "Output rules:",
                f"- Return exactly {max_hints} hints.",
                "- Write each hint on its own line.",
                "- Do not include the full answer text.",
                "- Lower difficulty should produce lighter hints.",
                "- Higher difficulty should produce more direct but still non-answer hints.",
                "- Hint 1: topic or concept clue.",
                "- Hint 2: context, relationship, or structure clue.",
                "- Hint 3: small recall clue such as initials or key property.",
            ]
        )

    def _get_model_pipeline(self) -> Callable[..., list[dict[str, Any]]]:
        if self._model_pipeline is None:
            try:
                from transformers import AutoModelForSeq2SeqLM, AutoTokenizer
            except ImportError as error:
                raise ImportError(
                    "Install DL dependencies with `pip install -r DL/requirements.txt` "
                    "to run transformer-based hint generation."
                ) from error

            tokenizer = AutoTokenizer.from_pretrained(self.model_name)
            model = AutoModelForSeq2SeqLM.from_pretrained(self.model_name)

            def generate_with_model(
                model_prompt: str,
                max_new_tokens: int = 180,
                do_sample: bool = False,
            ) -> list[dict[str, str]]:
                inputs = tokenizer(model_prompt, return_tensors="pt", truncation=True)
                outputs = model.generate(
                    **inputs,
                    max_new_tokens=max_new_tokens,
                    do_sample=do_sample,
                )
                generated_text = tokenizer.decode(outputs[0], skip_special_tokens=True)
                return [{"generated_text": generated_text}]

            self._model_pipeline = generate_with_model

        return self._model_pipeline

    def _read_generated_text(self, result: list[dict[str, Any]]) -> str:
        if not result:
            raise ValueError("model returned no output")

        first_result = result[0]
        text = first_result.get("generated_text") or first_result.get("summary_text")

        if not isinstance(text, str) or not text.strip():
            raise ValueError("model returned an empty hint response")

        return text.strip()

    def _parse_model_output(self, text: str, answer: str, max_hints: int) -> list[str]:
        raw_lines = re.split(r"\n+|(?<=\.)\s+(?=\d+[.)])", text)
        hints = []

        for line in raw_lines:
            cleaned = re.sub(r"^\s*(hint\s*)?\d+[.)\-:]\s*", "", line, flags=re.IGNORECASE)
            cleaned = cleaned.strip(" -\t")

            if not cleaned:
                continue

            cleaned = self._hide_answer(cleaned, answer)
            hints.append(cleaned)

            if len(hints) == max_hints:
                break

        return hints

    def _hide_answer(self, text: str, answer: str) -> str:
        if not answer:
            return text

        return re.sub(re.escape(answer), "[answer]", text, flags=re.IGNORECASE)

    def _concept_hint(self, question: str, deck_name: str | None) -> tuple[str, str]:
        keywords = self._extract_keywords(question)
        deck_text = f" from the {deck_name} deck" if deck_name else ""

        if keywords:
            return (
                "concept",
                f"Think about how {', '.join(keywords[:2])} connects to the answer{deck_text}.",
            )

        return ("concept", f"Focus on the main concept being asked about{deck_text}.")

    def _shape_hint(self, answer: str) -> tuple[str, str]:
        words = answer.split()
        word_count = len(words)

        if word_count == 1:
            return ("structure", f"The answer is one word with {len(answer)} characters.")

        return ("structure", f"The answer has {word_count} words.")

    def _difficulty_hint(self, difficulty: int) -> tuple[str, str]:
        return ("difficulty", self._difficulty_note(difficulty))

    def _first_letter_hint(self, answer: str) -> tuple[str, str]:
        initials = " ".join(word[0].upper() for word in answer.split() if word)
        return ("letter", f"The answer starts with: {initials}.")

    def _deck_context(self, prompt: FlashcardPrompt) -> str:
        if prompt.deck_name:
            return prompt.deck_name.strip()

        return "none provided"

    def _card_context(self, prompt: FlashcardPrompt) -> str:
        if not prompt.context_cards:
            return "none provided"

        context_lines = []

        for index, card in enumerate(prompt.context_cards[:5], start=1):
            question = card.question.strip()
            answer = card.answer.strip() if card.answer else ""

            if not question:
                continue

            if answer:
                context_lines.append(f"{index}. {question} -> {answer}")
            else:
                context_lines.append(f"{index}. {question}")

        return " | ".join(context_lines) or "none provided"

    def _difficulty_note(self, difficulty: int) -> str:
        if difficulty <= 3:
            return "Generate subtle hints because the ML scheduler marked this card easy."
        if difficulty <= 7:
            return "Generate medium-strength hints because the ML scheduler marked this card moderate."

        return "Generate more direct hints because the ML scheduler marked this card difficult."

    def _validate_difficulty(self, difficulty: int) -> None:
        if not 1 <= difficulty <= 10:
            raise ValueError("difficulty must be between 1 and 10")

    def _extract_keywords(self, text: str) -> list[str]:
        stop_words = {
            "a",
            "an",
            "and",
            "are",
            "as",
            "for",
            "how",
            "in",
            "is",
            "of",
            "on",
            "or",
            "the",
            "to",
            "what",
            "when",
            "where",
            "which",
            "who",
            "why",
        }
        words = re.findall(r"[A-Za-z][A-Za-z'-]*", text.lower())
        return [word for word in words if word not in stop_words and len(word) > 2]

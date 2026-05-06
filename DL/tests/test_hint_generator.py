import unittest

from dl_hints import ContextCard, FlashcardPrompt, HintGenerator


class HintGeneratorTest(unittest.TestCase):
    def test_generates_progressive_hints(self):
        generator = HintGenerator(use_model=False)
        prompt = FlashcardPrompt(
            question="What process do plants use to convert sunlight into energy?",
            answer="photosynthesis",
            deck_name="Plant biology",
            difficulty=8,
        )

        hints = generator.generate_hints(prompt)

        self.assertEqual(len(hints), 3)
        self.assertEqual(hints[0].level, 1)
        self.assertEqual(hints[1].hint_type, "difficulty")
        self.assertIn("marked this card difficult", hints[1].text)
        self.assertEqual(hints[2].text, "The answer starts with: P.")
        self.assertEqual(hints[2].source, "rule_fallback")

    def test_generates_hints_from_deep_learning_pipeline(self):
        def fake_model_pipeline(model_prompt, **kwargs):
            self.assertIn("Front of card:", model_prompt)
            self.assertEqual(kwargs["max_new_tokens"], 180)
            return [
                {
                    "generated_text": (
                        "1. Think about how plants make usable energy.\n"
                        "2. It involves sunlight and green pigments.\n"
                        "3. The answer starts with P."
                    )
                }
            ]

        generator = HintGenerator(model_pipeline=fake_model_pipeline)
        prompt = FlashcardPrompt(
            question="What process do plants use to convert sunlight into energy?",
            answer="photosynthesis",
            deck_name="Plant biology",
            difficulty=8,
        )

        hints = generator.generate_hints(prompt)

        self.assertEqual(len(hints), 3)
        self.assertEqual(hints[0].hint_type, "model")
        self.assertEqual(hints[0].source, "deep_learning:google/flan-t5-base")
        self.assertIn("plants make usable energy", hints[0].text)

    def test_builds_model_prompt_with_deck_card_context_and_ml_difficulty(self):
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
                ContextCard(question="Where does photosynthesis happen?"),
            ),
        )

        model_prompt = generator.build_model_prompt(prompt)

        self.assertIn("Use the current card, nearby deck context, and ML difficulty rating", model_prompt)
        self.assertIn("- Front of card: What process", model_prompt)
        self.assertIn("- Back of card: photosynthesis", model_prompt)
        self.assertIn("Deck context: Plant biology", model_prompt)
        self.assertIn("Related cards: 1. What pigment absorbs sunlight in plants? -> chlorophyll", model_prompt)
        self.assertIn("2. Where does photosynthesis happen?", model_prompt)
        self.assertIn("ML difficulty: 8/10", model_prompt)
        self.assertIn("marked this card difficult", model_prompt)

    def test_rejects_invalid_difficulty(self):
        generator = HintGenerator(use_model=False)
        prompt = FlashcardPrompt(
            question="What process do plants use to convert sunlight into energy?",
            answer="photosynthesis",
            difficulty=11,
        )

        with self.assertRaises(ValueError):
            generator.generate_hints(prompt)

    def test_rejects_empty_answer(self):
        generator = HintGenerator(use_model=False)
        prompt = FlashcardPrompt(question="What is the capital of France?", answer="")

        with self.assertRaises(ValueError):
            generator.generate_hints(prompt)


if __name__ == "__main__":
    unittest.main()

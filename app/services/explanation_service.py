"""
Synapse – Explanation Service (AI-Ready Placeholder)
Provides explanations for quiz answers.

Current implementation: returns static explanation from question.
Future: Replace _generate_ai_explanation() with LLM call (OpenAI / Gemini / local).
"""
from app.models.question import Question
from app.utils.enums import ExplanationType


class ExplanationService:
    """
    Abstraction layer for answer explanations.

    The interface is fixed. Only the _generate_ai_explanation()
    method needs to be swapped to plug in an LLM.
    """

    async def get_explanation(
        self,
        question: Question,
        selected_answers: list[str],
        is_correct: bool,
    ) -> str | None:
        """
        Return an explanation for this answer.
        Routes to static or AI-generated explanation based on question config.
        """
        if question.explanation_type == ExplanationType.AI_GENERATED:
            return await self._generate_ai_explanation(question, selected_answers, is_correct)
        return self._static_explanation(question, is_correct)

    def _static_explanation(self, question: Question, is_correct: bool) -> str | None:
        """Return stored explanation text (null-safe)."""
        if question.explanation_text:
            return question.explanation_text
        if is_correct:
            return "Correct! Well done."
        return f"The correct answer(s) are: {', '.join(question.correct_answers)}"

    async def _generate_ai_explanation(
        self,
        question: Question,
        selected_answers: list[str],
        is_correct: bool,
    ) -> str:
        """
        AI explanation hook — replace this method body with LLM call.

        Suggested prompt structure:
          - question_text
          - option labels + text
          - selected answer(s)
          - correct answer(s)
          - concept: topic_tags

        Future: OpenAI / Gemini / local LLM via LangChain or direct API.
        """
        # PLACEHOLDER — returns static fallback until LLM is integrated
        return self._static_explanation(question, is_correct) or ""

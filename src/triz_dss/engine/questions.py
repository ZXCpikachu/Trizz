"""Формирование вопросов только о недостающих фактах сессии."""

from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class Question:
    id: str
    fact: str
    text: str
    kind: str = "text"
    required: bool = False


BASIC_QUESTIONS = (
    Question("domain", "domain", "К какой предметной области относится задача?", "single", True),
    Question("object", "object", "Какой объект или процесс необходимо изменить?", required=True),
    Question("goal", "goal", "Какую характеристику требуется улучшить?", required=True),
    Question("resources", "resources", "Какие ресурсы доступны?"),
    Question("limits", "limits", "Какие изменения недопустимы?"),
)


def missing_questions(
    facts: dict[str, Any], answered: set[str], questions: tuple[Question, ...] = BASIC_QUESTIONS,
) -> list[Question]:
    return [question for question in questions
            if question.id not in answered and facts.get(question.fact) is None]

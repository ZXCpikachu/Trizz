"""Начальный словарный анализ: результаты являются предположениями."""

import re
from dataclasses import dataclass
from functools import lru_cache

import pymorphy3  # type: ignore[import-untyped]

from triz_dss.domain.models import AnalysisSession, Constraint, Contradiction


@dataclass(frozen=True)
class Token:
    original: str
    lemma: str
    part_of_speech: str | None


@lru_cache(maxsize=1)
def _morphology() -> pymorphy3.MorphAnalyzer:
    return pymorphy3.MorphAnalyzer()


def tokenize(text: str) -> list[Token]:
    """Сохраняет отрицания и исходную форму наряду с нормальной формой."""
    tokens = []
    analyzer = _morphology()
    for word in re.findall(r"[А-Яа-яЁё]+|\d+(?:[.,]\d+)?", text):
        parsed = analyzer.parse(word.lower())[0]
        tokens.append(Token(word, parsed.normal_form, parsed.tag.POS))
    return tokens


def analyze(text: str) -> AnalysisSession:
    text = text.strip()
    if len(text) < 10:
        raise ValueError("Опишите задачу подробнее: не менее 10 символов.")
    normalized = re.sub(r"\s+", " ", text.lower().replace("ё", "е"))
    session = AnalysisSession(text=text)
    session.facts["tokens"] = tokenize(text)
    if re.search(r"\b(сервер\w*|вычислен\w*|программ\w*)", normalized):
        session.facts["domain"] = "информационные технологии"
    if re.search(r"\bсервер\w*", normalized):
        session.facts["object"] = "сервер"
    if re.search(r"\b(производительност\w*|быстродействи\w*)", normalized):
        session.facts["goal"] = "повысить производительность"
    match = re.search(r"\bбез\s+([^,.!?;]+)", normalized)
    if match:
        session.constraints.append(Constraint(description=match.group(1).strip()))
    if session.facts.get("goal") and match:
        session.contradictions.append(Contradiction(
            kind="потенциальное техническое", improving="производительность",
            worsening=match.group(1).strip(), evidence=match.group(0)))
    return session

"""Общие проверки отрицания в формулировках задачи."""

import re

TRAILING = re.compile(
    r"\b(?:не\s+(?:нужно|требуется|надо|следует)|нет\s+необходимости)\b",
    re.IGNORECASE,
)
_TRAILING_AT_END = re.compile(TRAILING.pattern + r"\s*$", re.IGNORECASE)
_CONTRAST = re.compile(r"\b(?:но|однако|зато)\b", re.IGNORECASE)


def negated_tail(value: str) -> bool:
    """Отрицание в конце уже выделенного фрагмента («… не нужно»)."""
    return bool(_TRAILING_AT_END.search(value.rstrip(" \t\r\n.!?;,…")))


def negated_after(text: str, position: int) -> bool:
    """Проверить отрицание после найденной цели в той же клаузе.

    Противопоставление («но», «однако», «зато») закрывает область действия
    отрицания, чтобы «снизить потери, но это не требуется» не отменяло цель.
    """
    tail = re.split(r"[.!?;]", text[position:], maxsplit=1)[0]
    tail = _CONTRAST.split(tail, maxsplit=1)[0]
    return bool(TRAILING.search(tail))

"""Взвешенное ранжирование с явным учётом неизвестных оценок."""

from dataclasses import dataclass
from math import isfinite

DEFAULT_WEIGHTS = {"goal": 25.0, "constraints": 20.0, "principle": 15.0,
                   "feasibility": 15.0, "effectiveness": 10.0, "resources": 5.0,
                   "complexity": 5.0, "risks": 5.0}
MINIMIZED = frozenset({"resources", "complexity", "risks"})


@dataclass(frozen=True)
class Rating:
    score: float | None
    completeness: float
    normalized: dict[str, float | None]
    coverage: float = 0.0


def rank(scores: dict[str, float | None], weights: dict[str, float]) -> Rating:
    """Неизвестные критерии исключаются из суммы; полнота по числу критериев, охват по весам."""
    if not weights or any(not isfinite(w) or w < 0 for w in weights.values()):
        raise ValueError("Weights must be finite and non-negative")
    total = sum(weights.values())
    if not isfinite(total) or total <= 0:
        raise ValueError("At least one weight must be positive")
    normalized: dict[str, float | None] = {}
    weighted = known_weight = 0.0
    for name, weight in weights.items():
        value = scores.get(name)
        if value is None:
            normalized[name] = None
            continue
        if not isfinite(value) or not 0 <= value <= 1:
            raise ValueError(f"Invalid score for {name}")
        value = 1 - value if name in MINIMIZED else value
        normalized[name] = value
        weighted += weight * value
        known_weight += weight
    return Rating(100 * weighted / known_weight if known_weight else None,
                  sum(v is not None for v in normalized.values()) / len(weights), normalized, known_weight / total)

"""Прозрачный расчёт применимости приёмов по известным свидетельствам."""

from dataclasses import dataclass
from math import isfinite

DEFAULT_WEIGHTS = {"matrix": 0.30, "rules": 0.40, "domain": 0.15, "facts": 0.15}
DEFAULT_THRESHOLD = 0.5
_SOURCE_LABELS = {"matrix": "матрица", "rules": "правила", "domain": "область", "facts": "факты"}


@dataclass(frozen=True)
class PrincipleAssessment:
    number: int
    score: float | None
    evidence: dict[str, float | None]
    missing: tuple[str, ...]
    accepted: bool
    reason: str = ""


def assess_principles(
    evidence: dict[int, dict[str, float | None]],
    weights: dict[str, float] | None = None,
    threshold: float = DEFAULT_THRESHOLD,
) -> list[PrincipleAssessment]:
    """Оценивает все 40 приёмов, не заменяя неизвестные свидетельства нулями.

    Порог не делает неизвестные свидетельства положительными; решение с
    частичными данными должно отдельно маркироваться как условное.
    """
    selected_weights = dict(DEFAULT_WEIGHTS if weights is None else weights)
    if set(selected_weights) != set(DEFAULT_WEIGHTS):
        raise ValueError("Необходимо указать все четыре веса")
    if any(not isfinite(v) or v < 0 for v in selected_weights.values()) or not sum(selected_weights.values()):
        raise ValueError("Веса должны быть неотрицательными и не все нулевыми")
    if not isfinite(threshold) or not 0 <= threshold <= 1:
        raise ValueError("Порог должен быть в диапазоне от 0 до 1")
    if any(not 1 <= number <= 40 for number in evidence):
        raise ValueError("Номер приёма должен быть от 1 до 40")
    results = []
    for number in range(1, 41):
        values = evidence.get(number, {})
        if set(values) - set(selected_weights):
            raise ValueError("Неизвестный вид свидетельства")
        known_weight = 0.0
        weighted_sum = 0.0
        for key, weight in selected_weights.items():
            value = values.get(key)
            if value is not None:
                if not isfinite(value) or not 0 <= value <= 1:
                    raise ValueError("Оценка свидетельства должна быть от 0 до 1")
                known_weight += weight
                weighted_sum += weight * value
        score = weighted_sum / known_weight if known_weight else None
        missing = tuple(key for key in selected_weights if values.get(key) is None)
        primary = values.get("matrix") == 1.0 or values.get("rules") == 1.0
        accepted = score is not None and score >= threshold and primary
        if score is None:
            reason = "Нет данных: " + ", ".join(_SOURCE_LABELS[key] for key in missing)
        elif not primary and score >= threshold:
            reason = "Только область/факты: нет матрицы или сработавшего правила"
        elif not primary:
            reason = "Нет подтверждающего источника"
        elif score < threshold:
            reason = "Ниже порога"
        else:
            reason = "Прошёл"
        results.append(PrincipleAssessment(
            number, score, {key: values.get(key) for key in selected_weights},
            missing, accepted, reason,
        ))
    return results

"""Локальные настройки приложения; задачи и ответы здесь не хранятся."""

from math import isfinite
from typing import Any

from sqlalchemy.orm import Session

from triz_dss.engine.ranking import DEFAULT_WEIGHTS
from triz_dss.infrastructure.models import ApplicationSetting

WEIGHTS_KEY = "ranking_weights"


def validate_weights(value: Any) -> dict[str, float]:
    if not isinstance(value, dict) or set(value) != set(DEFAULT_WEIGHTS):
        raise ValueError("Необходимо указать все восемь весов критериев.")
    result: dict[str, float] = {}
    for key in DEFAULT_WEIGHTS:
        weight = value[key]
        if isinstance(weight, bool) or not isinstance(weight, int | float):
            raise TypeError("Веса должны быть числами от 0 до 100.")
        if not isfinite(weight) or not 0 <= weight <= 100:
            raise ValueError("Веса должны быть числами от 0 до 100.")
        result[key] = float(weight)
    if not any(result.values()):
        raise ValueError("Хотя бы один вес должен быть больше нуля.")
    return result


def load_weights(session: Session) -> dict[str, float]:
    item = session.get(ApplicationSetting, WEIGHTS_KEY)
    return dict(DEFAULT_WEIGHTS) if item is None else validate_weights(item.value)


def save_weights(session: Session, weights: dict[str, float]) -> None:
    checked = validate_weights(weights)
    item = session.get(ApplicationSetting, WEIGHTS_KEY)
    if item is None:
        session.add(ApplicationSetting(key=WEIGHTS_KEY, value=checked))
    else:
        item.value = checked
    session.flush()

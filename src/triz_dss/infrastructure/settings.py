"""Локальные настройки приложения; задачи и ответы здесь не хранятся."""

from math import isfinite
from typing import Any

from sqlalchemy.orm import Session

from triz_dss.engine.matching import DEFAULT_FUZZY_THRESHOLD
from triz_dss.engine.ranking import DEFAULT_WEIGHTS
from triz_dss.engine.selection import DEFAULT_THRESHOLD
from triz_dss.infrastructure.models import ApplicationSetting

WEIGHTS_KEY = "ranking_weights"
THRESHOLD_KEY = "principle_threshold"
FUZZY_KEY = "fuzzy_threshold"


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


def validate_threshold(value: Any) -> float:
    if isinstance(value, bool) or not isinstance(value, int | float):
        raise TypeError("Порог должен быть числом от 0 до 1.")
    if not isfinite(value) or not 0 <= value <= 1:
        raise ValueError("Порог должен быть числом от 0 до 1.")
    return float(value)


def load_threshold(session: Session) -> float:
    item = session.get(ApplicationSetting, THRESHOLD_KEY)
    return DEFAULT_THRESHOLD if item is None else validate_threshold(item.value)


def save_threshold(session: Session, threshold: float) -> None:
    checked = validate_threshold(threshold)
    item = session.get(ApplicationSetting, THRESHOLD_KEY)
    if item is None:
        session.add(ApplicationSetting(key=THRESHOLD_KEY, value=checked))
    else:
        item.value = checked
    session.flush()


def validate_fuzzy_threshold(value: Any) -> float:
    if isinstance(value, bool) or not isinstance(value, int | float):
        raise TypeError("Порог нечёткого сопоставления должен быть числом от 0,5 до 1.")
    if not isfinite(value) or not 0.5 <= value <= 1:
        raise ValueError("Порог нечёткого сопоставления должен быть числом от 0,5 до 1.")
    return float(value)


def load_fuzzy_threshold(session: Session) -> float:
    item = session.get(ApplicationSetting, FUZZY_KEY)
    return DEFAULT_FUZZY_THRESHOLD if item is None else validate_fuzzy_threshold(item.value)


def save_fuzzy_threshold(session: Session, threshold: float) -> None:
    checked = validate_fuzzy_threshold(threshold)
    item = session.get(ApplicationSetting, FUZZY_KEY)
    if item is None:
        session.add(ApplicationSetting(key=FUZZY_KEY, value=checked))
    else:
        item.value = checked
    session.flush()

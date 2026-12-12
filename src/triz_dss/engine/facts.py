"""Подготовка фактов задачи с учётом ручных уточнений пользователя."""

from typing import Any

EDITABLE_FACTS = frozenset({"domain", "object", "component", "goal", "resources", "limits"})


def apply_overrides(facts: dict[str, Any], overrides: dict[str, str]) -> dict[str, Any]:
    """Непустые уточнения имеют приоритет; исходные факты не изменяются."""
    if set(overrides) - EDITABLE_FACTS:
        raise ValueError("Неизвестное поле уточнения")
    result = dict(facts)
    for key, value in overrides.items():
        value = value.strip()
        if value:
            result[key] = value
    return result

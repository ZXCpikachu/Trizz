"""Согласованное сравнение управляемых фактов задачи."""

CONTROLLED_FACTS = frozenset({"domain", "object", "goal"})


def normalized_fact(value: object) -> str | None:
    """Нормализовать область, объект или цель для сопоставления."""
    if not isinstance(value, str):
        return None
    return " ".join(value.casefold().replace("ё", "е").split())

"""Проверка формализованных ограничений без предположений о неизвестном."""

from dataclasses import dataclass
from typing import Any

from triz_dss.domain.models import ConstraintStatus, Truth
from triz_dss.engine.rules import evaluate


@dataclass(frozen=True)
class Requirement:
    id: str
    description: str
    condition: dict[str, Any]
    mandatory: bool = True


@dataclass(frozen=True)
class ConstraintCheck:
    requirement: Requirement
    status: ConstraintStatus


def check_constraints(requirements: tuple[Requirement, ...], facts: dict[str, Any]) -> tuple[ConstraintCheck, ...]:
    """Истинность условия означает соблюдение, неизвестное не подменяется фактом."""
    if len({item.id for item in requirements}) != len(requirements):
        raise ValueError("Идентификаторы ограничений должны быть уникальными")
    status = {Truth.TRUE: ConstraintStatus.SATISFIED, Truth.FALSE: ConstraintStatus.VIOLATED,
              Truth.UNKNOWN: ConstraintStatus.UNKNOWN}
    return tuple(ConstraintCheck(item, status[evaluate(item.condition, facts)]) for item in requirements)


def textual_requirements(descriptions: tuple[str, ...]) -> tuple[Requirement, ...]:
    """Передать текстовые ограничения в вывод без выдуманной проверки решения."""
    return tuple(
        Requirement(
            id=f"text_{index}", description=description,
            mandatory=not description.casefold().startswith(("желательно ", "по возможности ", "желательно:")),
            condition={"fact": f"constraint_text_{index}", "operator": "equals", "value": True},
        )
        for index, description in enumerate(descriptions, start=1) if description.strip()
    )

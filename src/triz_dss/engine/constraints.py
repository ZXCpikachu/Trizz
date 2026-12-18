"""Проверка формализованных ограничений без предположений о неизвестном."""

import re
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


# Совпадение направления и показателя — повод для проверки, не доказательство нарушения.
_METRICS = (
    r"энергопотреблени\w*|потреблени\w* (?:электро)?энергии|расход\w* (?:электро)?энергии",
    r"(?:уров\w+ )?шум\w*",
    r"мощност\w*",
    r"стоимост\w*|затрат\w*|расход\w* на оборудование",
    r"масс(?:а|ы|у|ой)?|вес(?:а|ом)?",
    r"температур\w*|нагрев\w*",
    r"(?:расход\w* |потреблени\w* |объем\w* )?(?:оперативной )?памяти",
    r"задерж\w*|времени ответа",
)
_GROWTH = r"(?:рост|увеличени|повышени|увеличить|повысить)\w*"


def risk_conflicts(checks: tuple[ConstraintCheck, ...], risks: str) -> tuple[Requirement, ...]:
    pending = [c.requirement for c in checks if c.status is ConstraintStatus.UNKNOWN]
    if not pending or not risks:
        return ()
    text = " ".join(risks.casefold().replace("ё", "е").split())
    conflicts = []
    for req in pending:
        limit = " ".join(req.description.casefold().replace("ё", "е").split())
        for metric in _METRICS:
            term = rf"\b(?:{metric})\b"
            if req.condition.get("operator") in {"lt", "lte"}:
                restricted = re.search(term, limit)
            else:
                restricted = re.search(
                    rf"\b(?:без (?:роста|увеличения|повышения)|не увеличивать|не повышать) {term}"
                    rf"|{term} (?:не более|не выше|не долж(?:ен|на|но) расти)\b", limit
                )
            if restricted and re.search(
                rf"(?<!без )(?<!не )(?<!нет )(?<!не будет )\b{_GROWTH} {term}"
                rf"|{term} (?:может |могут )?(?:вырасти|возрасти|увеличиться|возрастет|вырастет)\b",
                text,
            ):
                conflicts.append(req)
                break
    return tuple(conflicts)

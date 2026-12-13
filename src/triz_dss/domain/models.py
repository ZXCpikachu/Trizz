"""Предметные модели без зависимостей от интерфейса и хранилища."""

from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Protocol


class Truth(Enum):
    TRUE = "true"
    FALSE = "false"
    UNKNOWN = "unknown"


class ConstraintStatus(Enum):
    SATISFIED = "satisfied"
    VIOLATED = "violated"
    UNKNOWN = "unknown"


@dataclass(frozen=True)
class Constraint:
    description: str
    mandatory: bool = True


@dataclass(frozen=True)
class Contradiction:
    kind: str
    improving: str | None = None
    worsening: str | None = None
    evidence: str = ""
    separation: tuple[str, ...] = ()


@dataclass(frozen=True)
class FactMeta:
    """Происхождение эвристически извлечённого факта, а не вероятность."""

    value: Any
    source: str
    method: str
    confidence: float
    confirmed: bool = False


@dataclass
class AnalysisSession:
    text: str
    facts: dict[str, Any] = field(default_factory=dict)
    constraints: list[Constraint] = field(default_factory=list)
    contradictions: list[Contradiction] = field(default_factory=list)
    answered_questions: set[str] = field(default_factory=set)
    fact_meta: dict[str, FactMeta] = field(default_factory=dict)


@dataclass(frozen=True)
class Rule:
    id: str
    conditions: dict[str, Any]
    conclusion: dict[str, Any]
    priority: int = 0
    enabled: bool = True


class RuleRepository(Protocol):
    def list_rules(self) -> list[Rule]: ...

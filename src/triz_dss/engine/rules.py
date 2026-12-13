"""Безопасное вычисление условий и прямой логический вывод."""

from collections.abc import Iterator
from dataclasses import dataclass
from typing import Any

from triz_dss.domain.models import Rule, Truth
from triz_dss.engine.normalization import CONTROLLED_FACTS, normalized_fact


def leaves(condition: dict[str, Any]) -> Iterator[dict[str, Any]]:
    if "fact" in condition:
        yield condition
    elif "not" in condition:
        yield from leaves(condition["not"])
    else:
        for child in condition.get("all", condition.get("any", [])):
            yield from leaves(child)


def invert(value: Truth) -> Truth:
    return {Truth.TRUE: Truth.FALSE, Truth.FALSE: Truth.TRUE, Truth.UNKNOWN: Truth.UNKNOWN}[value]


def evaluate(condition: dict[str, Any], facts: dict[str, Any]) -> Truth:
    """Вычисляет только явно разрешённые операции; произвольный код не исполняется."""
    if len(condition) == 1 and "not" in condition:
        return invert(evaluate(condition["not"], facts))
    for key in ("all", "any"):
        if len(condition) == 1 and key in condition:
            children = condition[key]
            if not isinstance(children, list) or not children:
                raise ValueError(f"{key} requires a non-empty list")
            values = [evaluate(child, facts) for child in children]
            if key == "all":
                return (Truth.FALSE if Truth.FALSE in values else
                        Truth.UNKNOWN if Truth.UNKNOWN in values else Truth.TRUE)
            return (Truth.TRUE if Truth.TRUE in values else
                    Truth.UNKNOWN if Truth.UNKNOWN in values else Truth.FALSE)
    if not isinstance(condition, dict) or set(condition) - {"fact", "operator", "value"}:
        raise ValueError("Invalid condition")
    name = condition.get("fact")
    op = condition.get("operator")
    if not isinstance(name, str) or not isinstance(op, str):
        raise TypeError("Condition requires fact and operator")
    if op not in {"exists", "missing", "equals", "not_equals", "in", "contains", "gt", "gte", "lt", "lte"}:
        raise ValueError(f"Unknown operator: {op}")
    present = name in facts and facts[name] is not None
    if op in {"exists", "missing"}:
        result = present if op == "exists" else not present
        return Truth.TRUE if result else Truth.FALSE
    if "value" not in condition:
        raise ValueError("Comparison requires value")
    if not present:
        return Truth.UNKNOWN
    left, right = facts[name], condition["value"]
    try:
        if op == "equals":
            result = (normalized_fact(left) == normalized_fact(right)
                      if name in CONTROLLED_FACTS else left == right)
        elif op == "not_equals":
            result = (normalized_fact(left) != normalized_fact(right)
                      if name in CONTROLLED_FACTS else left != right)
        elif op == "in":
            if name in CONTROLLED_FACTS and isinstance(right, (list, tuple, set, frozenset)):
                result = normalized_fact(left) in {normalized_fact(item) for item in right}
            else:
                result = left in right
        elif op == "contains": result = right in left
        elif op == "gt": result = left > right
        elif op == "gte": result = left >= right
        elif op == "lt": result = left < right
        else: result = left <= right
    except (TypeError, ValueError):
        return Truth.UNKNOWN
    return Truth.TRUE if result else Truth.FALSE


@dataclass(frozen=True)
class InferenceResult:
    facts: dict[str, Any]
    fired_rule_ids: tuple[str, ...]
    conflicts: tuple[str, ...]
    inputs: dict[str, dict[str, Any]]
    dependencies: dict[str, set[str]]


def infer(rules: list[Rule], initial_facts: dict[str, Any]) -> InferenceResult:
    """Каждое правило срабатывает не более раза, исходные факты не перезаписываются."""
    inputs: dict[str, dict[str, Any]] = {}
    dependencies: dict[str, set[str]] = {}
    producers: dict[str, str] = {}
    ids = [rule.id for rule in rules]
    if len(ids) != len(set(ids)):
        raise ValueError("Rule IDs must be unique")
    facts = dict(initial_facts)
    fired: list[str] = []
    conflicts: list[str] = []
    ordered = sorted((rule for rule in rules if rule.enabled), key=lambda r: (-r.priority, r.id))
    while True:
        changed = False
        for rule in ordered:
            if rule.id in fired or evaluate(rule.conditions, facts) is not Truth.TRUE:
                continue
            fired.append(rule.id)
            keys = dict.fromkeys(c["fact"] for c in leaves(rule.conditions))
            inputs[rule.id] = {k: facts[k] for k in keys if facts.get(k) is not None}
            deps = {producers[k] for k in keys if k in producers}
            dependencies[rule.id] = deps.union(*(dependencies[d] for d in deps))
            for name, value in rule.conclusion.items():
                if name in facts and facts[name] is not None and facts[name] != value:
                    conflicts.append(f"{rule.id}:{name}")
                elif name not in facts or facts[name] is None:
                    facts[name] = value
                    producers[name] = rule.id
                    changed = True
        if not changed:
            break
    return InferenceResult(facts, tuple(fired), tuple(conflicts), inputs, dependencies)

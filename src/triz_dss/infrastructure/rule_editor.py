"""Безопасный конструктор ограниченного набора условий правил."""

import math
import re
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from triz_dss.engine.normalization import normalized_fact
from triz_dss.infrastructure.expert_knowledge import SEEDED_RULE_IDS
from triz_dss.infrastructure.models import Domain, Principle, ProductionRule, SolutionTemplate

FACTS = {
    "repeated_operations": "Повторяющиеся вычисления",
    "variable_load": "Переменная нагрузка",
    "independent_operations": "Независимые операции",
    "redundant_operations": "Выявленные избыточные операции",
    "precomputation_possible": "Допустимый предварительный расчёт стабильных данных",
    "custom_condition": "Собственный вопрос",
}


def create_rule(session: Session, rule_id: str, fact: str, value: bool, *,
                domain: str = "информационные технологии", object_name: str = "сервер",
                question: str = "", kind: str = "boolean", options: str = "",
                expected: str = "", comparison: str = "gte") -> None:
    rule_id = rule_id.strip()
    if not re.fullmatch(r"[A-Za-z0-9_-]{1,100}", rule_id):
        raise ValueError("Идентификатор: до 100 латинских букв, цифр, дефисов и подчёркиваний.")
    if session.get(ProductionRule, rule_id) is not None:
        raise ValueError("Правило с таким идентификатором уже существует.")
    if fact not in FACTS or not isinstance(value, bool):
        raise ValueError("Выберите допустимый факт и его значение.")
    domain, object_name, question = domain.strip(), object_name.strip(), question.strip()
    if not domain or not object_name or len(object_name) > 200:
        raise ValueError("Укажите предметную область и объект длиной до 200 символов.")
    if session.scalar(select(Domain.id).where(Domain.name == domain, Domain.enabled.is_(True))) is None:
        raise ValueError("Выберите включённую предметную область из базы знаний.")
    spec: dict[str, object] | None = None
    operator = "equals"
    target: object = value
    if kind != "boolean":
        if fact != "custom_condition" or kind not in {"text", "number", "single", "multiple"}:
            raise ValueError("Недопустимый тип вопроса.")
        expected = expected.strip()
        if not expected or len(expected) > 500:
            raise ValueError("Введите условие срабатывания длиной до 500 символов.")
        spec = {"kind": kind}
        target = expected
        if kind == "number":
            try:
                target = float(expected.replace(",", "."))
            except ValueError:
                raise ValueError("Введите числовой порог.") from None
            if comparison not in {"lt", "lte", "equals", "gte", "gt"} or not math.isfinite(target):
                raise ValueError("Проверьте порог и знак сравнения.")
            operator = comparison
        elif kind == "text":
            operator = "contains"
        else:
            choices = [item.strip() for item in options.split(";")]
            if (not 2 <= len(choices) <= 30 or len(set(choices)) != len(choices)
                    or any(not item or len(item) > 100 for item in choices) or expected not in choices):
                raise ValueError("Укажите 2–30 разных вариантов через точку с запятой и один из них как условие.")
            spec["options"] = choices
            if kind == "multiple":
                operator = "contains"
    if fact == "custom_condition":
        if not question or len(question) > 500:
            raise ValueError("Укажите вопрос для пользовательского условия (до 500 символов).")
        fact = f"custom_rule_{rule_id}"
    else:
        question = ""
    conditions = {"all": [
        {"fact": "domain", "operator": "equals", "value": domain},
        {"fact": "object", "operator": "equals", "value": object_name},
        {"fact": fact, "operator": operator, "value": target},
    ]}
    session.add(ProductionRule(id=rule_id, conditions=conditions,
                               conclusion={f"matched_{rule_id}": True}, priority=0,
                               enabled=True, provenance="Пользовательская экспертная гипотеза; требует проверки",
                               question=question or None, answer_spec=spec))
    session.flush()


def set_rule_enabled(session: Session, rule_id: str, enabled: bool) -> None:
    rule = session.get(ProductionRule, rule_id)
    if rule is None:
        raise ValueError("Правило не найдено.")
    rule.enabled = enabled
    session.flush()


def delete_rule(session: Session, rule_id: str) -> None:
    rule = session.get(ProductionRule, rule_id)
    if rule is None:
        raise ValueError("Правило не найдено.")
    if rule_id in SEEDED_RULE_IDS or rule_id.startswith("WB_"):
        raise ValueError("Это правило создаётся при запуске; отключите его вместо удаления.")
    if session.scalar(select(SolutionTemplate.id).where(SolutionTemplate.rule_id == rule_id).limit(1)) is not None:
        raise ValueError("Сначала удалите или измените связанные шаблоны.")
    session.delete(rule)
    session.flush()


def _question_rules(session: Session, facts: dict[str, object]) -> set[str]:
    """A rule can govern a solution directly or prevent its use."""
    rows = (select(SolutionTemplate.rule_id, SolutionTemplate.evaluation)
            .join(Principle, Principle.id == SolutionTemplate.principle_id)
            .where(SolutionTemplate.enabled.is_(True), Principle.enabled.is_(True)))
    needed: set[str] = set()
    for rule_id, evaluation in session.execute(rows):
        settings = (evaluation or {}).get("generation", {})
        domain = settings.get("domain")
        if domain and facts.get("domain") and domain.casefold() != str(facts["domain"]).casefold():
            continue
        needed.add(rule_id)
        if rule_id.startswith("WB_R-"):
            needed.add(rule_id.removesuffix("_ALT"))
        if settings.get("blocked_by"):
            needed.add(settings["blocked_by"])
    return needed


def applicable_questions(session: Session, facts: dict[str, object],
                         specs: dict[str, dict[str, Any]] | None = None) -> list[tuple[str, str]]:
    """Вопрос задаётся только для подходящих области и объекта; ответ не угадывается."""
    from triz_dss.domain.models import Truth
    from triz_dss.engine.rules import evaluate

    result = []
    query = (select(ProductionRule)
             .where(ProductionRule.enabled.is_(True), ProductionRule.question.is_not(None),
                    ProductionRule.id.in_(_question_rules(session, facts)))
             .order_by(ProductionRule.id))
    # Родительское правило WB_R-NNN предшествует WB_R-NNN_ALT в порядке id.
    confirmed = dict(facts)
    goal = normalized_fact(facts.get("goal")) or ""
    capacity = "вместимост" in goal or "паллетомест" in goal
    for rule in session.scalars(query):
        if rule.id == "WAREHOUSE_SLOT" and capacity:
            continue
        if rule.id in {"WATER_LEAK", "AIR_LEAK"} and facts.get("no_leaks"):
            continue
        if rule.id == "AIR_LEAK" and facts.get("no_air_saving"):
            continue
        if rule.id == "PALLET_DENSITY" and (not capacity or facts.get("no_pallets")):
            continue
        children = rule.conditions.get("all", [])
        if not isinstance(children, list):
            continue
        custom = [item for item in children if isinstance(item, dict)
                  and item.get("fact") == f"custom_rule_{rule.id}"]
        preconditions = [item for item in children if item not in custom]
        if len(custom) != 1 or not preconditions or not all(isinstance(item, dict) for item in preconditions):
            continue
        if rule.question is not None and all(evaluate(item, confirmed) is Truth.TRUE for item in preconditions):
            if rule.id.startswith("WB_R-") and evaluate(custom[0], facts) is Truth.TRUE:
                confirmed.update(rule.conclusion)
            if specs is not None and rule.answer_spec:
                specs[f"custom_rule_{rule.id}"] = rule.answer_spec
            result.append((f"custom_rule_{rule.id}", rule.question))
    return result


def workbook_scenario_questions(session: Session, facts: dict[str, object], *,
                                matched_only: bool = False) -> list[tuple[str, str]]:
    """Явное подтверждение предмета и цели, без вывода по словам."""
    import json
    from importlib.resources import files

    domain = normalized_fact(facts.get("domain"))
    if not domain:
        return []
    resource = files("triz_dss.infrastructure").joinpath("data", "workbook_knowledge.json")
    entries = json.loads(resource.read_text(encoding="utf-8"))["rules"]
    available = set(session.scalars(
        select(ProductionRule.id)
        .join(SolutionTemplate, SolutionTemplate.rule_id == ProductionRule.id)
        .join(Principle, Principle.id == SolutionTemplate.principle_id)
        .where(ProductionRule.enabled.is_(True), SolutionTemplate.enabled.is_(True),
               Principle.enabled.is_(True))
    ))
    parents = {rid.removesuffix("_ALT") for rid in available if rid.endswith("_ALT")}
    if parents:
        available.update(session.scalars(select(ProductionRule.id).where(
            ProductionRule.id.in_(parents), ProductionRule.enabled.is_(True))))
    matches = facts.get("workbook_matches")
    matches = matches if isinstance(matches, dict) else {}

    def evidence(kind: str) -> set[str]:
        values = matches.get(kind, ())
        result: set[str] = set()
        if isinstance(values, tuple):
            for value in values:
                if isinstance(value, str):
                    normalized = normalized_fact(value)
                    if normalized:
                        result.add(normalized)
        explicit = normalized_fact(facts.get(kind))
        if explicit:
            result.add(explicit)
        return result

    objects, goals = evidence("object"), evidence("goal")
    candidates = [entry for entry in entries
                  if normalized_fact(entry["domain"]) == domain and "WB_" + entry["id"] in available]

    def priority(entry: dict[str, str]) -> tuple[int, str]:
        object_match = normalized_fact(entry["object"]) in objects
        goal_match = normalized_fact(entry["goal"]) in goals
        return (-int(object_match) - int(goal_match), entry["id"])

    if matched_only:
        candidates = [entry for entry in candidates if priority(entry)[0] < 0]
        if any(normalized_fact(entry["object"]) in objects for entry in candidates):
            candidates = [entry for entry in candidates if normalized_fact(entry["object"]) in objects]
        candidates = [entry for entry in candidates
                      if not (entry["id"] == "R-081" and (
                          facts.get("fixed_storage_height") or "повысить производительность" in goals))
                      and not (entry["id"] == "R-106" and facts.get("no_exhaust"))]
    candidates.sort(key=priority)
    return [
        (f"workbook_{entry['scenario_fact']}",
         f"Ваша задача касается «{entry['object']}» и цели «{entry['goal']}»?")
        for entry in candidates
    ]


def enabled_fact_questions(session: Session, facts: dict[str, object]) -> set[str]:
    """Only request facts used by a feasible rule with at least one enabled output."""
    from triz_dss.domain.models import Truth
    from triz_dss.engine.rules import evaluate, leaves

    query = (select(ProductionRule.conditions)
             .where(ProductionRule.enabled.is_(True), ProductionRule.flow.is_(None),
                    ProductionRule.id.in_(_question_rules(session, facts))))
    needed = set()
    for condition in session.scalars(query):
        keys = {leaf["fact"] for leaf in leaves(condition)} & FACTS.keys()
        if keys and evaluate(condition, facts) is not Truth.FALSE:
            needed.update(keys)
    return needed

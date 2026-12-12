"""Ограниченный сквозной сценарий с явно обозначенными экспертными гипотезами."""

from dataclasses import dataclass, field, replace
from typing import Any

from triz_dss.domain.models import ConstraintStatus, Rule, Truth
from triz_dss.engine.assessment import scores_for, verified_checks
from triz_dss.engine.constraints import ConstraintCheck, Requirement
from triz_dss.engine.ranking import DEFAULT_WEIGHTS, MINIMIZED, Rating, rank
from triz_dss.engine.rules import evaluate, infer
from triz_dss.engine.selection import PrincipleAssessment, assess_principles


@dataclass(frozen=True)
class Template:
    id: str
    title: str
    principle: int
    rule_id: str
    recommendation: str
    risks: str
    expert: dict[str, float] = field(default_factory=dict)
    details: dict[str, str] = field(default_factory=dict)
    flow: dict[str, Any] = field(default_factory=dict)


# Авторские гипотезы, не классические данные ТРИЗ. Не являются готовыми
# решениями без подтверждения конкретных условий задачи.
TEMPLATES = (
    Template("cache", "Кеширование повторных вычислений", 10, "IT_REPEAT",
             "Исследовать кеширование повторных вычислений на сервере и измерить эффект.",
             "Расход памяти и устаревание кешированных данных."),
    Template("distribute", "Динамическое распределение ресурсов", 15, "IT_VARIABLE",
             "Исследовать перераспределение ресурсов сервера по изменению нагрузки.",
             "Накладные расходы управления и задержки переключения."),
    Template("parallel", "Разделение независимых операций", 1, "IT_INDEPENDENT",
             "Исследовать параллельное выполнение независимых операций сервера.",
             "Накладные расходы синхронизации и возможное увеличение энергопотребления."),
    Template("eliminate", "Исключение избыточных операций", 2, "IT_REDUNDANT",
             "Проверить выявленные избыточные операции сервера и исключить те, которые не нужны результату.",
             "Удаление операции может нарушить скрытую зависимость или требования к результату."),
    Template("precompute", "Предварительная подготовка данных", 10, "IT_PRECOMPUTE",
             "Проверить возможность заранее вычислять и обновлять стабильные данные для сервера.",
             "Подготовка требует ресурсов и может использовать устаревшие данные."),
)


def _rule(rule_id: str, fact: str) -> Rule:
    return Rule(rule_id, {"all": [
        {"fact": "domain", "operator": "equals", "value": "информационные технологии"},
        {"fact": "object", "operator": "equals", "value": "сервер"},
        {"fact": "goal", "operator": "equals", "value": "повысить производительность"},
        {"fact": fact, "operator": "equals", "value": True},
    ]}, {f"matched_{rule_id}": True})


RULES = (_rule("IT_REPEAT", "repeated_operations"), _rule("IT_VARIABLE", "variable_load"),
         _rule("IT_INDEPENDENT", "independent_operations"), _rule("IT_REDUNDANT", "redundant_operations"),
         _rule("IT_PRECOMPUTE", "precomputation_possible"))


@dataclass(frozen=True)
class Recommendation:
    template: Template
    rating: Rating
    conditional: bool
    explanation: str
    constraint_checks: tuple[ConstraintCheck, ...] = ()
    sources: dict[str, str] = field(default_factory=dict)


@dataclass(frozen=True)
class WorkflowResult:
    recommendations: tuple[Recommendation, ...]
    assessments: tuple[PrincipleAssessment, ...]
    fired_rules: tuple[str, ...]
    matrix_available: bool
    exclusions: dict[str, str] = field(default_factory=dict)
    rejected: dict[int, list[str]] = field(default_factory=dict)


def solve(
    facts: dict[str, Any],
    matrix_principles: tuple[int, ...] | None = None,
    *,
    mandatory_constraints_present: bool = True,
    weights: dict[str, float] | None = None,
    requirements: tuple[Requirement, ...] = (),
    solution_facts: dict[str, dict[str, Any]] | None = None,
    answers: dict[str, dict[str, float]] | None = None,
    effects: dict[str, tuple[float, float, float]] | None = None,
    fact_labels: dict[str, str] | None = None,
    rules: tuple[Rule, ...] | None = None,
    templates: tuple[Template, ...] | None = None,
) -> WorkflowResult:
    """Срабатывание правил требует подтверждённых фактов; ограничения неизвестны.

    Матрица участвует в оценке всех приёмов лишь при явном выборе проверенной
    ячейки. Она не доказывает осуществимость конкретного решения.
    """
    if matrix_principles is not None and any(not 1 <= p <= 40 for p in matrix_principles):
        raise ValueError("Неверный номер приёма в матрице")
    active = RULES if rules is None else rules
    weights = DEFAULT_WEIGHTS if weights is None else weights
    if set(weights) != set(DEFAULT_WEIGHTS):
        raise ValueError("Укажите веса всех критериев.")
    rank({}, weights)
    inferred = infer(list(active), facts)
    by_id = {r.id: r for r in active}
    available = TEMPLATES if templates is None else templates
    matched = [t for t in available if t.rule_id in inferred.fired_rule_ids]
    evidence: dict[int, dict[str, float | None]] = {}
    if matrix_principles:
        evidence = {n: {"matrix": float(n in matrix_principles)} for n in range(1, 41)}
    for template in matched:
        evidence.setdefault(template.principle, {})["rules"] = 1.0
    assessments = assess_principles(evidence)
    result: list[Recommendation] = []
    exclusions: dict[str, str] = {}
    rejected: dict[int, list[str]] = {}
    labels = fact_labels or {}
    for template in available:
        rule = by_id.get(template.rule_id)
        if not rule or not rule.enabled:
            rejected.setdefault(template.principle, []).append(f"{template.rule_id}: правило отключено или отсутствует")
            continue
        if rule.id not in inferred.fired_rule_ids:
            state = evaluate(rule.conditions, inferred.facts)
            why = "недостаточно фактов" if state is Truth.UNKNOWN else "условия не выполнены"
            if "all" in rule.conditions:
                unmet = [labels.get(c["fact"], c["fact"]) for c in rule.conditions["all"]
                         if "fact" in c and evaluate(c, inferred.facts) is not Truth.TRUE]
                if unmet:
                    why += " — " + ", ".join(unmet)
            rejected.setdefault(template.principle, []).append(f"{template.title} ({rule.id}): {why}")
            for key in template.flow.get("checks", []):
                if facts.get("xlsx_" + key) is False:
                    exclusions[template.id] = template.flow["prompts"][key] + " — ответ «Нет»"
            continue
        assessment = assessments[template.principle - 1]
        local = (solution_facts or {}).get(template.id, {})
        checks = verified_checks(requirements, local, template.flow, facts)
        violations = [c.requirement.description for c in checks
                      if c.requirement.mandatory and c.status is ConstraintStatus.VIOLATED]
        if violations:
            exclusions[template.id] = "Нарушено обязательное условие: " + ", ".join(violations)
            rejected.setdefault(template.principle, []).append(f"{rule.id}: {exclusions[template.id]}")
            continue
        raw, sources = scores_for(rule, inferred.facts, assessment.score, checks, template.expert,
                                  (answers or {}).get(template.id, {}), template.flow,
                                  (effects or {}).get(template.id))
        rating = rank(raw, weights)
        conditional = (mandatory_constraints_present or bool(assessment.missing)
                       or any(not facts.get(key) for key in ("domain", "object", "goal"))
                       or any(c.status is ConstraintStatus.UNKNOWN for c in checks))
        context = []
        for key, label in (("domain", "область"), ("object", "объект"), ("goal", "цель"),
                           ("resources", "указанные ресурсы")):
            value = facts.get(key)
            if isinstance(value, str) and value.strip():
                context.append(f"{label}: {value.strip()}")
        context_text = "; ".join(context) if context else "контекст не уточнён"
        if matrix_principles is None:
            matrix_text = "Матрица не использована."
        elif not matrix_principles:
            matrix_text = "Выбранная ячейка матрицы пуста."
        else:
            verb = "содержит" if template.principle in matrix_principles else "не содержит"
            matrix_text = f"Матрица {verb} этот приём. Рекомендованы № " + ", ".join(map(str, matrix_principles))
        trace = []
        for step in inferred.fired_rule_ids:
            if step not in inferred.dependencies[rule.id] and step != rule.id:
                continue
            used = []
            for key, value in inferred.inputs[step].items():
                label = labels.get(key, key)
                display = ("да" if value else "нет") if isinstance(value, bool) else str(value)
                if isinstance(value, list):
                    display = ", ".join(map(str, value))
                used.append(f"{label} = {display}")
            trace.append(f"{step} ({'; '.join(used) or 'проверка отсутствия факта'})")
        explanation = (f"Сработало авторское правило {template.rule_id}; "
                       f"приём № {template.principle}. {context_text}. {matrix_text} "
                       "Вывод: " + " → ".join(trace))
        result.append(Recommendation(template, rating, conditional, explanation, checks, sources))
    result.sort(key=lambda item: (item.rating.score is None, -(item.rating.score or 0), item.template.id))
    unique: list[Recommendation] = []
    for item in result:
        def normalized(value: str) -> str:
            return " ".join(value.casefold().split())

        duplicate = next((index for index, previous in enumerate(unique)
                          if previous.template.principle == item.template.principle
                          and normalized(previous.template.title) == normalized(item.template.title)
                          and normalized(previous.template.recommendation) == normalized(item.template.recommendation)
                          and normalized(previous.template.risks) == normalized(item.template.risks)
                          and previous.template.details == item.template.details
                          and previous.sources == item.sources
                          and previous.rating == item.rating and previous.conditional == item.conditional
                          and previous.constraint_checks == item.constraint_checks), None)
        if duplicate is None:
            unique.append(item)
        elif item.template.rule_id != unique[duplicate].template.rule_id:
            previous = unique[duplicate]
            unique[duplicate] = replace(
                previous, explanation=previous.explanation
                + " " + item.explanation,
            )
    return WorkflowResult(tuple(unique), tuple(assessments), inferred.fired_rule_ids,
                          matrix_principles is not None, exclusions, rejected)


def reweight(result: WorkflowResult, weights: dict[str, float]) -> WorkflowResult:
    """Пересчитать имеющиеся оценки без повторного анализа задачи и вывода правил."""
    if set(weights) != set(DEFAULT_WEIGHTS):
        raise ValueError("Укажите веса всех критериев.")
    # Проверяем даже тогда, когда список рекомендаций пуст.
    rank({}, weights)
    recommendations = []
    for item in result.recommendations:
        raw = {name: (1 - value if value is not None and name in MINIMIZED else value)
               for name, value in item.rating.normalized.items()}
        recommendations.append(replace(item, rating=rank(raw, weights)))
    recommendations.sort(key=lambda item: (item.rating.score is None,
                                             -(item.rating.score or 0), item.template.id))
    return replace(result, recommendations=tuple(recommendations))

"""Ограниченный сквозной сценарий с явно обозначенными экспертными гипотезами."""

from dataclasses import dataclass, replace
from typing import Any

from triz_dss.domain.models import ConstraintStatus, Rule
from triz_dss.engine.constraints import ConstraintCheck, Requirement, check_constraints
from triz_dss.engine.ranking import DEFAULT_WEIGHTS, MINIMIZED, Rating, rank
from triz_dss.engine.rules import infer
from triz_dss.engine.selection import PrincipleAssessment, assess_principles


@dataclass(frozen=True)
class Template:
    id: str
    title: str
    principle: int
    rule_id: str
    recommendation: str
    risks: str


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


@dataclass(frozen=True)
class WorkflowResult:
    recommendations: tuple[Recommendation, ...]
    assessments: tuple[PrincipleAssessment, ...]
    fired_rules: tuple[str, ...]
    matrix_available: bool


def solve(
    facts: dict[str, Any],
    matrix_principles: tuple[int, ...] | None = None,
    *,
    mandatory_constraints_present: bool = True,
    weights: dict[str, float] | None = None,
    requirements: tuple[Requirement, ...] = (),
    solution_facts: dict[str, dict[str, Any]] | None = None,
    rules: tuple[Rule, ...] | None = None,
    templates: tuple[Template, ...] | None = None,
) -> WorkflowResult:
    """Срабатывание правил требует подтверждённых фактов; ограничения неизвестны.

    Матрица участвует в оценке всех приёмов лишь при явном выборе проверенной
    ячейки. Она не доказывает осуществимость конкретного решения.
    """
    if matrix_principles is not None and any(not 1 <= p <= 40 for p in matrix_principles):
        raise ValueError("Неверный номер приёма в матрице")
    inferred = infer(list(RULES if rules is None else rules), facts)
    available = TEMPLATES if templates is None else templates
    matched = [template for template in available if template.rule_id in inferred.fired_rule_ids]
    evidence: dict[int, dict[str, float | None]] = {}
    if matrix_principles:
        evidence = {number: {"matrix": float(number in matrix_principles)} for number in range(1, 41)}
    for template in matched:
        evidence.setdefault(template.principle, {})["rules"] = 1.0
    assessments = assess_principles(evidence)
    result = []
    for template in matched:
        assessment = assessments[template.principle - 1]
        checks = check_constraints(requirements, (solution_facts or {}).get(template.id, {}))
        if any(check.requirement.mandatory and check.status is ConstraintStatus.VIOLATED
               for check in checks):
            continue
        optional = [check for check in checks if not check.requirement.mandatory]
        known_optional = [check for check in optional if check.status is not ConstraintStatus.UNKNOWN]
        optional_score = (sum(check.status is ConstraintStatus.SATISFIED for check in known_optional)
                          / len(known_optional) if known_optional and len(known_optional) == len(optional) else None)
        rating = rank({"principle": assessment.score, "constraints": optional_score},
                      DEFAULT_WEIGHTS if weights is None else weights)
        conditional = (mandatory_constraints_present or bool(assessment.missing)
                       or any(check.requirement.mandatory and check.status is ConstraintStatus.UNKNOWN
                              for check in checks))
        context = []
        for key, label in (("domain", "область"), ("object", "объект"), ("goal", "цель")):
            value = facts.get(key)
            if isinstance(value, str) and value.strip():
                context.append(f"{label}: {value.strip()}")
        context_text = "; ".join(context) if context else "контекст не уточнён"
        if matrix_principles is None:
            matrix_text = "Матрица не использована."
        elif not matrix_principles:
            matrix_text = "Выбранная ячейка матрицы пуста."
        elif template.principle in matrix_principles:
            matrix_text = "Выбранная ячейка матрицы содержит этот приём."
        else:
            matrix_text = "Выбранная ячейка матрицы не содержит этот приём."
        explanation = (f"Сработало авторское правило {template.rule_id}; "
                       f"приём № {template.principle}. {context_text}. {matrix_text} "
                       "Оценка основана только на известных данных. "
                       "Ограничения и последствия требуют отдельной проверки.")
        result.append(Recommendation(template, rating, conditional, explanation, checks))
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
                          and previous.rating == item.rating and previous.conditional == item.conditional
                          and previous.constraint_checks == item.constraint_checks), None)
        if duplicate is None:
            unique.append(item)
        elif item.template.rule_id != unique[duplicate].template.rule_id:
            previous = unique[duplicate]
            unique[duplicate] = replace(
                previous, explanation=previous.explanation
                + f" Также сработало правило {item.template.rule_id}.",
            )
    return WorkflowResult(tuple(unique), tuple(assessments), inferred.fired_rule_ids,
                          matrix_principles is not None)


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

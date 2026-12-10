"""Ограниченный сквозной сценарий с явно обозначенными экспертными гипотезами."""

from dataclasses import dataclass
from typing import Any

from triz_dss.domain.models import Rule
from triz_dss.engine.ranking import DEFAULT_WEIGHTS, Rating, rank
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
)


def _rule(rule_id: str, fact: str) -> Rule:
    return Rule(rule_id, {"all": [
        {"fact": "domain", "operator": "equals", "value": "информационные технологии"},
        {"fact": "object", "operator": "equals", "value": "сервер"},
        {"fact": fact, "operator": "equals", "value": True},
    ]}, {f"matched_{rule_id}": True})


RULES = (_rule("IT_REPEAT", "repeated_operations"), _rule("IT_VARIABLE", "variable_load"),
         _rule("IT_INDEPENDENT", "independent_operations"))


@dataclass(frozen=True)
class Recommendation:
    template: Template
    rating: Rating
    conditional: bool
    explanation: str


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
) -> WorkflowResult:
    """Срабатывание правил требует подтверждённых фактов; ограничения неизвестны.

    Матрица участвует в оценке всех приёмов лишь при явном выборе проверенной
    ячейки. Она не доказывает осуществимость конкретного решения.
    """
    if matrix_principles is not None and any(not 1 <= p <= 40 for p in matrix_principles):
        raise ValueError("Неверный номер приёма в матрице")
    inferred = infer(list(RULES), facts)
    matched = [template for template in TEMPLATES if template.rule_id in inferred.fired_rule_ids]
    evidence: dict[int, dict[str, float | None]] = {}
    if matrix_principles is not None:
        evidence = {number: {"matrix": float(number in matrix_principles)} for number in range(1, 41)}
    for template in matched:
        evidence.setdefault(template.principle, {})["rules"] = 1.0
    assessments = assess_principles(evidence)
    result = []
    for template in matched:
        assessment = assessments[template.principle - 1]
        rating = rank({"principle": assessment.score}, DEFAULT_WEIGHTS if weights is None else weights)
        conditional = mandatory_constraints_present or bool(assessment.missing)
        explanation = (f"Сработало авторское правило {template.rule_id}; "
                       f"приём № {template.principle}. Оценка основана только на известных данных. "
                       "Ограничения и последствия требуют отдельной проверки.")
        result.append(Recommendation(template, rating, conditional, explanation))
    result.sort(key=lambda item: (-(item.rating.score or 0), item.template.id))
    return WorkflowResult(tuple(result), tuple(assessments), inferred.fired_rule_ids,
                          matrix_principles is not None)

"""Ограниченный сквозной сценарий с явно обозначенными экспертными гипотезами."""

from collections import defaultdict
from collections.abc import Mapping
from dataclasses import dataclass, field, replace
from typing import Any

from triz_dss.domain.models import ConstraintStatus, Rule, Truth
from triz_dss.engine.assessment import scores_for, verified_checks
from triz_dss.engine.constraints import ConstraintCheck, Requirement, risk_conflicts
from triz_dss.engine.normalization import normalized_fact
from triz_dss.engine.ranking import DEFAULT_WEIGHTS, MINIMIZED, Rating, rank
from triz_dss.engine.rules import evaluate, infer, leaves
from triz_dss.engine.selection import DEFAULT_THRESHOLD, PrincipleAssessment, assess_principles
from triz_dss.engine.synthesis import Template, identity, normalized, render
from triz_dss.engine.synthesis import context as build_context

# Авторские гипотезы, не классические данные ТРИЗ. Не являются готовыми
# решениями без подтверждения конкретных условий задачи.
TEMPLATES = (
    Template("cache", "Кеширование повторных вычислений", 10, "IT_REPEAT",
             "Исследовать кеширование повторных вычислений на сервере и измерить эффект.",
             "Расход памяти и устаревание кешированных данных.", partners=("distribute",)),
    Template("distribute", "Динамическое распределение ресурсов", 15, "IT_VARIABLE",
             "Исследовать перераспределение ресурсов сервера по изменению нагрузки.",
             "Накладные расходы управления и задержки переключения.", partners=("cache",)),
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
    evidence_text: str = ""

    @property
    def conflicts(self) -> tuple[Requirement, ...]:
        return risk_conflicts(self.constraint_checks, self.template.risks)

    @property
    def pending_mandatory(self) -> bool:
        return any(check.requirement.mandatory and check.status is ConstraintStatus.UNKNOWN
                   for check in self.constraint_checks)


def _solution_order(item: Recommendation) -> tuple[bool, bool, float, bool, bool, str]:
    conflicts = item.conflicts
    return (item.pending_mandatory, item.rating.score is None, -(item.rating.score or 0),
            any(req.mandatory for req in conflicts), bool(conflicts), item.template.id)


@dataclass(frozen=True)
class WorkflowResult:
    recommendations: tuple[Recommendation, ...]
    assessments: tuple[PrincipleAssessment, ...]
    fired_rules: tuple[str, ...]
    matrix_available: bool
    exclusions: dict[str, str] = field(default_factory=dict)
    rejected: dict[int, list[str]] = field(default_factory=dict)
    combinations: tuple[tuple[str, str], ...] = ()
    context: dict[str, str] = field(default_factory=dict)
    titles: dict[str, str] = field(default_factory=dict)


def _domain_values(template: Template, rule: Rule | None) -> set[str]:
    values: set[str] = set()
    if template.domain:
        normalized = normalized_fact(template.domain)
        if normalized:
            values.add(normalized)
    for domain in (template.flow or {}).get("domains", ()):
        normalized = normalized_fact(domain)
        if normalized:
            values.add(normalized)
    if rule is not None:
        for leaf in leaves(rule.conditions):
            if leaf.get("fact") != "domain" or leaf.get("operator") not in {"equals", "in"}:
                continue
            raw = leaf.get("value")
            candidates = raw if isinstance(raw, (list, tuple, set, frozenset)) else [raw]
            for candidate in candidates:
                normalized = normalized_fact(candidate)
                if normalized:
                    values.add(normalized)
    return values


def _fact_keys(template: Template, rule: Rule | None) -> set[str]:
    keys = {key for key in template.required if isinstance(key, str)}
    if rule is not None:
        keys.update(
            leaf["fact"] for leaf in leaves(rule.conditions)
            if isinstance(leaf.get("fact"), str)
        )
    return keys - {"domain", "object", "goal"}


def _collect_evidence(
    available: tuple[Template, ...],
    by_id: dict[str, Rule],
    inferred_facts: dict[str, Any],
    task_facts: dict[str, Any],
    matrix_principles: tuple[int, ...] | None,
) -> dict[int, dict[str, float | None]]:
    evidence: dict[int, dict[str, float | None]] = {}
    if matrix_principles:
        evidence = {n: {"matrix": float(n in matrix_principles)} for n in range(1, 41)}
    by_principle: dict[int, list[Template]] = defaultdict(list)
    for template in available:
        by_principle[template.principle].append(template)
    task_domain = normalized_fact(task_facts.get("domain"))

    for number in range(1, 41):
        values = evidence.setdefault(number, {})
        templates = by_principle.get(number, [])
        rule_states = []
        for template in templates:
            rule = by_id.get(template.rule_id)
            if rule is not None and rule.enabled:
                rule_states.append((template, rule, evaluate(rule.conditions, inferred_facts)))
        if rule_states:
            states = [state for _, _, state in rule_states]
            if any(state is Truth.TRUE for state in states):
                values["rules"] = 1.0
            elif all(state is Truth.FALSE for state in states):
                values["rules"] = 0.0
        domains: set[str] = set()
        for template in templates:
            domains.update(_domain_values(template, by_id.get(template.rule_id)))
        if task_domain and domains:
            values["domain"] = 1.0 if task_domain in domains else 0.0
        true_templates = [template for template, _, state in rule_states if state is Truth.TRUE]
        fact_templates = true_templates or templates
        keys: set[str] = set()
        for template in fact_templates:
            keys.update(_fact_keys(template, by_id.get(template.rule_id)))
        if keys:
            known = sum(1 for key in keys if inferred_facts.get(key) is not None)
            if known:
                values["facts"] = known / len(keys)
    return evidence


def reassess(result: WorkflowResult, threshold: float) -> WorkflowResult:
    """Пересчитать отбор 40 приёмов при новом пороге без повторного анализа."""
    evidence = {item.number: item.evidence for item in result.assessments}
    return replace(result, assessments=tuple(assess_principles(evidence, threshold=threshold)))


def solve(
    facts: dict[str, Any],
    matrix_principles: tuple[int, ...] | None = None,
    *,
    mandatory_constraints_present: bool = True,
    weights: dict[str, float] | None = None,
    threshold: float = DEFAULT_THRESHOLD,
    requirements: tuple[Requirement, ...] = (),
    solution_facts: dict[str, dict[str, Any]] | None = None,
    answers: Mapping[str, Mapping[str, float | str]] | None = None,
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
    evidence = _collect_evidence(available, by_id, inferred.facts, facts, matrix_principles)
    assessments = assess_principles(evidence, threshold=threshold)
    result: list[Recommendation] = []
    exclusions: dict[str, str] = {}
    rejected: dict[int, list[str]] = {}
    labels = fact_labels or {}
    values = build_context(inferred.facts, requirements)
    titles: dict[str, str] = {}
    blocked: set[str] = set()
    for template in sorted(available, key=lambda t: t.id):
        titles[template.id] = template.id if any(c in template.title for c in "{[") else template.title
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
            rejected.setdefault(template.principle, []).append(f"{titles[template.id]} ({rule.id}): {why}")
            for key in template.flow.get("checks", []):
                if facts.get("xlsx_" + key) is False:
                    exclusions[template.id] = template.flow["prompts"][key] + " — ответ «Нет»"
                    try:
                        blocked.add(identity(render(template, inferred.facts, values)))
                    except ValueError:
                        pass
            continue
        try:
            if template.domain and normalized(template.domain) != normalized(str(facts.get("domain") or "")):
                raise ValueError("Требуется область «" + template.domain + "».")
            template = render(template, inferred.facts, values)
            titles[template.id] = template.title
            if template.blocked_by:
                blocker = by_id.get(template.blocked_by)
                if not blocker or not blocker.enabled:
                    blocked.add(identity(template))
                    raise ValueError("Не удалось проверить запрет " + template.blocked_by)
                state = evaluate(blocker.conditions, inferred.facts)
                if state is not Truth.FALSE:
                    blocked.add(identity(template))
                    raise ValueError(("Действует запрет " if state is Truth.TRUE else "Не проверен запрет ")
                                     + template.blocked_by)
        except ValueError as exc:
            exclusions[template.id] = str(exc)
            rejected.setdefault(template.principle, []).append(f"{template.id}: {exc}")
            continue
        assessment = assessments[template.principle - 1]
        local = (solution_facts or {}).get(template.id, {})
        checks = verified_checks(requirements, local, template.flow, facts)
        violations = [c.requirement.description for c in checks
                      if c.requirement.mandatory and c.status is ConstraintStatus.VIOLATED]
        if violations:
            blocked.add(identity(template))
            exclusions[template.id] = "Нарушено обязательное условие: " + ", ".join(violations)
            rejected.setdefault(template.principle, []).append(f"{rule.id}: {exclusions[template.id]}")
            continue
        parent_scenario_confirmed = any(
            key.startswith("workbook_") and value is True
            for parent in inferred.dependencies[rule.id]
            for key, value in inferred.inputs[parent].items()
        )
        raw, sources = scores_for(rule, inferred.facts, assessment.score, checks, template.expert,
                                  (answers or {}).get(template.id, {}), template.flow,
                                  (effects or {}).get(template.id), template.draft,
                                  parent_scenario_confirmed=parent_scenario_confirmed)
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
        evidence_lines = []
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
                if key in labels and key not in ("domain", "object", "goal") and not key.startswith(
                    ("xlsx_scenario_", "workbook_", "xlsx_constraint_")
                ):
                    evidence_lines.append(f"{label} — {display}")
            trace.append(f"{step} ({'; '.join(used) or 'проверка отсутствия факта'})")
        explanation = (f"Сработало авторское правило {template.rule_id}; "
                       f"приём № {template.principle}. {context_text}. {matrix_text} "
                       "Вывод: " + " → ".join(trace))
        result.append(Recommendation(template, rating, conditional, explanation, checks, sources,
                                     "\n".join(dict.fromkeys(evidence_lines))))
    # Stable representative across reweighting and manual measurements.
    grouped: dict[str, Recommendation] = {}
    for item in sorted(result, key=lambda x: (
        not bool(x.template.flow), not bool(x.template.details.get("steps")), x.template.id
    )):
        signature = identity(item.template)
        if signature in blocked:
            exclusions[item.template.id] = "То же действие исключено проверкой условий."
            continue
        previous = grouped.get(signature)
        if previous is None:
            grouped[signature] = item
            continue
        details = dict(previous.template.details)
        for key, text in item.template.details.items():
            details[key] = merge_text(details.get(key, ""), text)
        merged = replace(previous.template, details=details,
                         risks=merge_text(previous.template.risks, item.template.risks))
        grouped[signature] = replace(
            previous, template=merged, conditional=previous.conditional or item.conditional,
            constraint_checks=(*previous.constraint_checks,
                               *(c for c in item.constraint_checks if c not in previous.constraint_checks)),
            evidence_text=merge_text(previous.evidence_text, item.evidence_text),
            explanation=merge_text(previous.explanation, item.explanation))
    unique = sorted(grouped.values(), key=_solution_order)
    can_combine = all(facts.get(k) for k in ("domain", "object", "goal")) and not (
        mandatory_constraints_present and not requirements
    )
    combinations = compatible_pairs(unique) if can_combine else ()
    return WorkflowResult(tuple(unique), tuple(assessments), inferred.fired_rule_ids,
                          matrix_principles is not None, exclusions, rejected, combinations, values, titles)


def merge_text(first: str, second: str) -> str:
    if not second or normalized(second) in {normalized(line) for line in first.splitlines()}:
        return first
    return (first + "\n" + second).strip()


def compatible_pairs(items: list[Recommendation]) -> tuple[tuple[str, str], ...]:
    # Only a mutual, explicit expert link allows a combined trial.
    candidates = {i.template.id: i.template for i in items
                  if all(c.status is ConstraintStatus.SATISFIED for c in i.constraint_checks)}
    return tuple(sorted({(key, other) for key, t in candidates.items() for other in t.partners
                         if key < other and other in candidates and key in candidates[other].partners}))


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
    recommendations.sort(key=_solution_order)
    return replace(result, recommendations=tuple(recommendations))

"""Детерминированное ядро: модель задачи, стандарты и банк кандидатов.

Использует существующие анализ текста, матрицу/шаблоны (engine.workflow),
единый каталог знаний и алгоритмический выбор стандартов WUMM. Не запускает
LLM, не ходит в сеть и не приписывает справочным записям статус проверенных
инженерных методов.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Any

from triz_dss.application.knowledge_search import search_knowledge
from triz_dss.engine import standards
from triz_dss.engine.task_model import (
    TaskModel,
    build_task_model,
    classification_labels,
)
from triz_dss.engine.workflow import WorkflowResult
from triz_dss.infrastructure import knowledge_dedup, knowledge_quality


@dataclass(frozen=True)
class CandidateSolution:
    id: str
    name: str
    kind: str
    source_kind: str  # workflow_template | catalog | standard
    status: str  # applicable | conditional | hypothesis | reference_only
    status_label: str
    summary: str = ""
    conditions: tuple[str, ...] = ()
    limitations: tuple[str, ...] = ()
    verification: tuple[str, ...] = ()
    source: str = ""
    maturity: str = ""
    search_score: float | None = None
    standard_id: str = ""
    matched_functions: tuple[str, ...] = ()
    origin_id: str = ""

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "name": self.name,
            "kind": self.kind,
            "source_kind": self.source_kind,
            "status": self.status,
            "status_label": self.status_label,
            "summary": self.summary,
            "conditions": list(self.conditions),
            "limitations": list(self.limitations),
            "verification": list(self.verification),
            "source": self.source,
            "maturity": self.maturity,
            "search_score": self.search_score,
            "standard_id": self.standard_id,
            "matched_functions": list(self.matched_functions),
            "origin_id": self.origin_id,
        }


@dataclass(frozen=True)
class DeterministicAnalysis:
    task_model: TaskModel
    candidates: tuple[CandidateSolution, ...]
    standard_choices: tuple[standards.StandardChoice, ...]
    search_query: str = ""

    def to_dict(self) -> dict[str, Any]:
        return {
            "task_model": self.task_model.to_dict(),
            "candidates": [item.to_dict() for item in self.candidates],
            "standard_choices": [item.to_dict() for item in self.standard_choices],
            "search_query": self.search_query,
        }


def _clean_list(value: Any) -> list[str]:
    if value is None:
        return []
    if isinstance(value, (list, tuple, set)):
        return [" ".join(str(item).split()) for item in value if str(item or "").strip()]
    text = " ".join(str(value).split())
    return [text] if text else []


def _record(card: Mapping[str, Any]) -> Mapping[str, Any]:
    raw = card.get("record")
    return raw if isinstance(raw, Mapping) else {}


def _catalog_card_candidate(
    card: Mapping[str, Any], *, search_score: float | None, matched_functions: Sequence[str]
) -> CandidateSolution:
    record = _record(card)
    raw_original = record.get("original")
    original: Mapping[str, Any] = raw_original if isinstance(raw_original, Mapping) else {}
    kind = str(card.get("kind") or "")
    maturity = knowledge_quality.card_maturity(card)
    reference_only = bool(card.get("reference_only"))
    summary = str(
        card.get("summary")
        or record.get("summary")
        or record.get("purpose")
        or record.get("goal")
        or original.get("description")
        or ""
    ).strip()
    conditions: list[str] = _clean_list(record.get("conditions"))
    if not conditions:
        conditions = _clean_list(original.get("conditions"))
    limitations = _clean_list(record.get("contraindications"))
    if not limitations:
        limitations = _clean_list(original.get("limits")) + _clean_list(original.get("sideEffects"))
    if record.get("risks"):
        limitations.extend(_clean_list(record.get("risks")))
    verification = _clean_list(record.get("check") or record.get("check_questions"))
    if not verification:
        verification = _clean_list(record.get("steps"))[:2]
    if reference_only:
        status = "reference_only"
        status_label = "Справочный кандидат (reference_only) — требуется синтез и проверка"
        if not conditions:
            conditions = []
        limitations = list(dict.fromkeys([
            *limitations,
            "Источник не задаёт полных условий/проверки: это не готовый инженерный метод.",
        ]))
    elif kind in {"method", "mechanism"} and maturity == "structured":
        status = "conditional"
        status_label = "Условно применимо — проверить условия и ограничения"
    elif kind == "effect":
        status = "hypothesis"
        status_label = "Физический принцип — требуется синтез метода и проверка"
    else:
        status = "conditional"
        status_label = "Условно применимо — проверить применимость"
    return CandidateSolution(
        id=str(card.get("id") or ""),
        name=str(card.get("name") or ""),
        kind=kind,
        source_kind="catalog",
        status=status,
        status_label=status_label,
        summary=summary,
        conditions=tuple(dict.fromkeys(conditions)),
        limitations=tuple(dict.fromkeys(limitations)),
        verification=tuple(dict.fromkeys(verification)),
        source=str(card.get("source") or ""),
        maturity=maturity,
        search_score=search_score,
        matched_functions=tuple(str(x) for x in matched_functions),
        origin_id=str(card.get("id") or ""),
    )


def _workflow_candidate(item: Any) -> CandidateSolution:
    template = item.template
    details = template.details if isinstance(template.details, dict) else {}
    steps = _clean_list(details.get("steps"))
    conditions: list[str] = []
    limitations: list[str] = [str(template.risks)] if template.risks else []
    for check in getattr(item, "constraint_checks", ()) or ():
        requirement = getattr(check, "requirement", None)
        if requirement is not None and getattr(requirement, "mandatory", False):
            conditions.append(str(requirement.description))
    verification = steps[-2:] if steps else []
    score = item.rating.score if getattr(item, "rating", None) is not None else None
    status = "conditional" if getattr(item, "conditional", False) else "applicable"
    status_label = (
        "Условно применимо — проверить ограничения"
        if status == "conditional"
        else "Применимо по подтверждённым правилам (требуется проверка специалистом)"
    )
    return CandidateSolution(
        id=f"WF:{template.id}",
        name=str(template.title),
        kind="template",
        source_kind="workflow_template",
        status=status,
        status_label=status_label,
        summary=str(item.explanation or template.recommendation),
        conditions=tuple(dict.fromkeys(conditions)),
        limitations=tuple(dict.fromkeys(limitations)),
        verification=tuple(dict.fromkeys(verification)),
        source=f"engine.workflow#{template.rule_id}",
        maturity="rule_ready",
        search_score=score,
        origin_id=str(template.id),
    )


def _standard_candidate(choice: standards.StandardChoice) -> CandidateSolution:
    limitations = [
        "Стандарт задаёт направление синтеза; конкретная реализация требует проверки.",
    ]
    if not choice.examples:
        limitations.append("Пример применения в источнике не приведён.")
    return CandidateSolution(
        id=f"STD:{choice.standard_id}",
        name=f"{choice.standard_id} — {choice.name}",
        kind="standard",
        source_kind="standard",
        status="hypothesis",
        status_label="Направление по изобретательскому стандарту (гипотеза)",
        summary=choice.reason,
        conditions=(),
        limitations=tuple(limitations),
        verification=(
            "Сопоставить ситуацию с классическим набором 76 стандартов и проверить пример.",
        ),
        source=f"wumm-standard-solutions#{choice.standard_id}",
        maturity="reference_only",
        standard_id=choice.standard_id,
    )


def _query_for_model(model: TaskModel) -> str:
    """Поисковый запрос по актуальной постановке, без отрицающих ограничений.

    Запреты («не вскрывать», «без контакта») не должны притягивать методы,
    которые как раз требуют запрещённого действия; они проверяются отдельно
    в фильтре конфликтов. В запрос входят описание без запретов, цель,
    объект, среда, положительные требования и доступные ресурсы.
    """
    def _norm(text: str) -> str:
        return " ".join(str(text or "").casefold().replace("ё", "е").split())

    source = _norm(model.source_text)
    for constraint in model.constraints:
        phrase = _norm(constraint)
        if phrase and phrase in source:
            source = source.replace(phrase, " ")
    parts = [
        source,
        model.goal,
        model.main_function,
        model.object,
        model.medium,
        " ".join(model.requirements),
        " ".join(model.resources),
    ]
    return " ".join(dict.fromkeys(part for part in parts if str(part or "").strip()))


_FAMILY_MARKERS: tuple[tuple[str, tuple[str, ...]], ...] = (
    ("ultrasonic", ("ультразвук", "акустическ", "звук", "эмисси", "узк")),
    ("thermal_imaging", ("термограф", "инфракрасн", "тепловизор")),
    ("thermal_label", ("тепловая метка", "тепловой трассер", "тепловая метка (импульсн")),
    ("thermoelectric", ("зеебек", "термоэлектр", "термопар", "пельтье")),
    ("thermoresistive", ("терморезист", "термистор", "термосопротив")),
    ("thermal_expansion", ("тепловое расшир",)),
    ("eddy_current", ("вихреток", "токовихрев")),
    ("electromagnetic_induction", ("индукц", "фараде", "электромагнит")),
    ("hall", ("холл",)),
    ("magnetic_resonance", ("ядерн", "магнитн", "мрт", "томограф", "резонанс")),
    ("laser_doppler", ("доплер",)),
    ("laser_triangulation", ("триангуляц", "структурированн")),
    ("laser_interferometry", ("интерфер", "спекл")),
    ("photoelastic", ("фотоупруг", "поляризац", "полярископ")),
    ("optical_laser", ("лазер", "оптик")),
    ("photoelectric", ("фотоэффект", "фотоэлектр", "фотон")),
    ("pressure_flow", ("пито", "расходомер", "корреляц", "давлен", "пьезо")),
    ("tracer", ("трассер", "красител", "радиоиндикатор")),
    ("vibration", ("вибрац", "колебан", "спектр")),
    ("thermal", ("тепл", "термо", "температур", "нагрев", "калориметр")),
    ("electromagnetic", ("электро",)),
)


def _principle_family(candidate: CandidateSolution) -> str:
    text = " ".join(
        [candidate.name, candidate.summary, " ".join(candidate.conditions)]
    ).casefold().replace("ё", "е")
    for family, markers in _FAMILY_MARKERS:
        if any(marker in text for marker in markers):
            return family
    return "other:" + knowledge_dedup.normalize_text(candidate.name)[:48]


def _confirmed_fact_values(model: TaskModel) -> dict[str, Any]:
    values: dict[str, Any] = {}
    for fact in model.facts:
        if fact.status.value == "confirmed" and fact.key not in values:
            values[fact.key] = fact.value
    return values


def _conflicts_with_model(candidate: CandidateSolution, model: TaskModel) -> bool:
    """Отсечь кандидата, если его обязательные условия противоречат запрету.

    Проверяются в первую очередь положительные условия применимости, а не
    упоминания запрещённых действий в противопоказаниях: иначе карточка,
    которая лишь перечисляет неприменимый вариант («врезные электроды не
    нужны»), ошибочно отбрасывается.
    """
    conditions = " ".join(candidate.conditions).casefold().replace("ё", "е")
    identity = f"{candidate.name} {candidate.summary}".casefold().replace("ё", "е")
    prohibitions = " ".join(model.prohibitions).casefold().replace("ё", "е")
    facts = _confirmed_fact_values(model)
    if prohibitions:
        if any(marker in prohibitions for marker in ("вскры", "откры", "герметич")):
            requires_access = any(
                marker in conditions
                for marker in (
                    "через порт", "отверсти", "врезк", "байпас", "внутрь",
                    "измерительную трубку прибора", "ввод зонда", "вставк", "ввод трассера",
                    "ввод ","ввода ","ввести ", "внесени",
                )
            )
            alternative = any(
                marker in conditions
                for marker in ("бесконтакт", "без врезк", "без вскрыт", "накладн")
            )
            if requires_access and not alternative:
                return True
        if (
            any(marker in prohibitions for marker in ("трассер", "красител", "радиоиндикатор"))
            and ("трассер" in conditions or "трассер" in identity)
        ):
            return True
        if (
            any(marker in prohibitions for marker in ("касат", "контакт"))
            and any(
                marker in conditions
                for marker in (
                    "контакт с поверхностью",
                    "акустический контакт с",
                    "касаться поверхности",
                )
            )
            and not any(
                marker in conditions
                for marker in ("бесконтакт", "без контакта", "накладн")
            )
        ):
            return True
        if (
            any(marker in prohibitions for marker in ("нагрев", "нагревать"))
            and any(
                marker in conditions
                for marker in (
                    "локальный нагрев",
                    "допустим нагрев",
                    "тепловой импульс",
                    "нагрев среды",
                )
            )
        ):
            return True
        if (
            any(marker in prohibitions for marker in ("разруш", "повреждать"))
            and "разрушающий" in conditions
            and "неразрушающ" not in conditions
        ):
            return True
    if facts.get("heat_allowed") is False and any(
        marker in conditions
        for marker in ("локальный нагрев", "допустим нагрев", "тепловой импульс", "нагрев среды")
    ):
        return True
    return bool(
        facts.get("external_access") is False
        and any(
            marker in conditions
            for marker in (
                "доступ к наружной поверхности",
                "доступ к поверхности трубы",
            )
        )
    )


def _fact_alignment(candidate: CandidateSolution, model: TaskModel) -> int:
    facts = _confirmed_fact_values(model)
    text = " ".join([candidate.name, candidate.summary, *candidate.conditions]).casefold()
    score = 0
    if facts.get("heat_allowed") is True and any(
        marker in text for marker in ("тепл", "нагрев", "термо", "температур")
    ):
        score += 2
    if facts.get("external_access") is True and any(
        marker in text for marker in ("наружн", "поверхност", "доступ")
    ):
        score += 1
    if facts.get("external_access") is False and any(
        marker in text for marker in ("наружн", "поверхност", "доступ")
    ):
        score -= 1
    return score


def generate_candidates(
    model: TaskModel,
    cards: Sequence[Mapping[str, Any]],
    *,
    workflow_result: WorkflowResult | None = None,
    limit: int = 5,
    standard_choices: Sequence[standards.StandardChoice] | None = None,
) -> tuple[CandidateSolution, ...]:
    """Сформировать компактный банк различающихся кандидатов (до limit)."""
    if limit < 1:
        return ()
    chosen: list[CandidateSolution] = []
    seen_names: set[str] = set()
    seen_ids: set[str] = set()

    def add(candidate: CandidateSolution) -> bool:
        if not candidate.id or not candidate.name:
            return False
        if candidate.id in seen_ids:
            return False
        normalized = knowledge_dedup.normalize_text(candidate.name)
        if normalized and normalized in seen_names:
            return False
        seen_ids.add(candidate.id)
        if normalized:
            seen_names.add(normalized)
        chosen.append(candidate)
        return True

    if workflow_result is not None:
        for rec in workflow_result.recommendations[:2]:
            add(_workflow_candidate(rec))
            if len(chosen) >= limit:
                return tuple(chosen)

    cards_by_id = {str(card.get("id")): card for card in cards if card.get("id")}
    query = _query_for_model(model)
    # При явном противоречии сначала нужно применить матрицу/принципы
    # разрешения; подбор физического метода без этого даёт случайные карточки.
    has_contradiction = any(
        category in {"technical_contradiction", "physical_contradiction"}
        for category in model.classifications
    )
    search = (
        {"results": []}
        if has_contradiction
        else search_knowledge(
            query,
            cards,
            limit=max(12, limit * 3),
            kinds=("method", "mechanism", "effect"),
        )
    )
    results = search.get("results", [])
    structured_methods: list[CandidateSolution] = []
    structured_effects: list[CandidateSolution] = []
    reference_candidates: list[CandidateSolution] = []
    for item in results:
        card = cards_by_id.get(str(item.get("id")))
        if card is None:
            continue
        record = _record(card)
        # Общие методики ТРИЗ (M-001…M-008) уже участвуют как инструменты
        # маршрута, а не как физические решения задачи.
        if (
            str(card.get("kind") or "") in {"method", "mechanism"}
            and str(record.get("domain") or "").strip().casefold().replace("ё", "е")
            == "триз"
        ):
            continue
        # Узлы WUMM выбираются алгоритмически через engine.standards, а не
        # как обычные карточки каталога (иначе дублируют STD:S_*).
        if str(card.get("package_id") or "") == "wumm-standard-solutions":
            continue
        candidate = _catalog_card_candidate(
            card,
            search_score=float(item["score"]) if item.get("score") is not None else None,
            matched_functions=item.get("matched_functions") or [],
        )
        if _conflicts_with_model(candidate, model):
            continue
        score_value = candidate.search_score if candidate.search_score is not None else 0.0
        if score_value < 5.0:
            # Слишком слабое лексическое совпадение не превращается в кандидата.
            continue
        if candidate.kind in {"method", "mechanism"} and candidate.status == "conditional":
            structured_methods.append(candidate)
        elif candidate.kind == "effect" and candidate.status == "hypothesis":
            structured_effects.append(candidate)
        else:
            reference_candidates.append(candidate)
    # Сначала — более согласованные с подтверждёнными условиями, сохраняя
    # исходный порядок поиска при равенстве.
    structured_methods.sort(
        key=lambda item: -_fact_alignment(item, model)
    )
    if standard_choices is None:
        standard_choices = standards.select_for_problem(
            model.classifications,
            context_text=model.source_text + " " + model.goal,
            limit_per_situation=2,
            total_limit=2,
        )
    reserve_for_standard = 1 if standard_choices and limit >= 2 else 0
    # Единый ранжированный пул структурированных методов и физических
    # принципов: методы чуть выше при близкой релевантности, поскольку они
    # ближе к готовому инженерному применению; эффекты остаются гипотезами.
    ranked_structured: list[tuple[float, int, CandidateSolution]] = []
    for order_index, candidate in enumerate(structured_methods):
        score = candidate.search_score if candidate.search_score is not None else 0.0
        score += 8.0 * _fact_alignment(candidate, model)
        ranked_structured.append((score, order_index, candidate))
    for order_index, candidate in enumerate(structured_effects):
        score = candidate.search_score if candidate.search_score is not None else 0.0
        score = score * 0.9 + 8.0 * _fact_alignment(candidate, model)
        ranked_structured.append((score, len(structured_methods) + order_index, candidate))
    ranked_structured.sort(key=lambda item: (-item[0], item[1]))
    # Лучшая справочная карточка, явно соответствующая распознанной функции,
    # оставляет одну позицию как направление поиска (reference_only). Она не
    # вытесняет структурированные методы из первых трёх позиций и не выдаётся
    # за проверенный метод.
    best_reference: CandidateSolution | None = None
    top_structured_score = ranked_structured[0][0] if ranked_structured else 0.0
    query_function_count = max(1, len(model.function_keys))
    for candidate in reference_candidates:
        if not candidate.matched_functions:
            continue
        coverage = len(candidate.matched_functions) / query_function_count
        score_value = candidate.search_score if candidate.search_score is not None else 0.0
        if coverage >= 0.8 and score_value >= 0.55 * top_structured_score:
            best_reference = candidate
            break
    reserve_for_reference = (
        1 if best_reference is not None and limit >= 4 else 0
    )
    primary_limit = max(
        1, limit - reserve_for_standard - reserve_for_reference
    )
    seen_families: set[str] = set()
    deferred: list[CandidateSolution] = []
    for _score, _order, candidate in ranked_structured:
        if len(chosen) >= primary_limit:
            deferred.append(candidate)
            continue
        family = _principle_family(candidate)
        if family in seen_families:
            deferred.append(candidate)
            continue
        if add(candidate):
            seen_families.add(family)
    for choice in standard_choices[:1]:
        if len(chosen) < limit:
            add(_standard_candidate(choice))
    if reserve_for_reference and best_reference is not None and len(chosen) < limit:
        add(best_reference)
    for candidate in deferred:
        if len(chosen) >= limit:
            break
        add(candidate)
    return tuple(chosen[:limit])


def build_deterministic_analysis(
    text: str,
    *,
    session: Any | None = None,
    cards: Sequence[Mapping[str, Any]] = (),
    fact_overrides: Mapping[str, Any] | None = None,
    known_facts: Mapping[str, Any] | None = None,
    workflow_result: WorkflowResult | None = None,
    limit: int = 5,
    asked_parameters: Sequence[str] = (),
    clarification_round: int = 0,
) -> DeterministicAnalysis:
    model = build_task_model(
        text,
        session,
        fact_overrides=fact_overrides,
        known_facts=known_facts,
        asked_parameters=asked_parameters,
        clarification_round=clarification_round,
    )
    choices = standards.select_for_problem(
        model.classifications,
        context_text=text + " " + model.goal,
        limit_per_situation=2,
        total_limit=3,
    )
    candidates = generate_candidates(
        model,
        cards,
        workflow_result=workflow_result,
        limit=limit,
        standard_choices=choices,
    )
    return DeterministicAnalysis(
        task_model=model,
        candidates=candidates,
        standard_choices=choices,
        search_query=_query_for_model(model),
    )


def describe_candidate(candidate: CandidateSolution) -> str:
    """Краткое текстовое представление для CLI/аудита/тестов."""
    lines = [f"{candidate.name} [{candidate.status_label}]"]
    if candidate.summary:
        lines.append("Принцип/суть: " + candidate.summary)
    if candidate.conditions:
        lines.append("Условия: " + "; ".join(candidate.conditions))
    if candidate.limitations:
        lines.append("Ограничения: " + "; ".join(candidate.limitations))
    if candidate.verification:
        lines.append("Проверка: " + "; ".join(candidate.verification))
    if candidate.source:
        lines.append("Источник: " + candidate.source)
    return "\n".join(lines)


def summarize_analysis(analysis: DeterministicAnalysis) -> list[str]:
    lines = [
        "Классификация: " + (", ".join(classification_labels(analysis.task_model.classifications)) or "не определена"),
        "Маршрут инструментов: " + (
            "; ".join(f"{item.title} ({item.reason})" for item in analysis.task_model.tools)
            or "не выбран"
        ),
    ]
    if analysis.task_model.ideal_result:
        lines.append(analysis.task_model.ideal_result)
    if analysis.standard_choices:
        lines.append(
            "Стандарты-кандидаты: "
            + "; ".join(f"{item.standard_id} ({item.name})" for item in analysis.standard_choices)
        )
    if analysis.candidates:
        lines.append("Краткие кандидаты:")
        for candidate in analysis.candidates:
            lines.append("- " + describe_candidate(candidate).replace("\n", " | "))
    return lines

"""Формализованная модель инженерной задачи и маршрутизация инструментов ТРИЗ.

Модель строится детерминированно из текста и результатов существующего
анализатора. Она различает сведения пользователя, предположения, неизвестные
и противоречия, не заполняет пропуски догадками и не создаёт противоречия при
отсутствии оснований. Классификация и выбор инструментов — проверяемые
эвристики; они не заменяют экспертную проверку.
"""

from __future__ import annotations

import re
from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field
from enum import Enum
from typing import Any

from triz_dss.domain.models import AnalysisSession, Contradiction
from triz_dss.infrastructure import engineering_functions as functions_taxonomy


class FactStatus(str, Enum):
    CONFIRMED = "confirmed"
    REFUTED = "refuted"
    UNKNOWN = "unknown"
    USER_UNKNOWN = "user_unknown"
    SKIPPED = "skipped"
    ASSUMPTION = "assumption"
    CONFLICTING = "conflicting"


FACT_STATUS_LABELS: dict[FactStatus, str] = {
    FactStatus.CONFIRMED: "подтверждено",
    FactStatus.REFUTED: "опровергнуто",
    FactStatus.UNKNOWN: "неизвестно",
    FactStatus.USER_UNKNOWN: "пользователь не знает",
    FactStatus.SKIPPED: "пропущено",
    FactStatus.ASSUMPTION: "предположение",
    FactStatus.CONFLICTING: "противоречивые сведения",
}


PROBLEM_CATEGORY_LABELS: dict[str, str] = {
    "defect_elimination": "Устранение дефекта",
    "performance_improvement": "Повышение производительности",
    "reliability_improvement": "Повышение надёжности",
    "size_reduction": "Уменьшение габаритов",
    "material_reduction": "Снижение материалоёмкости",
    "energy_reduction": "Снижение энергопотребления",
    "cost_reduction": "Снижение стоимости",
    "detection": "Обнаружение объектов",
    "measurement": "Измерение физических параметров",
    "harmful_interaction": "Устранение вредных взаимодействий",
    "useful_interaction": "Улучшение полезных взаимодействий",
    "physical_principle_search": "Поиск физических принципов",
    "alternative_technology": "Поиск альтернативных технологий",
    "technical_contradiction": "Разрешение технического противоречия",
    "physical_contradiction": "Разрешение физического противоречия",
    "component_reduction": "Сокращение числа компонентов",
    "resource_utilization": "Использование доступных ресурсов",
}


TOOL_TITLES: dict[str, str] = {
    "functional_search": "Функционально-ориентированный поиск",
    "cause_effect_analysis": "Причинно-следственный анализ",
    "contradiction_matrix": "Матрица противоречий",
    "physical_contradiction": "Разрешение физического противоречия",
    "effects_guide": "Указатель физических эффектов",
    "su_field_analysis": "Вепольный анализ",
    "inventive_standards": "Изобретательские стандарты",
    "functional_trimming": "Функциональный анализ и свёртывание",
    "resource_ikr": "Ресурсный анализ и ИКР",
    "multi_criteria_ranking": "Многокритериальное ранжирование",
}

TOOL_ORDER: tuple[str, ...] = tuple(TOOL_TITLES)


@dataclass(frozen=True)
class TaskFact:
    key: str
    value: Any
    status: FactStatus
    source: str = ""
    method: str = ""
    question: str = ""

    def to_dict(self) -> dict[str, Any]:
        return {
            "key": self.key,
            "value": self.value,
            "status": self.status.value,
            "source": self.source,
            "method": self.method,
            "question": self.question,
        }


@dataclass(frozen=True)
class StructuredContradiction:
    kind: str  # technical | physical | general
    improving: str = ""
    worsening: str = ""
    requirement_a: str = ""
    requirement_b: str = ""
    action_a: str = ""
    action_b: str = ""
    conflicting_element: str = ""
    conflicting_property: str = ""
    physical_parameter: str = ""
    ideal_result: str = ""
    separation: tuple[str, ...] = ()
    evidence: str = ""

    def to_dict(self) -> dict[str, Any]:
        return {
            "kind": self.kind,
            "improving": self.improving,
            "worsening": self.worsening,
            "requirement_a": self.requirement_a,
            "requirement_b": self.requirement_b,
            "action_a": self.action_a,
            "action_b": self.action_b,
            "conflicting_element": self.conflicting_element,
            "conflicting_property": self.conflicting_property,
            "physical_parameter": self.physical_parameter,
            "ideal_result": self.ideal_result,
            "separation": list(self.separation),
            "evidence": self.evidence,
        }


@dataclass(frozen=True)
class ToolChoice:
    tool_id: str
    title: str
    reason: str
    priority: int = 1

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.tool_id,
            "title": self.title,
            "reason": self.reason,
            "priority": self.priority,
        }


@dataclass(frozen=True)
class TaskModel:
    source_text: str
    normalized_text: str = ""
    system: str = ""
    supersystem: str = ""
    subsystems: tuple[str, ...] = ()
    object: str = ""
    medium: str = ""
    main_function: str = ""
    function_keys: tuple[str, ...] = ()
    auxiliary_functions: tuple[str, ...] = ()
    goal: str = ""
    target_metrics: tuple[str, ...] = ()
    undesirable_effects: tuple[str, ...] = ()
    causes: tuple[str, ...] = ()
    known_solutions: tuple[str, ...] = ()
    shortcomings: tuple[str, ...] = ()
    requirements: tuple[str, ...] = ()
    constraints: tuple[str, ...] = ()
    prohibitions: tuple[str, ...] = ()
    resources: tuple[str, ...] = ()
    factual_context: tuple[str, ...] = ()
    contradictions: tuple[StructuredContradiction, ...] = ()
    unknowns: tuple[str, ...] = ()
    facts: tuple[TaskFact, ...] = ()
    classifications: tuple[str, ...] = ()
    tools: tuple[ToolChoice, ...] = ()
    ideal_result: str = ""
    clarification_round: int = 0
    asked_parameters: tuple[str, ...] = ()
    metadata: dict[str, Any] = field(default_factory=dict)

    def to_compact_dict(self) -> dict[str, Any]:
        """Компактное состояние для контекста LLM без истории диалога."""
        return {
            "goal": self.goal,
            "object": self.object,
            "medium": self.medium,
            "function": self.main_function,
            "facts": [
                {
                    "key": item.key,
                    "value": item.value,
                    "status": item.status.value,
                }
                for item in self.facts
                if item.status is not FactStatus.REFUTED
            ],
            "constraints": list(self.constraints),
            "prohibitions": list(self.prohibitions),
            "unknowns": list(self.unknowns),
            "asked_parameters": list(self.asked_parameters),
            "clarification_round": self.clarification_round,
            "classifications": list(self.classifications),
            "tools": [item.tool_id for item in self.tools],
            "ideal_result": self.ideal_result,
            "contradictions": [item.to_dict() for item in self.contradictions],
        }

    def to_dict(self) -> dict[str, Any]:
        return {
            "source_text": self.source_text,
            "normalized_text": self.normalized_text,
            "system": self.system,
            "supersystem": self.supersystem,
            "subsystems": list(self.subsystems),
            "object": self.object,
            "medium": self.medium,
            "main_function": self.main_function,
            "function_keys": list(self.function_keys),
            "auxiliary_functions": list(self.auxiliary_functions),
            "goal": self.goal,
            "target_metrics": list(self.target_metrics),
            "undesirable_effects": list(self.undesirable_effects),
            "causes": list(self.causes),
            "known_solutions": list(self.known_solutions),
            "shortcomings": list(self.shortcomings),
            "requirements": list(self.requirements),
            "constraints": list(self.constraints),
            "prohibitions": list(self.prohibitions),
            "resources": list(self.resources),
            "factual_context": list(self.factual_context),
            "contradictions": [item.to_dict() for item in self.contradictions],
            "unknowns": list(self.unknowns),
            "facts": [item.to_dict() for item in self.facts],
            "classifications": list(self.classifications),
            "tools": [item.to_dict() for item in self.tools],
            "ideal_result": self.ideal_result,
            "clarification_round": self.clarification_round,
            "asked_parameters": list(self.asked_parameters),
            "metadata": self.metadata,
        }


_OBJECT_PATTERNS: tuple[tuple[str, str], ...] = (
    ("трубопровод", r"\bтрубопровод\w*\b"),
    ("труба", r"\bтруб(?:а|ы|е|у|ой|ам|ами|ах)\b"),
    ("насос", r"\bнасос\w*\b"),
    ("клапан", r"\bклапан\w*\b"),
    ("подшипник", r"\bподшипник\w*\b"),
    ("двигатель", r"\bдвигател\w*\b"),
    ("турбина", r"\bтурбин\w*\b"),
    ("сервер", r"\bсервер\w*\b"),
    ("процессор", r"\bпроцессор\w*\b"),
    ("кабель", r"\bкабел\w*\b"),
    ("провод", r"\bпровод\w*\b"),
    ("обмотка", r"\bобмотк\w*\b"),
    ("изоляция", r"\bизоляц\w*\b"),
    ("ось", r"\bос(?:ь|и|ью|ей)\b"),
    ("деталь", r"\bдетал\w*\b"),
    ("зона", r"\bзон\w*\b"),
    ("микросхема", r"\bмикросхем\w*\b"),
    ("плата", r"\bплат\w*\b"),
    ("канал", r"\bканал\w*\b"),
    ("конвейер", r"\bконвейер\w*\b"),
    ("покрытие", r"\bпокрыт\w*\b"),
    ("резервуар", r"\bрезервуар\w*\b"),
    ("ёмкость", r"\b(?:емкост|ёмкост)\w*\b"),
    ("теплообменник", r"\bтеплообменник\w*\b"),
    ("датчик", r"\bдатчик\w*\b"),
    ("мембрана", r"\bмембран\w*\b"),
    ("пластина", r"\bпластин\w*\b"),
    ("вал", r"\bвал(?:а|у|ом|ы|ов)?\b"),
    ("шестерня", r"\bшестерн\w*\b"),
    ("контейнер", r"\bконтейнер\w*\b"),
    ("станок", r"\bстанок\w*\b"),
    ("сосуд", r"\bсосуд\w*\b"),
)
_MEDIUM_PATTERNS: tuple[tuple[str, str], ...] = (
    ("вода", r"\bвод[аыеуой]\b|\bводы\b|\bводой\b|\bводе\b|\bводой\b"),
    ("нефть", r"\bнефт\w*\b"),
    ("газ", r"\bгаз\w*\b"),
    ("воздух", r"\bвоздух\w*\b"),
    ("пар", r"\bпар(?:а|у|ом|е|ы|ов)?\b"),
    ("масло", r"\bмасл\w*\b"),
    ("жидкость", r"\bжидкост\w*\b"),
    ("сыпучий материал", r"\bсыпуч\w*\b"),
)
_PROPOSITION_PATTERNS: tuple[tuple[str, str], ...] = (
    ("pipe_material", r"(?:труба|трубопровод)\s+(?:из\s+)?(?:стальн\w*|стал\w*|металлическ\w*|пластиков\w*|полимерн\w*|медн\w*|алюминиев\w*|чугунн\w*|нержавеющ\w*)"),
    ("pipe_material", r"материал\w*\s+(?:трубы|трубопровода)\s*[—–:-]?\s*[а-яёa-z-]+"),
    ("pipe_material", r"(?:стальн\w*|пластиков\w*|медн\w*|чугунн\w*)\s+(?:труба|трубопровод)"),
)
_EXPLICIT_ACCESS_PATTERNS = (
    r"доступ\w*\s+к\s+наружн\w*\s+поверхност\w*\s+(?:есть|имеется|возможен|разрешён|разрешен)",
    r"(?:наружн\w*|внешн\w*)\s+доступ\s+(?:есть|имеется|возможен)",
    r"доступ\s+(?:к\s+поверхности\s+)?(?:есть|имеется)\b",
)
_EXPLICIT_NO_ACCESS_PATTERNS = (
    r"доступ\w*\s+к\s+(?:наружн\w*\s+)?поверхност\w*\s+(?:отсутствует|запрещён|запрещен|невозможен|нет)",
    r"нет\s+доступа\s+к\s+(?:наружн\w*\s+)?поверхност",
)
_HEAT_ALLOWED_PATTERNS = (
    r"(?:локальн\w*\s+)?(?:теплов\w*\s+воздейств\w*|нагрев\w*)\s+(?:допустим\w*|разрешён\w*|разрешен\w*|возможен\w*)",
)
_HEAT_FORBIDDEN_PATTERNS = (
    r"(?:локальн\w*\s+)?(?:теплов\w*\s+воздейств\w*|нагрев\w*)\s+(?:недопустим\w*|запрещён\w*|запрещен\w*|невозможен\w*)",
    r"(?:нельзя|запрещено|недопустимо)\s+(?:нагревать|локально нагревать|тепловое воздействие)",
)
_GOAL_PATTERNS: tuple[tuple[str, str], ...] = (
    ("определить направление потока", r"\bопредел\w*\s+направлени\w*\s+(?:потока|течения)"),
    ("определить направление потока", r"\b(?:куда|в\s+каком\s+направлении)\s+(?:движ\w*|теч\w*|поступа\w*|ид[её]т)\b"),
    ("измерить расход", r"\b(?:определ\w*|измер\w*)\s+расход\w*"),
    ("обнаружить дефект", r"\b(?:обнаруж\w*|выяв\w*|найти)\s+дефект\w*"),
    ("измерить температуру", r"\b(?:измер\w*|определ\w*)\s+температур\w*"),
    ("определить давление", r"\b(?:измер\w*|определ\w*)\s+давлени\w*"),
    ("обнаружить утечку", r"\b(?:обнаруж\w*|выяв\w*|найти)\s+утечк\w*"),
    ("устранить дефект", r"\bустран\w*\s+(?:дефект\w*|трещин\w*|неисправност\w*)"),
    ("снизить энергопотребление", r"\bсниз\w*\s+(?:энергопотреблени\w*|потреблени\w* энергии)"),
    ("снизить стоимость", r"\bсниз\w*\s+(?:стоимост\w*|затрат\w*)"),
    ("повысить надёжность", r"\bповыс\w*\s+(?:над[её]жност\w*|долговечност\w*)"),
    ("повысить производительность", r"\b(?:повыс\w*|увелич\w*)\s+(?:производительност\w*|быстродействи\w*)"),
)
# Общие формулировки цели для произвольных инженерных задач (без привязки
# к конкретным примерам). Используются только если канонический шаблон выше
# не сработал; отрицаемые действия не становятся целью.
_ACTION_VERBS = (
    r"(?:определ|измер|замер|най(?:ти|тись|дем|ден)|обнаруж|выяв|провер|оцен|"
    r"обеспеч|сниз|повыс|увелич|уменьш|устран|локализ|диагност|контролир|"
    r"зафиксир|подобрат|выбрат|рассчитат|создат|разработат|оптимизир|"
    r"испы́т|испыт|сравн|согласоват|ускор|сохран|предотврат|защит)\w*"
)
_ACTION_GOAL_RE = re.compile(
    rf"(?<![а-яa-z])({_ACTION_VERBS})\b[^.;!?\n]{{0,180}}",
    re.IGNORECASE,
)
_GOAL_CLAUSE_STOPS = re.compile(
    r"\s+(?:без|при\s+условии|не\s+нарушая|не\s+вскрывая|не\s+разрушая)\b|"
    r"\s*[,;]|\s+\.(?:\s|$)|\s+и\s+не\s+",
    re.IGNORECASE,
)


def _extract_general_action_goal(text: str) -> str:
    """Выделить цель-действие из начала формулировки задачи."""
    sentence = str(text or "").strip().splitlines()[0] if str(text or "").strip() else ""
    for part in re.split(r"(?<=[.!?])\s+", sentence):
        match = _ACTION_GOAL_RE.search(part)
        if not match:
            continue
        prefix = part[: match.start()].casefold()
        if re.search(r"(?:^|\b)(?:не|нельзя|без|запрещено)\s+[^,;]{0,20}$", prefix):
            return ""
        fragment = part[match.start():]
        cut = _GOAL_CLAUSE_STOPS.search(fragment)
        if cut:
            fragment = fragment[: cut.start()]
        goal = " ".join(fragment.strip(" .,:;—–-").split())
        if len(goal) > 180:
            goal = goal[:177].rstrip() + "…"
        return goal.casefold().replace("ё", "е")
    return ""


_VERB_CATEGORIES: tuple[tuple[str, str], ...] = (
    ("defect_elimination", r"\b(?:устран\w*|убр\w*|исключ\w*)\s+(?:дефект\w*|трещин\w*|неисправност\w*|поломк\w*)"),
    ("performance_improvement", r"\b(?:повыс\w*|увелич\w*|ускор\w*|нараст\w*)\s+(?:производительност\w*|быстродействи\w*|пропускн\w*\s+способност\w*|эффективност\w*)"),
    ("reliability_improvement", r"\b(?:повыс\w*|увелич\w*|обеспеч\w*)\s+(?:над[её]жност\w*|долговечност\w*|ресурс\w*|износостойкост\w*)"),
    ("size_reduction", r"\b(?:уменьш\w*|сниз\w*|сократ\w*)\s+(?:габарит\w*|размер\w*)|\bкомпактн\w*"),
    ("material_reduction", r"\b(?:уменьш\w*|сниз\w*|сократ\w*)\s+(?:масс\w*|вес\w*|материало[её]мкост\w*|расход\w* материала)"),
    ("energy_reduction", r"\b(?:сниз\w*|уменьш\w*|сократ\w*)\s+(?:энергопотреблени\w*|потреблени\w* энергии|потер\w* энергии|расход\w* энергии)"),
    ("cost_reduction", r"\b(?:сниз\w*|уменьш\w*|сократ\w*)\s+(?:стоимост\w*|затрат\w*|цен\w*)|\bдешевл\w*"),
    ("detection", r"\b(?:обнаруж\w*|выяв\w*|найти|наход\w*|диагност\w*|зафиксир\w*|контролир\w*|дефектоскоп\w*|локализ\w*)\b|\bопредел\w*\s+наличи\w*\b|\bнеразрушающ\w*\s+контрол\w*|\bндк\b|\bndt\b|\bутечк\w*"),
    ("measurement", r"\b(?:измер\w*|замер\w*|определ\w*\s+(?:направлени\w*|расход\w*|температур\w*|давлени\w*|уровень|скорост\w*|толщин\w*|концентрац\w*|величин\w*)|провер\w*\s+(?:геометри\w*|размер\w*|форм\w*|отклонен\w*|поверхност\w*)|оцен\w*\s+(?:распределени\w*|напряжени\w*|состояни\w*))\b"),
    ("harmful_interaction", r"\b(?:шум\w*|вибрац\w*|перегрев\w*|вредн\w*\s+(?:воздейств\w*|взаимодейств\w*)|загрязн\w*|помех\w*|износ\w*|трени\w*|утечк\w*|удар\w*|разрушен\w*)\b"),
    ("useful_interaction", r"\b(?:улучш\w*|усил\w*|повыс\w*)\s+(?:взаимодейств\w*|сцеплен\w*|контакт\w*|передач\w*|теплообмен\w*|смеш\w*)\b|\b(?:соедин\w*|склеив\w*|смаз\w*)\b"),
    ("physical_principle_search", r"\b(?:физическ\w*\s+(?:принцип\w*|эффект\w*)|найти\s+эффект\w*|подобрать\s+эффект\w*|принцип\s+действия)\b"),
    ("alternative_technology", r"\b(?:альтернативн\w*|замен\w*\s+технологи\w*|друг\w*\s+способ\w*|друг\w*\s+технологи\w*)\b"),
    ("component_reduction", r"\b(?:сократ\w*|уменьш\w*)\s+(?:число|количеств\w*)\s+(?:компонент\w*|деталей|элементов)|\b(?:упростит\w*|упрощ\w*)\s+конструкц\w*|\bтримминг\b|\bсвернуть\b"),
    ("resource_utilization", r"\b(?:использовать|задействовать|применить)\s+(?:доступн\w*|имеющ\w*|существующ\w*)?\s*(?:ресурс\w*|отход\w*|тепло\w*|энерг\w*)|\bдоступн\w*\s+ресурс\w*"),
)


def _clean(value: Any) -> str:
    return " ".join(str(value or "").split())


def _as_text_list(value: Any) -> list[str]:
    if value is None:
        return []
    if isinstance(value, (list, tuple, set)):
        return [_clean(item) for item in value if _clean(item)]
    text = _clean(value)
    return [part.strip() for part in re.split(r"[;\n]+", text) if part.strip()]


def _normalize(text: str) -> str:
    return " ".join(str(text or "").casefold().replace("ё", "е").split())


def _first_match(text: str, pairs: tuple[tuple[str, str], ...]) -> tuple[str, str] | None:
    for label, pattern in pairs:
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            return label, match.group(0)
    return None


def _first_object_match(text: str) -> str:
    """Выбрать объект, раньше всех упомянутый в тексте (при равенстве — по словарю)."""
    best: tuple[int, int, str] | None = None
    for order, (label, pattern) in enumerate(_OBJECT_PATTERNS):
        match = re.search(pattern, text, re.IGNORECASE)
        if match is None:
            continue
        candidate = (match.start(), order, label)
        if best is None or candidate < best:
            best = candidate
    return best[2] if best is not None else ""


def _extract_propositions(text: str) -> tuple[dict[str, Any], dict[str, str]]:
    """Извлечь проверяемые сведения о трубе/доступе/нагреве из утверждений."""
    lower = _normalize(text)
    facts: dict[str, Any] = {}
    sources: dict[str, str] = {}
    material_adjective = (
        r"(?:стальн\w*|сталь\w*|металлическ\w*|пластиков\w*|полимерн\w*|"
        r"медн\w*|алюминиев\w*|чугунн\w*|нержавеющ\w*)"
    )
    material = re.search(
        rf"(?:труб\w*|трубопровод\w*)\s+(?:из\s+)?{material_adjective}",
        lower,
    )
    if not material:
        material = re.search(
            rf"{material_adjective}\s+(?:труб\w*|трубопровод\w*)",
            lower,
        )
    if material:
        facts["pipe_material"] = material.group(0)
        sources["pipe_material"] = material.group(0)
    # Вопросительные формы не считаем подтверждёнными сведениями.
    statement = " ".join(part.strip(" ?") for part in re.split(r"[?]", lower))
    if any(re.search(pattern, statement) for pattern in _EXPLICIT_NO_ACCESS_PATTERNS):
        facts["external_access"] = False
        sources["external_access"] = statement
    elif any(re.search(pattern, statement) for pattern in _EXPLICIT_ACCESS_PATTERNS):
        facts["external_access"] = True
        sources["external_access"] = statement
    if any(re.search(pattern, statement) for pattern in _HEAT_FORBIDDEN_PATTERNS):
        facts["heat_allowed"] = False
        sources["heat_allowed"] = statement
    elif any(re.search(pattern, statement) for pattern in _HEAT_ALLOWED_PATTERNS):
        facts["heat_allowed"] = True
        sources["heat_allowed"] = statement
    return facts, sources


def _normalize_material_fragment(text: str) -> str:
    lowered = _normalize(text)
    if "нержав" in lowered:
        return "нержавеющая"
    if "сталь" in lowered:
        return "стальная"
    if "пластик" in lowered or "полимер" in lowered:
        return "пластиковая"
    if "чугун" in lowered:
        return "чугунная"
    if "мед" in lowered:
        return "медная"
    if "алюмин" in lowered:
        return "алюминиевая"
    if "металл" in lowered:
        return "металлическая"
    return _clean(text)


def extract_explicit_facts(text: str) -> dict[str, Any]:
    """Извлечь несколько явно указанных фактов из одного сообщения/ответа.

    Возвращает только подтверждённые утверждения; вопросы и отрицания не
    превращаются в положительные факты. Используется уточнениями, чтобы один
    ответ мог обновить несколько параметров без повторных вопросов.
    """
    source = str(text or "").strip()
    if not source or "?" in source:
        # Для смешанного сообщения извлекаем только утверждения до вопросов.
        source = source.split("?", 1)[0].strip()
    facts, _sources = _extract_propositions(source)
    normalized = _normalize(source)
    if "pipe_material" in facts:
        facts["pipe_material"] = _normalize_material_fragment(str(facts["pipe_material"]))
    for medium, pattern in _MEDIUM_PATTERNS:
        if re.search(pattern, normalized):
            if medium == "жидкость":
                continue
            if re.search(rf"(?:заполнен\w*|теч[её]т|поток|среда|внутри)\s+(?:\w+\s+)*{pattern}", normalized) or re.search(
                rf"{pattern}\s+(?:заполн|теч|поток)", normalized
            ) or medium == "воздух":
                facts.setdefault("medium", medium)
                break
    return facts


def _derived_goal(text: str, facts: Mapping[str, Any]) -> tuple[str, list[str]]:
    existing = _clean(facts.get("goal"))
    normalized = _normalize(text)
    matched = _first_match(normalized, _GOAL_PATTERNS)
    if existing:
        function_keys = functions_taxonomy.classify_text(existing + " " + normalized)
        return existing, function_keys
    if matched:
        goal, fragment = matched
        position = normalized.find(fragment)
        prefix = normalized[max(0, position - 40):position]
        tail = normalized[position + len(fragment):position + len(fragment) + 50]
        if re.search(
            r"(?:^|\b)(?:не|нельзя|без|запрещено|нет\s+необходимости|не\s+требуется|не\s+нужно)\s*$",
            prefix,
        ) or re.search(r"(?:не\s+нужно|не\s+требуется|не\s+следует)\b", tail):
            return "", []
        if goal == "определить направление потока":
            function_keys = ["determine_direction"]
        else:
            function_keys = functions_taxonomy.classify_text(goal + " " + normalized)
        return goal, function_keys
    general_goal = _extract_general_action_goal(text)
    if general_goal:
        function_keys = functions_taxonomy.classify_text(general_goal + " " + normalized)
        if not function_keys:
            function_keys = functions_taxonomy.classify_text(normalized)
        return general_goal, function_keys
    function_keys = functions_taxonomy.classify_text(normalized)
    return "", function_keys


def _classify(text: str, contradictions: tuple[StructuredContradiction, ...]) -> tuple[str, ...]:
    lower = _normalize(text)
    categories: list[str] = []
    for category, pattern in _VERB_CATEGORIES:
        if re.search(pattern, lower, re.IGNORECASE):
            categories.append(category)
    if "дефект" in lower and re.search(r"(?:неизвестн\w*|непонятн\w*)\s+причин|причин\w*\s+(?:дефект|неисправ|полом)", lower):
        categories.append("cause_effect_unknown")
    if re.search(r"\b(?:противореч\w*|конфликт\w*\s+требован|одновременно\s+(?:долж\w*|требу\w*))", lower):
        if any(item.kind == "physical" for item in contradictions):
            categories.append("physical_contradiction")
        elif contradictions:
            categories.append("technical_contradiction")
    for item in contradictions:
        if item.kind == "physical" and "physical_contradiction" not in categories:
            categories.append("physical_contradiction")
        if item.kind == "technical" and "technical_contradiction" not in categories:
            categories.append("technical_contradiction")
    # Сохраняем порядок категорий по таблице, добавляя неизвестные в конец.
    order = list(PROBLEM_CATEGORY_LABELS)
    return tuple(sorted(dict.fromkeys(categories), key=lambda item: order.index(item) if item in order else len(order)))


def select_tools(
    classifications: Iterable[str],
    *,
    text: str = "",
    contradictions: tuple[StructuredContradiction, ...] = (),
    has_known_method: bool = False,
) -> tuple[ToolChoice, ...]:
    """Минимальный достаточный набор инструментов по классификации задачи."""
    values = set(classifications)
    lower = _normalize(text)
    choices: list[ToolChoice] = []

    def add(tool_id: str, reason: str, priority: int = 1) -> None:
        if any(item.tool_id == tool_id for item in choices):
            return
        choices.append(ToolChoice(tool_id, TOOL_TITLES[tool_id], reason, priority))

    if "cause_effect_unknown" in values or (
        re.search(r"\bпричин\w*\b", lower)
        and re.search(
            r"\b(?:дефект|неисправ|полом|отказ|шум|вибрац|сбой)\w*|"
            r"(?:неизвестн|нет\s+данных|без\s+данных|непонятн)",
            lower,
        )
        and re.search(r"(?:неизвестн|непонятн|нет\s+данных|без\s+данных|причин)", lower)
    ):
        add("cause_effect_analysis", "Причина дефекта/отказа не установлена; нужен причинно-следственный анализ.", 1)
    if "physical_contradiction" in values or any(item.kind == "physical" for item in contradictions):
        add("physical_contradiction", "Выявлено требование противоположных свойств одного параметра.", 1)
    if "technical_contradiction" in values or any(item.kind == "technical" for item in contradictions):
        add("contradiction_matrix", "Сформулировано техническое противоречие; можно проверить матрицу.", 2)
    if "harmful_interaction" in values or re.search(r"\b(?:вредн\w*|шум|вибрац|перегрев|утечк|загрязн)\w*", lower):
        add("su_field_analysis", "Есть вредное взаимодействие или нежелательный эффект.", 2)
    if "useful_interaction" in values:
        add("inventive_standards", "Полезное взаимодействие недостаточно или требует развития.", 2)
    if "component_reduction" in values:
        add("functional_trimming", "Требуется сократить число компонентов/операций.", 2)
    if "resource_utilization" in values or re.search(r"\b(?:доступн\w*|имеющ\w*)\s+ресурс\w*", lower):
        add("resource_ikr", "Требуется использовать доступные ресурсы и ИКР.", 2)
    if values & {"measurement", "detection", "physical_principle_search", "defect_elimination"}:
        add("effects_guide", "Нужно измерить/обнаружить параметр или подобрать физический принцип.", 1)
    if "physical_principle_search" in values or "alternative_technology" in values or not has_known_method:
        add("functional_search", "Неизвестен готовый способ выполнения функции; нужен функционально-ориентированный поиск.", 2)
    if "multi_candidate" in values or "need_ranking" in values:
        add("multi_criteria_ranking", "Найдено несколько концепций; нужно многокритериальное сравнение.", 3)
    if "resource_utilization" not in values and any(
        cat in values for cat in ("performance_improvement", "energy_reduction", "material_reduction", "cost_reduction")
    ) and not values & {"physical_contradiction", "harmful_interaction"}:
        add("resource_ikr", "Цель улучшения — проверить ИКР и ресурсы существующей системы.", 3)
    if not choices:
        add("functional_search", "Прямой метод не определён; начать с функционально-ориентированного поиска.", 2)
    choices.sort(key=lambda item: (item.priority, TOOL_ORDER.index(item.tool_id)))
    return tuple(choices)


def ideal_result_text(model: TaskModel) -> str:
    system = model.object or model.system or "система"
    goal = model.goal or model.main_function or "выполнять требуемую функцию"
    prohibitions = "; ".join(item for item in model.prohibitions if item)
    suffix = f" при ограничениях: {prohibitions}" if prohibitions else " без дополнительных устройств и вредных действий"
    return f"ИКР (целевая модель): {system} сама выполняет «{goal}»{suffix}."


def _structured_contradictions(
    contradictions: Iterable[Contradiction], object_name: str, ideal: str
) -> tuple[StructuredContradiction, ...]:
    result: list[StructuredContradiction] = []
    for item in contradictions:
        if "физическ" in item.kind:
            kind = "physical"
            physical_parameter = " и ".join(x for x in (item.improving, item.worsening) if x)
        elif "техническ" in item.kind:
            kind = "technical"
            physical_parameter = ""
        else:
            kind = "general"
            evidence_lower = _normalize(item.evidence)
            if item.improving and item.worsening and any(
                marker in evidence_lower
                for marker in ("при сохранении", "сохранив", "не ухудшив", "не изменив")
            ):
                kind = "technical"
            physical_parameter = ""
        improving = _clean(item.improving)
        worsening = _clean(item.worsening)
        result.append(
            StructuredContradiction(
                kind=kind,
                improving=improving,
                worsening=worsening,
                requirement_a=improving,
                requirement_b=worsening,
                action_a=f"обеспечить: {improving}" if improving else "",
                action_b=f"сохранить/ограничить: {worsening}" if worsening else "",
                conflicting_element=object_name,
                conflicting_property=f"{improving} / {worsening}".strip(" /"),
                physical_parameter=physical_parameter,
                ideal_result=ideal,
                separation=tuple(item.separation),
                evidence=_clean(item.evidence),
            )
        )
    return tuple(result)


def _extract_query_goal(text: str) -> str:
    lower = _normalize(text)
    matched = _first_match(lower, _GOAL_PATTERNS)
    if not matched:
        return _extract_general_action_goal(text)
    goal, fragment = matched
    position = lower.find(fragment)
    prefix = lower[max(0, position - 40):position]
    tail = lower[position + len(fragment):position + len(fragment) + 50]
    if re.search(
        r"(?:^|\b)(?:не|нельзя|без|запрещено|нет\s+необходимости|не\s+требуется|не\s+нужно)\s*$",
        prefix,
    ) or re.search(r"(?:не\s+нужно|не\s+требуется|не\s+следует)\b", tail):
        return ""
    return goal


def build_task_model(
    text: str,
    session: AnalysisSession | None = None,
    *,
    fact_overrides: Mapping[str, Any] | None = None,
    known_facts: Mapping[str, Any] | None = None,
    asked_parameters: Iterable[str] = (),
    clarification_round: int = 0,
) -> TaskModel:
    """Собрать формализованную модель из текста и результатов анализа."""
    source = str(text or "").strip()
    normalized = _normalize(source)
    facts: dict[str, Any] = {}
    if session is not None:
        facts.update({k: v for k, v in session.facts.items() if k not in {"tokens", "quantities", "domain_candidates", "workbook_matches"}})
    if fact_overrides:
        facts.update({str(k): v for k, v in fact_overrides.items() if v not in (None, "")})
    propositions, proposition_sources = _extract_propositions(source)
    if known_facts:
        for key, value in known_facts.items():
            if value not in (None, ""):
                propositions[str(key)] = value
                proposition_sources[str(key)] = "clarification"
    merged_facts = {**propositions}
    # Пользовательские переопределения имеют приоритет над эвристикой.
    if fact_overrides:
        for key, value in fact_overrides.items():
            if value not in (None, ""):
                merged_facts[str(key)] = value

    object_name = _clean(merged_facts.get("object") or facts.get("object"))
    if not object_name:
        object_name = _first_object_match(normalized)
    medium = _clean(merged_facts.get("medium") or facts.get("medium"))
    if not medium:
        matched_medium = _first_match(normalized, _MEDIUM_PATTERNS)
        if matched_medium:
            medium = matched_medium[0]
    goal, function_keys = _derived_goal(source, {**facts, **merged_facts})
    if not goal:
        goal = _extract_query_goal(source)
    main_function = goal
    if goal == "определить направление потока":
        main_function = "определить направление потока"
        function_keys = list(dict.fromkeys(["determine_direction", *function_keys]))
    elif goal and not function_keys:
        function_keys = functions_taxonomy.classify_text(goal)
    # Если функция явно не распознана, но описание есть, сохраняем фразу цели.
    if main_function and not function_keys:
        function_keys = functions_taxonomy.classify_text(source)

    constraints: list[str] = []
    if session is not None:
        constraints.extend(item.description for item in session.constraints if _clean(item.description))
    for pattern in (
        r"\bбез\s+([^,.!?;]+)",
        r"\bне\s+(?:вскрывая|открывая|разбирая|останавливая|нарушая|разрушая|повреждая|касаясь|нагревая|вводя|выводя)\s+([^,.!?;]*)",
        r"\bне\s+(?:вскрывать|открывать|разбирать|останавливать|нарушать|разрушать|повреждать|касаться|нагревать|вводить|выводить|использовать|применять|допускать)\b([^,.!?;]*)",
        r"\bнельзя\s+([^,.!?;]+)",
        r"\bзапрещено\s+([^,.!?;]+)",
        r"\bзапрещ\w*\s+([^,.!?;]+)",
    ):
        for match in re.finditer(pattern, normalized):
            fragment = match.group(0).strip()
            if fragment and fragment not in constraints:
                constraints.append(fragment)
    constraints = list(dict.fromkeys(constraints))
    # Убрать короткие дубли, вложенные в полную формулировку ограничения.
    constraints = [
        item
        for item in constraints
        if not any(item != other and item.casefold() in other.casefold() for other in constraints)
    ]
    prohibitions = [
        item
        for item in constraints
        if re.match(r"^(?:без\b|не\s|нельзя\b|запрещ)", item.casefold())
    ]
    requirements = [
        item
        for item in constraints
        if item not in prohibitions
    ]
    resources = _as_text_list(propositions.get("resources", facts.get("resources")))
    if not resources:
        for pattern in (
            r"(?:доступные|имеющиеся)\s+ресурсы\s*[:\-—]\s*([^.!?]+)",
            r"(?:есть|имеется)\s+(доступ\s+к\s+[^,.!?;]+)",
        ):
            resource_match = re.search(pattern, source, re.IGNORECASE)
            if resource_match:
                resources.extend(_as_text_list(resource_match.group(1)))
    resources.extend(
        item
        for item in ("доступ к наружной поверхности",)
        if propositions.get("external_access") is True
    )
    undesirable: list[str] = []
    for item in prohibitions:
        cleaned = re.sub(r"^(?:без\s+|не\s+|нельзя\s+|запрещено\s+)", "", item).strip()
        if cleaned and cleaned not in undesirable:
            undesirable.append(cleaned)
    if session is not None:
        for contradiction in session.contradictions:
            if contradiction.worsening and contradiction.worsening not in undesirable:
                undesirable.append(_clean(contradiction.worsening))
    causes: list[str] = []
    for pattern in (r"причина\s*(?:—|-|:)?\s*([^.!?;]+)", r"из-за\s+([^,.!?;]+)"):
        cause_match = re.search(pattern, source, re.IGNORECASE)
        if cause_match:
            value = _clean(cause_match.group(1))
            if value and value not in causes:
                causes.append(value)
    subsystems = list(_as_text_list(facts.get("components")))
    target_metrics: list[str] = []
    if session is not None:
        for quantity in session.facts.get("quantities", ()):
            original = _clean(getattr(quantity, "original", quantity))
            if original and original not in target_metrics:
                target_metrics.append(original)
    # Неизвестные параметры формируются только из реально отсутствующих сведений.
    unknowns: list[str] = []
    if object_name in {"труба", "трубопровод"}:
        if "pipe_material" not in merged_facts:
            unknowns.append("материал трубы")
        if "external_access" not in merged_facts:
            unknowns.append("доступ к наружной поверхности")
        if "heat_allowed" not in merged_facts and (
            "measurement" in _classify(source, ())
            or "determine_direction" in function_keys
        ):
            unknowns.append("допустимость локального теплового воздействия")
    if not object_name:
        unknowns.append("объект задачи")
    if not goal:
        unknowns.append("цель/требуемая функция")
    lacks_cause = bool(
        re.search(
            r"(?:без\s+данных|нет\s+данных|неизвестн\w*|непонятн\w*)\s+(?:о|об)?\s*причин|"
            r"причин\w*\s+(?:неизвестн|непонятн|не\s+установлен)",
            normalized,
        )
    )
    lacks_resources = bool(
        re.search(
            r"(?:без\s+данных|нет\s+данных|неизвестн\w*)\s+(?:о|об)?\s*(?:доступн\w*\s+)?ресурс|"
            r"ресурс\w*\s+(?:неизвестн|непонятн|не\s+указан)",
            normalized,
        )
        or (
            re.search(r"без\s+данных|нет\s+данных", normalized)
            and "ресурс" in normalized
        )
    )
    if lacks_cause:
        unknowns.append("причина нежелательного эффекта")
    if lacks_resources:
        unknowns.append("доступные ресурсы")

    source_without_prohibitions = normalized
    for prohibition in prohibitions:
        phrase = _normalize(prohibition)
        if phrase and phrase in source_without_prohibitions:
            source_without_prohibitions = source_without_prohibitions.replace(phrase, " ")
    classification_text = " ".join([source_without_prohibitions, goal, *requirements])
    classifications_list = list(
        _classify(
            classification_text,
            _structured_contradictions(
                session.contradictions if session is not None else (), object_name, ""
            ),
        )
    )
    if lacks_cause and "cause_effect_unknown" not in classifications_list:
        classifications_list.append("cause_effect_unknown")
    if lacks_resources and "resource_utilization" not in classifications_list:
        classifications_list.append("resource_utilization")
    classifications = tuple(classifications_list)
    if "cause_effect_unknown" in classifications:
        # Внутренняя категория не входит в публичный словарь, но нужна маршрутизатору.
        pass
    contradictions = _structured_contradictions(
        session.contradictions if session is not None else (), object_name, ""
    )
    ideal = ideal_result_text(
        TaskModel(
            source_text=source,
            normalized_text=normalized,
            object=object_name,
            goal=goal,
            main_function=main_function,
            prohibitions=tuple(prohibitions),
        )
    )
    contradictions = tuple(
        StructuredContradiction(**{**item.to_dict(), "ideal_result": ideal})
        for item in contradictions
    )
    tools = select_tools(
        classifications,
        text=classification_text,
        contradictions=contradictions,
        has_known_method=bool(function_keys and not any(
            category in classifications for category in ("physical_principle_search", "alternative_technology")
        )),
    )
    task_facts: list[TaskFact] = []
    explicit_keys: dict[str, str] = {}
    if session is not None:
        for key, meta in session.fact_meta.items():
            if key not in facts:
                continue
            status = FactStatus.CONFIRMED if meta.confirmed else FactStatus.ASSUMPTION
            explicit_keys[key] = meta.source
            task_facts.append(
                TaskFact(key, meta.value, status, meta.source, meta.method)
            )
    for key, value in merged_facts.items():
        if key in {"object", "goal", "components", "quantities"}:
            continue
        if key in explicit_keys and any(item.key == key for item in task_facts):
            continue
        if key in proposition_sources:
            method = "clarification" if proposition_sources[key] == "clarification" else "user_text"
            status = FactStatus.CONFIRMED
            source_ref = proposition_sources[key]
        elif fact_overrides and key in fact_overrides:
            method = "user_edit"
            status = FactStatus.CONFIRMED
            source_ref = "user_edit"
        else:
            method = "heuristic"
            status = FactStatus.ASSUMPTION
            source_ref = str(facts.get(key) or "")
        task_facts.append(TaskFact(key, value, status, source_ref, method))
    # Добавляем явные сведения о среде/объекте/цели с различимым происхождением.
    if object_name:
        status = FactStatus.CONFIRMED if (fact_overrides and "object" in fact_overrides) or "object" in (session.facts if session else {}) else FactStatus.ASSUMPTION
        source_ref = "object:" + object_name
        if not any(item.key == "object" for item in task_facts):
            task_facts.append(TaskFact("object", object_name, status, source_ref, "dictionary" if status is FactStatus.ASSUMPTION else "user_text"))
    if medium:
        task_facts.append(TaskFact("medium", medium, FactStatus.CONFIRMED if medium in normalized else FactStatus.ASSUMPTION, "medium:" + medium, "user_text" if medium in normalized else "heuristic"))
    if goal:
        task_facts.append(TaskFact("goal", goal, FactStatus.CONFIRMED if goal in normalized else FactStatus.ASSUMPTION, "goal:" + goal, "user_text" if goal in normalized else "derived"))
    if object_name and object_name not in {"труба", "трубопровод"}:
        pass
    known_fact_keys = {"pipe_material", "external_access", "heat_allowed", "medium", "object"}
    refused = [
        key for key, value in propositions.items() if value is False
    ]
    filtered_unknowns = []
    for item in unknowns:
        if "материал" in item and ("pipe_material" in merged_facts or "pipe_material" in refused):
            continue
        if "доступ" in item and ("external_access" in merged_facts or "external_access" in refused):
            continue
        if "теплов" in item and ("heat_allowed" in merged_facts or "heat_allowed" in refused):
            continue
        filtered_unknowns.append(item)
    return TaskModel(
        source_text=source,
        normalized_text=normalized,
        system=object_name,
        supersystem=_clean(merged_facts.get("supersystem") or facts.get("supersystem")),
        subsystems=tuple(subsystems),
        object=object_name,
        medium=medium,
        main_function=main_function,
        function_keys=tuple(dict.fromkeys(str(key) for key in function_keys)),
        auxiliary_functions=tuple(_as_text_list(facts.get("auxiliary_functions"))),
        goal=goal,
        target_metrics=tuple(target_metrics),
        undesirable_effects=tuple(undesirable),
        causes=tuple(causes),
        known_solutions=tuple(_as_text_list(facts.get("known_solutions"))),
        shortcomings=tuple(_as_text_list(facts.get("shortcomings"))),
        requirements=tuple(requirements),
        constraints=tuple(constraints),
        prohibitions=tuple(prohibitions),
        resources=tuple(dict.fromkeys(resources)),
        factual_context=tuple(
            _clean(v) for k, v in merged_facts.items()
            if k in {"pipe_material", "external_access", "heat_allowed", "medium"} and _clean(v)
        ),
        contradictions=contradictions,
        unknowns=tuple(dict.fromkeys(filtered_unknowns)),
        facts=tuple(task_facts),
        classifications=classifications,
        tools=tools,
        ideal_result=ideal,
        clarification_round=max(0, int(clarification_round)),
        asked_parameters=tuple(dict.fromkeys(str(x) for x in asked_parameters)),
        metadata={
            "known_fact_keys": sorted(known_fact_keys),
            "refused_fact_keys": sorted(refused),
            "classifications_labels": {
                item: PROBLEM_CATEGORY_LABELS.get(item, "Причина дефекта не установлена")
                for item in classifications
            },
            "evidence_scope": "эвристики; требуется проверка пользователем/экспертом",
        },
    )


def classification_labels(categories: Iterable[str]) -> list[str]:
    return [
        PROBLEM_CATEGORY_LABELS.get(str(item), "Причина дефекта не установлена" if str(item) == "cause_effect_unknown" else str(item))
        for item in categories
    ]


def summarize_task_model(model: TaskModel) -> list[str]:
    """Краткие строки для интерфейса/аудита."""
    lines = ["Формализованная модель задачи:"]
    if model.object:
        lines.append(f"Объект: {model.object}")
    if model.medium:
        lines.append(f"Среда: {model.medium}")
    if model.goal:
        lines.append(f"Функция/цель: {model.main_function or model.goal}")
    if model.function_keys:
        lines.append("Инженерные функции: " + ", ".join(model.function_keys))
    if model.classifications:
        lines.append("Классификация: " + "; ".join(classification_labels(model.classifications)))
    if model.constraints:
        lines.append("Ограничения: " + "; ".join(model.constraints))
    if model.unknowns:
        lines.append("Неизвестно: " + "; ".join(model.unknowns))
    if model.contradictions:
        for item in model.contradictions:
            lines.append(
                f"Противоречие ({item.kind}): {item.improving or '—'} / {item.worsening or '—'}"
            )
    if model.tools:
        lines.append("Инструменты ТРИЗ:")
        for tool in model.tools:
            lines.append(f"- {tool.title}: {tool.reason}")
    if model.ideal_result:
        lines.append(model.ideal_result)
    return lines

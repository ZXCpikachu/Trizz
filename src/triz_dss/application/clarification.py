"""Состояние уточнений: канонические параметры, приоритеты и лимиты циклов.

Модуль не зависит от GUI и LLM. Он устраняет повторные смысловые вопросы,
различает параметры разных объектов, сохраняет ответы «Не знаю»/пропуск и
ограничивает автоматические циклы: первый — до 5 вопросов, второй — до 2,
после чего автоматические уточнения завершаются.
"""

from __future__ import annotations

import re
from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field
from typing import Any

from triz_dss.application.question_equivalence import canonical_question_key
from triz_dss.engine.task_model import extract_explicit_facts

MAX_CLARIFICATION_ROUNDS = 2
FIRST_ROUND_LIMIT = 5
SECOND_ROUND_LIMIT = 2

STATUS_ASKED = "asked"
STATUS_CONFIRMED = "confirmed"
STATUS_REFUTED = "refuted"
STATUS_USER_UNKNOWN = "user_unknown"
STATUS_SKIPPED = "skipped"
STATUS_EXTRACTED = "extracted"
STATUS_CONFLICTING = "conflicting"

_OBJECT_NOUNS = (
    "труба", "трубопровод", "стенка", "изоляция", "насос", "клапан",
    "датчик", "сосуд", "емкость", "ёмкость", "подшипник", "двигатель",
    "покрытие", "футеровка", "корпус", "деталь", "среда", "жидкость",
)


def _norm(text: str) -> str:
    return " ".join(str(text or "").casefold().replace("ё", "е").split())


def _object_in_question(question: str, *, default: str = "объект") -> str:
    lowered = _norm(question)
    for noun in _OBJECT_NOUNS:
        if re.search(rf"\b{re.escape(noun)}\w*\b", lowered):
            if noun in {"трубопровод"}:
                return "труба"
            if noun in {"емкость", "ёмкость"}:
                return "емкость"
            return noun
    return default


def _object_for_material(question: str) -> str:
    lowered = _norm(question)
    found = _object_in_question(lowered, default="")
    if found:
        return found
    # «Из какого материала изготовлена труба?»
    match = re.search(r"материал\w*\s+(?:изготовлен\w*\s+)?([а-яё-]+)", lowered)
    if match and match.group(1) not in {"какой", "какова", "чего"}:
        return match.group(1)
    return "объект"


def parameter_key(question: str) -> str:
    """Канонический ключ запрашиваемого параметра (не текста вопроса)."""
    text = _norm(question)
    if not text:
        return ""
    material = re.search(r"\bматериал\w*\b|\bиз\s+какого\s+материала\b", text)
    if material:
        obj = _object_for_material(text)
        return "pipe_material" if obj == "труба" else f"material:{obj}"
    if re.search(r"\b(?:стальн|металлическ|пластиков|медн|чугунн|алюминиев)\w*\b", text) and re.search(
        r"\b(?:труба|трубопровод)\w*\b", text
    ):
        return "pipe_material"
    if re.search(r"\bдоступ\w*\b", text):
        obj = _object_in_question(text, default="")
        suffix = f":{obj}" if obj and obj not in {"объект", "стенка"} else ""
        if re.search(r"\b(?:внутренн|внутрь)\w*\b", text):
            return "internal_access" + suffix
        if re.search(r"\b(?:наружн|внешн|снаруж)\w*\b", text):
            if obj == "труба" or not suffix:
                return "external_access"
            return "external_access" + suffix
        return "access_unspecified" + suffix
    if re.search(r"\b(?:теплов\w*\s+воздейств|нагрев\w*|нагревать)\w*\b", text):
        return "heat_allowed"
    if re.search(r"\b(?:рабоч\w*\s+сред|что\s+течет|жидкост\w*\s+в\s+трубе)\w*\b", text):
        return "medium"
    if re.search(r"\b(?:диаметр|толщин\w*\s+стенк)\w*\b", text):
        return "pipe_geometry"
    if re.search(r"\bскорост\w*\s+поток", text):
        return "flow_velocity"
    if re.search(r"\bдавлени\w*\b", text):
        return "pressure"
    if re.search(r"\bтемператур\w*\s+вод", text):
        return "water_temperature"
    if re.search(r"\b(?:марк\w*\s+стал|тип\w*\s+датчик|модел\w*\s+датчик)\b", text):
        return "equipment_detail"
    # Фолбэк: семантически нормализованный текст вопроса.
    key = canonical_question_key(question)
    return f"q:{key}" if key else ""


_DESIGN_DETAIL_PATTERNS = (
    r"\bдиаметр\w*\b",
    r"\bтолщин\w*\s+стенк\w*\b",
    r"\bмарк\w*\s+стал\w*\b",
    r"\bтемператур\w*\s+вод\w*\b",
    r"\bдавлени\w*\b.*\bтруб\w*\b",
    r"\bскорост\w*\s+поток\w*\b",
    r"\b(?:модел\w*|тип\w*)\s+датчик\w*\b",
)


def is_design_detail(question: str) -> bool:
    """Параметры, которые нужны для детального проектирования, а не концепции."""
    text = _norm(question)
    return any(re.search(pattern, text) for pattern in _DESIGN_DETAIL_PATTERNS)


def question_priority(question: str) -> int:
    """0 — критический, 1 — значимый, 2 — второстепенный/проектный."""
    text = _norm(question)
    if is_design_detail(question):
        return 2
    if any(
        marker in text
        for marker in (
            "безопас", "нельзя", "запрещ", "гермет", "разруш", "прочност",
            "цель", "объект", "сред", "назначен", "доступ", "материал",
            "нагрев", "измер", "обнаруж", "дефект",
        )
    ):
        return 0 if any(m in text for m in ("безопас", "нельзя", "запрещ", "цель", "объект")) else 1
    return 1


@dataclass
class ParameterRecord:
    parameter: str
    status: str = STATUS_ASKED
    texts: list[str] = field(default_factory=list)
    answer: str = ""
    round_no: int = 0

    @property
    def final(self) -> bool:
        return self.status in {
            STATUS_CONFIRMED, STATUS_REFUTED, STATUS_USER_UNKNOWN,
            STATUS_SKIPPED, STATUS_EXTRACTED, STATUS_CONFLICTING,
        }


@dataclass
class ClarificationState:
    """Программно управляемое состояние уточнений для одной задачи."""

    task_key: str = ""
    round_no: int = 0
    records: dict[str, ParameterRecord] = field(default_factory=dict)
    extracted: dict[str, Any] = field(default_factory=dict)
    conflicts: dict[str, list[str]] = field(default_factory=dict)
    max_rounds: int = MAX_CLARIFICATION_ROUNDS

    def parameter_for(self, question: str) -> str:
        return parameter_key(question)

    @staticmethod
    def _same_value(left: Any, right: Any) -> bool:
        if isinstance(left, bool) or isinstance(right, bool):
            return bool(left) == bool(right)
        return " ".join(str(left or "").casefold().split()) == " ".join(
            str(right or "").casefold().split()
        )

    def _remember(self, parameter: str, value: Any, *, status: str = STATUS_EXTRACTED, answer: str = "") -> None:
        previous = self.extracted.get(parameter, object())
        if parameter in self.extracted and not self._same_value(previous, value):
            self.conflicts.setdefault(parameter, [str(previous)])
            if str(value) not in self.conflicts[parameter]:
                self.conflicts[parameter].append(str(value))
            self.extracted.pop(parameter, None)
            rec = self.records.setdefault(parameter, ParameterRecord(parameter=parameter))
            rec.status = STATUS_CONFLICTING
            rec.answer = str(value)
            return
        self.extracted[parameter] = value
        self.conflicts.pop(parameter, None)
        rec = self.records.setdefault(parameter, ParameterRecord(parameter=parameter))
        rec.status = status
        rec.answer = answer or str(value)

    def record_extracted(self, facts: Mapping[str, Any]) -> None:
        mapping = {
            "pipe_material": "pipe_material",
            "external_access": "external_access",
            "heat_allowed": "heat_allowed",
            "medium": "medium",
        }
        for source_key, target_key in mapping.items():
            if source_key in facts and facts[source_key] not in (None, ""):
                self._remember(target_key, facts[source_key])

    def should_skip(self, question: str) -> bool:
        """Не задавать вопрос, если параметр уже известен/спрашивался/пропущен."""
        param = self.parameter_for(question)
        if not param:
            return True
        if not param.startswith("q:") and param in self.extracted:
            return True
        rec = self.records.get(param)
        return bool(rec is not None and (rec.status != STATUS_ASKED or rec.round_no > 0))

    def mark_asked(self, question: str, round_no: int) -> None:
        param = self.parameter_for(question)
        if not param:
            return
        rec = self.records.setdefault(param, ParameterRecord(parameter=param))
        if question not in rec.texts:
            rec.texts.append(question)
        rec.status = STATUS_ASKED
        rec.round_no = round_no

    def apply_answer(self, question: str, answer: str) -> None:
        param = self.parameter_for(question)
        if not param:
            return
        rec = self.records.setdefault(param, ParameterRecord(parameter=param))
        if question not in rec.texts:
            rec.texts.append(question)
        text = str(answer or "").strip()
        rec.answer = text
        lowered = _norm(text)
        if not text:
            rec.status = STATUS_SKIPPED
        elif lowered in {"неизвестно", "не знаю", "не уверен", "unknown"}:
            rec.status = STATUS_USER_UNKNOWN
        elif lowered in {"не применимо", "пропустить", "skip"}:
            rec.status = STATUS_SKIPPED
        elif re.match(r"^(?:нет|не\b|отсутств|запрещ|недопуст|нельзя)", lowered):
            rec.status = STATUS_REFUTED
        else:
            rec.status = STATUS_CONFIRMED
        if param == "pipe_material":
            if rec.status == STATUS_CONFIRMED:
                normalized_material = extract_explicit_facts(lowered).get("pipe_material")
                if not normalized_material:
                    if "сталь" in lowered:
                        normalized_material = "стальная"
                    elif "пластик" in lowered or "полимер" in lowered:
                        normalized_material = "пластиковая"
                    elif "мед" in lowered:
                        normalized_material = "медная"
                    elif "чугун" in lowered:
                        normalized_material = "чугунная"
                    else:
                        normalized_material = text
                self._remember(param, normalized_material, status=STATUS_CONFIRMED, answer=text)
            elif rec.status == STATUS_REFUTED:
                self._remember(param, False, status=STATUS_REFUTED, answer=text)
        elif param in {"external_access", "heat_allowed"}:
            if rec.status == STATUS_CONFIRMED:
                self._remember(param, True, status=STATUS_CONFIRMED, answer=text)
            elif rec.status == STATUS_REFUTED:
                self._remember(param, False, status=STATUS_REFUTED, answer=text)
        elif param == "medium" and rec.status == STATUS_CONFIRMED:
            self._remember(param, text, status=STATUS_CONFIRMED, answer=text)
        # Один ответ может содержать несколько явных фактов: обновляем их все.
        if text and rec.status == STATUS_CONFIRMED:
            for extra_key, extra_value in extract_explicit_facts(lowered).items():
                if extra_key == param:
                    continue
                if extra_key in {"pipe_material", "external_access", "heat_allowed", "medium"}:
                    self._remember(
                        extra_key, extra_value, status=STATUS_CONFIRMED, answer=text
                    )

    def apply_answers(self, answers: Iterable[tuple[str, str]]) -> None:
        for question, answer in answers:
            self.apply_answer(question, answer)

    def round_limit(self, round_no: int | None = None) -> int:
        current = self.round_no + 1 if round_no is None else int(round_no)
        if current <= 1:
            return FIRST_ROUND_LIMIT
        if current == 2:
            return SECOND_ROUND_LIMIT
        return 0

    def can_start_round(self, round_no: int | None = None) -> bool:
        current = self.round_no + 1 if round_no is None else int(round_no)
        return current <= self.max_rounds

    def known_facts(self) -> dict[str, Any]:
        return dict(self.extracted)

    def pending_parameters(self) -> list[str]:
        return [param for param, rec in self.records.items() if not rec.final]

    def summary(self) -> dict[str, Any]:
        by_status: dict[str, int] = {}
        for rec in self.records.values():
            by_status[rec.status] = by_status.get(rec.status, 0) + 1
        return {
            "round_no": self.round_no,
            "max_rounds": self.max_rounds,
            "asked_parameters": list(self.records),
            "by_status": by_status,
            "extracted": dict(self.extracted),
            "conflicts": {key: list(value) for key, value in self.conflicts.items()},
        }

    def filter_questions(
        self,
        proposed: Iterable[str],
        *,
        round_no: int | None = None,
        include_design_details: bool = False,
    ) -> list[str]:
        """Отфильтровать повторы/пропуски/проектные детали и ограничить пакет."""
        current = self.round_no + 1 if round_no is None else int(round_no)
        limit = self.round_limit(current)
        if limit <= 0:
            return []
        prepared: list[tuple[int, int, str, str]] = []
        seen_parameters: set[str] = set()
        seen_keys: set[str] = set()
        for index, raw in enumerate(proposed):
            question = " ".join(str(raw or "").split())
            if not question or self.should_skip(question):
                continue
            if not include_design_details and is_design_detail(question):
                continue
            param = self.parameter_for(question)
            key = canonical_question_key(question)
            if param in seen_parameters or key in seen_keys:
                continue
            seen_parameters.add(param)
            seen_keys.add(key)
            prepared.append((question_priority(question), index, param, question))
        prepared.sort(key=lambda item: (item[0], item[1]))
        return [item[3] for item in prepared[:limit]]

    def questions_to_confirm_without_answers(self, model_unknowns: Iterable[str]) -> list[str]:
        return [item for item in model_unknowns if item]

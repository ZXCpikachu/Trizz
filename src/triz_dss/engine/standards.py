"""Алгоритмическая классификация изобретательских стандартов WUMM.

Модуль работает только с уже сохранённым офлайн-снимком
``knowledge_sources/wumm/extracted.json`` и не обращается к сети. 100 узлов
онтологии разделяются на 24 класса/подраздела и 76 самостоятельных стандартов
(листья дерева по префиксам идентификаторов). Выбор стандартов для ситуации —
детерминированная эвристика по ветви классической классификации и словам
контекста; она не заменяет экспертную проверку применимости.
"""

from __future__ import annotations

import json
import re
from collections import Counter
from collections.abc import Iterable
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Any

DATA_PATH = (
    Path(__file__).resolve().parents[1]
    / "infrastructure"
    / "data"
    / "knowledge_sources"
    / "wumm"
    / "extracted.json"
)

SITUATION_LABELS: dict[str, str] = {
    "missing_interaction": "Отсутствующее взаимодействие (нужно построить веполь)",
    "insufficient_interaction": "Недостаточное взаимодействие (нужно усилить/развить)",
    "harmful_interaction": "Вредное взаимодействие (нужно устранить/локализовать)",
    "measurement_detection": "Измерение или обнаружение",
    "transformation": "Необходимость преобразования взаимодействия/свойств",
    "resource_use": "Использование доступных ресурсов и полей",
}

_SITUATION_PREFIXES: dict[str, tuple[str, ...]] = {
    "missing_interaction": ("S_111", "S_112", "S_113", "S_114", "S_115", "S_11", "S_5", "S_52"),
    "insufficient_interaction": ("S_2", "S_3", "S_5"),
    "harmful_interaction": ("S_12", "S_2", "S_5"),
    "measurement_detection": ("S_4", "S_42", "S_43", "S_44"),
    "transformation": ("S_53", "S_54", "S_5", "S_3"),
    "resource_use": ("S_3", "S_52", "S_5", "S_54"),
}

_TOP_CLASS_NAMES = {
    "1": "Построение и разрушение вепольных систем",
    "2": "Улучшение/развитие вепольных моделей",
    "3": "Переход к над-/подсистемам и би-/полисистемам",
    "4": "Обнаружение и измерение",
    "5": "Использование полей, фазовых переходов и эффектов",
}

_TOKEN_RE = re.compile(r"[A-Za-zА-Яа-яЁё0-9]+")


@dataclass(frozen=True)
class StandardNode:
    id: str
    name_ru: str
    name_en: str
    name_de: str
    is_standard: bool
    top_class: str
    parent_id: str | None
    examples: tuple[str, ...]
    omitted_from_pack: bool = False

    @property
    def kind_label(self) -> str:
        if self.is_standard:
            return "стандарт"
        if self.top_class in {"1", "2", "3", "4", "5"} and len(self.id) <= 4:
            return "класс"
        return "подраздел"


@dataclass(frozen=True)
class StandardChoice:
    standard_id: str
    name: str
    situation: str
    reason: str
    top_class: str
    examples: tuple[str, ...] = ()

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.standard_id,
            "name": self.name,
            "situation": self.situation,
            "situation_label": SITUATION_LABELS.get(self.situation, self.situation),
            "reason": self.reason,
            "top_class": self.top_class,
            "examples": list(self.examples),
        }


@dataclass(frozen=True)
class StandardsStructure:
    nodes: tuple[StandardNode, ...]
    omitted_duplicates: tuple[str, ...]

    @property
    def standards(self) -> tuple[StandardNode, ...]:
        return tuple(node for node in self.nodes if node.is_standard)

    @property
    def groups(self) -> tuple[StandardNode, ...]:
        return tuple(node for node in self.nodes if not node.is_standard)

    def by_id(self, standard_id: str) -> StandardNode | None:
        for node in self.nodes:
            if node.id == standard_id:
                return node
        return None

    def summary(self) -> dict[str, Any]:
        by_class = Counter(node.top_class for node in self.nodes if node.is_standard)
        groups_by_class = Counter(node.top_class for node in self.nodes if not node.is_standard)
        return {
            "nodes_total": len(self.nodes),
            "standalone_standards": len(self.standards),
            "class_and_section_nodes": len(self.groups),
            "standards_by_class": dict(sorted(by_class.items())),
            "groups_by_class": dict(sorted(groups_by_class.items())),
            "omitted_duplicates": list(self.omitted_duplicates),
            "top_class_labels": dict(_TOP_CLASS_NAMES),
        }


def _labels(entry: dict[str, Any]) -> dict[str, str]:
    raw_labels = entry.get("labels")
    labels: dict[str, Any] = raw_labels if isinstance(raw_labels, dict) else {}
    return {str(k): str(v or "").strip() for k, v in labels.items()}


def _examples(entry: dict[str, Any]) -> tuple[str, ...]:
    values: list[str] = []
    raw = entry.get("examples") or []
    if isinstance(raw, list):
        for item in raw:
            if isinstance(item, (list, tuple)) and len(item) == 2:
                text = " ".join(str(item[1] or "").split())
            else:
                text = " ".join(str(item or "").split())
            if text and text not in values:
                values.append(text)
    return tuple(values)


def _parent_for(node_id: str, all_ids: set[str]) -> str | None:
    if not node_id.startswith("S_"):
        return None
    candidates = [
        other
        for other in all_ids
        if other != node_id
        and node_id.startswith(other)
        and node_id[len(other):].isdigit()
    ]
    return max(candidates, key=len) if candidates else None


@lru_cache(maxsize=1)
def load_standards_structure(path: str | None = None) -> StandardsStructure:
    target = Path(path) if path else DATA_PATH
    data = json.loads(target.read_text(encoding="utf-8"))
    raw_standards = data.get("standards")
    if not isinstance(raw_standards, list) or not raw_standards:
        raise ValueError("В архиве WUMM отсутствует список стандартов")
    ids = {str(item.get("id")) for item in raw_standards if isinstance(item, dict)}
    children: dict[str, list[str]] = {item_id: [] for item_id in ids}
    for item_id in ids:
        parent = _parent_for(item_id, ids)
        if parent:
            children[parent].append(item_id)
    omitted_raw = data.get("wumm_omitted_duplicates") or []
    omitted = tuple(
        str(item.get("source_id"))
        for item in omitted_raw
        if isinstance(item, dict) and item.get("source_id")
    )
    nodes: list[StandardNode] = []
    for raw in sorted(
        (item for item in raw_standards if isinstance(item, dict)),
        key=lambda item: str(item.get("id")),
    ):
        node_id = str(raw.get("id") or "")
        if not node_id:
            continue
        labels = _labels(raw)
        top_class = node_id.removeprefix("S_")[:1]
        parent = _parent_for(node_id, ids)
        nodes.append(
            StandardNode(
                id=node_id,
                name_ru=labels.get("ru") or labels.get("en") or node_id,
                name_en=labels.get("en") or labels.get("ru") or node_id,
                name_de=labels.get("de") or "",
                is_standard=not children.get(node_id),
                top_class=top_class,
                parent_id=parent,
                examples=_examples(raw),
                omitted_from_pack=node_id in omitted,
            )
        )
    return StandardsStructure(tuple(nodes), omitted)


def write_structure_snapshot(path: Path | None = None) -> dict[str, Any]:
    """Сформировать компактный JSON для аудита (без сетевых обращений)."""
    structure = load_standards_structure()
    payload = {
        "summary": structure.summary(),
        "standards": [
            {
                "id": node.id,
                "name_ru": node.name_ru,
                "name_en": node.name_en,
                "top_class": node.top_class,
                "parent_id": node.parent_id,
                "examples_count": len(node.examples),
                "omitted_from_pack": node.omitted_from_pack,
            }
            for node in structure.standards
        ],
        "groups": [
            {
                "id": node.id,
                "name_ru": node.name_ru,
                "name_en": node.name_en,
                "top_class": node.top_class,
                "parent_id": node.parent_id,
            }
            for node in structure.groups
        ],
    }
    if path is not None:
        Path(path).write_text(
            json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
    return payload


def situations_from_problem(
    classifications: Iterable[str], text: str = ""
) -> tuple[str, ...]:
    """Сопоставить категории задачи с ситуациями классических стандартов."""
    values = {str(item) for item in classifications}
    lowered = " ".join(str(text or "").casefold().split())
    situations: list[str] = []
    if "harmful_interaction" in values or any(
        word in lowered
        for word in ("устранить вред", "вредное воздействие", "шум", "вибрация", "загрязнение")
    ):
        situations.append("harmful_interaction")
    if "measurement" in values or "detection" in values or "defect_detection" in values or any(
        word in lowered
        for word in ("измерить", "определить", "обнаружить", "дефект", "направление")
    ):
        situations.append("measurement_detection")
    if "useful_interaction" in values or "insufficient_interaction" in values:
        situations.append("insufficient_interaction")
    if "component_reduction" in values:
        situations.append("insufficient_interaction")
    if "missing_function" in values or "unknown_method" in values or "physical_principle_search" in values:
        situations.append("missing_interaction")
    if "energy_reduction" in values or "transformation" in values or any(
        word in lowered for word in ("преобразовать", "фазовый переход", "ресурс")
    ):
        situations.append("transformation")
    if "performance_improvement" in values or "resource_use" in values:
        situations.append("resource_use")
    if not situations:
        situations.append("missing_interaction")
    return tuple(dict.fromkeys(situations))


def _situation_rank(node: StandardNode, situation: str, text_tokens: set[str]) -> tuple[int, int, str]:
    prefixes = _SITUATION_PREFIXES.get(situation, ("S_4", "S_5"))
    prefix_rank = 0
    for index, prefix in enumerate(prefixes):
        if node.id.startswith(prefix):
            prefix_rank = max(1, len(prefixes) - index)
            break
    label = f"{node.name_ru} {node.name_en} {' '.join(node.examples)}".casefold()
    keyword_hits = sum(1 for token in text_tokens if len(token) >= 4 and token in label)
    return (prefix_rank, keyword_hits, node.id)


def select_standards(
    situation: str,
    *,
    context_text: str = "",
    limit: int = 5,
    include_omitted: bool = False,
) -> tuple[StandardChoice, ...]:
    """Выбрать самостоятельные стандарты для ситуации (не классы/подразделы)."""
    if situation not in SITUATION_LABELS:
        raise ValueError(f"Неизвестная ситуация стандартов: {situation}")
    if limit < 1:
        return ()
    structure = load_standards_structure()
    tokens = {token.casefold() for token in _TOKEN_RE.findall(context_text) if len(token) >= 4}
    candidates = [
        node
        for node in structure.standards
        if include_omitted or not node.omitted_from_pack
    ]
    ordered = sorted(candidates, key=lambda node: _situation_rank(node, situation, tokens), reverse=True)
    result: list[StandardChoice] = []
    for node in ordered[:limit]:
        prefix_rank, keyword_hits, _ = _situation_rank(node, situation, tokens)
        reasons = [SITUATION_LABELS[situation]]
        if prefix_rank:
            reasons.append(f"ветвь {node.top_class}: {_TOP_CLASS_NAMES.get(node.top_class, '')}")
        if keyword_hits:
            reasons.append(f"совпадение слов контекста: {keyword_hits}")
        result.append(
            StandardChoice(
                standard_id=node.id,
                name=node.name_ru if node.name_ru else node.name_en,
                situation=situation,
                reason="; ".join(reasons),
                top_class=node.top_class,
                examples=node.examples,
            )
        )
    return tuple(result)


def select_for_problem(
    classifications: Iterable[str],
    *,
    context_text: str = "",
    limit_per_situation: int = 2,
    total_limit: int = 6,
) -> tuple[StandardChoice, ...]:
    situations = situations_from_problem(classifications, context_text)
    chosen: list[StandardChoice] = []
    seen: set[str] = set()
    for situation in situations:
        for choice in select_standards(
            situation, context_text=context_text, limit=limit_per_situation
        ):
            if choice.standard_id in seen:
                continue
            seen.add(choice.standard_id)
            chosen.append(choice)
            if len(chosen) >= total_limit:
                return tuple(chosen)
    return tuple(chosen)

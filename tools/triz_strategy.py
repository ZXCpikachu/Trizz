"""Предварительный отбор преобразований ТРИЗ на CPU, без загрузки модели."""

from __future__ import annotations

import ast
import re
from typing import Any

import triz_catalog as catalog

# Признаки физических взаимодействий. Это поисковые гипотезы, не факты задачи.
_FAMILIES = (
    (r"трени|трутся|истир|царап|износ|абразив", (24, 30, 3)),
    (r"шум|акустич|вибрац|резонанс|гул\b", (2, 24, 31)),
    (r"ж[её]ст[кч]|изгиб|прогиб|деформац|гну[тщ]", (17, 3, 14)),
    (r"перегрев|охлажд|теплоотвод|теплообмен", (3, 36, 35)),
    (r"засор|забива|налипа|залипа", (13, 19, 25)),
    (r"герметич|утечк|протечк", (30, 24, 15)),
    (r"доступ к|обслуживан|ремонтопригод", (1, 2, 15)),
    (r"выявить|обнаружить|измерить|определить направление", (23, 28, 26)),
)
_ACTION = {
    1: "Разделить объект на независимо работающие части.",
    2: "Отделить источник вредного воздействия или изолировать путь его передачи.",
    3: "Изменить свойство или геометрию только там, где возникает нагрузка или вред.",
    13: "Обратить направление действия или поменять роли объекта и среды.",
    14: "Заменить плоскую поверхность криволинейной.",
    15: "Сделать параметр регулируемым при смене условий.",
    17: "Перейти из плоскости в объём, перераспределить сечение по высоте.",
    19: "Перейти от постоянного воздействия к импульсам.",
    23: "Измерять результат действия и корректировать воздействие.",
    24: "Ввести промежуточный элемент между взаимодействующими объектами.",
    25: "Использовать ресурсы объекта для собственного обслуживания.",
    26: "Наблюдать копию или косвенный признак вместо самого объекта.",
    28: "Использовать физическое поле вместо механического контакта.",
    30: "Заменить объёмный элемент тонкой гибкой оболочкой.",
    31: "Использовать поры для изменения взаимодействия со средой.",
    35: "Изменить физическое состояние или свойство вещества.",
    36: "Использовать поглощение или выделение энергии при фазовом переходе.",
}


def permission_question(question: str, task: str) -> bool:
    """Повтор общего разрешения. Уточнения о свойствах и наличии сохраняются."""
    query = question.casefold().strip(" ?")
    for clause in re.split(r"[.!?;\n]", task.casefold()):
        match = re.fullmatch(
            r"([а-яё -]+) (?:разрешены|разрешена|разрешено|разрешён)", clause.strip()
        )
        if match and query in {
            f"можно ли использовать {match[1]}",
            f"разрешены ли {match[1]}",
            f"допустимы ли {match[1]}",
        }:
            return True
    return False


def matrix_pair(text: str) -> tuple[int, int] | None:
    """Распознаём только явно направленную пару полных параметров."""
    if not re.search(r"улучш|повыс|увелич|уменьш|сниз", text, re.IGNORECASE):
        return None
    parts = re.split(r"\b(?:ухудша\w*|при сохранении|сохранив|без ухудшения)\b", text.lower())
    if len(parts) != 2 or re.search(r"\bне\s+(?:улучш|повыс|увелич|уменьш|сниз)", parts[0]):
        return None
    tree = ast.parse(catalog.triz_context.SEED_PATH.read_text(encoding="utf-8-sig"))
    names = next(
        ast.literal_eval(n.value)
        for n in tree.body
        if isinstance(n, ast.Assign)
        and any(isinstance(t, ast.Name) and t.id == "PARAMETERS" for t in n.targets)
    )
    pair = []
    for part in parts:
        matches = [
            i
            for i, name in enumerate(names, 1)
            if re.search(r"\b" + re.escape(name.lower()) + r"\b", part)
        ]
        if len(matches) != 1:
            return None
        pair.append(matches[0])
    return (pair[0], pair[1]) if pair[0] != pair[1] else None


def matrix_cell(pair: tuple[int, int]) -> list[int] | None:
    key = f"{pair[0]},{pair[1]}"
    review = catalog._load_json(catalog.MATRIX_REVIEW_PATH)
    if key in review["empty"]:
        return []
    if key in review["revisions"]:
        values = review["revisions"][key]["verified"]
    else:
        values = catalog._load_json(catalog.MATRIX_AGREED_PATH).get(key)
        if values is None:
            values = catalog._load_json(catalog.MATRIX_CORROBORATED_PATH).get(key)
    if isinstance(values, list) and values and all(type(n) is int and 1 <= n <= 40 for n in values):
        return values
    return None


def stems(text: str) -> set[str]:
    return {
        word[:5]
        for word in re.findall(r"[а-яё]{5,}", text.casefold())
        if word[:5] not in {"снизи", "измен", "сохра", "увели", "опред", "умень"}
    }

def matches_purpose(task: str, card: dict[str, Any]) -> bool:
    words = stems(task)
    record = card.get("record") or {}
    return (len(words & stems(record.get("purpose", ""))) >= 2
            and bool(words & stems(" ".join(record.get("conditions", [])))))


def shortlist(
    task: str,
    analysis: dict[str, Any],
    ranked: list[dict[str, Any]],
    lookup: dict[str, dict[str, Any]],
    limit: int,
) -> list[dict[str, Any]]:
    """Сохранить прямые механизмы, заменить чужие предметные примеры приёмами."""
    # Текст служебных инструкций после уточнения не является условием задачи.
    task = task.partition("Уточнения пользователя:")[0].partition("Правки пользователя:")[0]
    analysis.pop("matrix_hint", None)
    pair = matrix_pair(task)
    cell = matrix_cell(pair) if pair else None
    numbers = list(cell or [])
    if pair:
        analysis["matrix_hint"] = {
            "improve": pair[0],
            "protect": pair[1],
            "verified_principles": cell,
        }
    for pattern, candidates in _FAMILIES:
        if re.search(pattern, task + " " + str(analysis.get("goal", "")), re.IGNORECASE):
            numbers.extend(candidates)
    if not numbers:
        return ranked[:limit]
    chosen: dict[str, dict[str, Any]] = {}

    def add(key: str) -> None:
        if key in lookup and len(chosen) < limit:
            chosen[key] = lookup[key]

    words = stems(task)
    # Способы, совпадающие по назначению и объекту, могут не попасть
    # в первые результаты поиска. Проверяем малый каталог механизмов на CPU.
    direct = [
        c for c in lookup.values() if c["kind"] == "mechanism"
        and matches_purpose(task, c)
    ]
    pool = sorted(direct, key=lambda c: not c["record"].get("clarification_priority"))
    for card in [*pool, *ranked] if limit > 1 else []:
        record = card.get("record", {})
        if card["kind"] in {"effect", "mechanism"}:
            purpose = str(record.get("purpose") or record.get("goal") or "")
            if words & stems(card["name"]) or len(words & stems(purpose)) >= 2:
                add(card["id"])
        elif (
            card["kind"] == "rule"
            and words & stems(record.get("object", ""))
            and words & stems(record.get("goal", ""))
        ):
            add(card["id"])
        if len(chosen) >= min(2, limit - 1):
            break
    for number in numbers:
        add(f"P-{number:02d}")
    if not chosen:
        return ranked[:limit]
    return list(chosen.values())


def principle_text(card: dict[str, Any]) -> str:
    number = card["record"]["number"]
    action = _ACTION.get(number, "Применить к объекту задачи: " + card["name"])
    return f"### ID: {card['id']} | приём №{number} «{card['name']}». {action}"

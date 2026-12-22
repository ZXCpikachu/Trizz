#!/usr/bin/env python3
"""Детерминированные локальные выдержки для пилота Qwen3-8B (только stdlib).

Скрипт читает открытые данные проекта:
  * src/triz_dss/infrastructure/data/workbook_knowledge.json;
  * src/triz_dss/infrastructure/data/effects.json;
  * локальный справочник 40 приёмов PRINCIPLES из
    src/triz_dss/infrastructure/seed.py (только через ast.literal_eval).

Записи отбираются по словам задачи без ручной подсказки ответа. Совпадение
является кандидатом, а не подтверждением применимости. Черновые оценки
(файлы с оценками черновиков) не читаются и не используются.
"""

from __future__ import annotations

import argparse
import ast
import json
import math
import re
import sys
from collections.abc import Iterable
from pathlib import Path
from typing import Any

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = PROJECT_ROOT / "src" / "triz_dss" / "infrastructure" / "data"
WORKBOOK_PATH = DATA_DIR / "workbook_knowledge.json"
EFFECTS_PATH = DATA_DIR / "effects.json"
SEED_PATH = PROJECT_ROOT / "src" / "triz_dss" / "infrastructure" / "seed.py"

CANDIDATE_NOTICE = (
    "Записи найдены по совпадению слов задачи и являются кандидатами, а не "
    "подтверждением применимости. Проверяй применимость, ограничения и отказ "
    "при нехватке данных; не выдумывай ID, названия и механизмы."
)

STOPWORDS = frozenset(
    """
    а без более бы был была были было быть в вам вас ведь весь во вот все все
    всего всей всех вы где да даже для до его ее её если есть еще ещё же за и
    из или им их к как какая какие какой кем когда кто ли лишь между меня мне
    мной может можно мой моя мы на над надо нам нас не него нее неё ней нет ни
    них но ну о об однако он она они оно от очень по под при про с сам сама
    само самой свое своё свои свой себе себя со так такая такие такой там тебе
    тебя тем то тоже той только том ты у уже хотя чего чей чем через что чтоб
    чтобы эта эти это этой этом этот я определить определять
    """.split()  # noqa: SIM905
)

# Общие глаголы задачи, которые не несут предметного смысла после стемминга.
STOPWORD_STEMS = frozenset({"определ"})

ENDINGS: tuple[str, ...] = tuple(
    sorted(
        {
            "иями", "ями", "ами", "ого", "его", "ому", "ему", "ыми", "ими",
            "ией", "иях", "иям", "ием", "ать", "ять", "ить", "еть", "уть",
            "ая", "яя", "ое", "ее", "ие", "ые", "ых", "их", "ую", "юю",
            "ей", "ой", "ый", "ий", "ем", "ом", "ам", "ям", "ах", "ях",
            "ов", "ев", "ть", "ти", "ся", "сь", "а", "я", "о", "е", "ы",
            "и", "у", "ю", "й", "ь",
        },
        key=len,
        reverse=True,
    )
)

TOKEN_RE = re.compile(r"[A-Za-zА-Яа-яЁё0-9]+")


def normalize_word(token: str) -> str:
    word = token.lower().replace("ё", "е")
    word = re.sub(r"[^a-zа-я0-9]+", "", word)
    if not word:
        return ""
    for ending in ENDINGS:
        if len(word) - len(ending) >= 3 and word.endswith(ending):
            return word[: -len(ending)]
    return word


def tokenize(text: str) -> list[str]:
    result: list[str] = []
    for raw in TOKEN_RE.findall(text):
        low = raw.lower()
        if low in STOPWORDS or len(low) < 3:
            continue
        stem = normalize_word(raw)
        if stem and stem not in STOPWORDS and stem not in STOPWORD_STEMS and len(stem) >= 3:
            result.append(stem)
    return result


def tokens_match(left: str, right: str) -> bool:
    if left == right:
        return True
    shortest = min(len(left), len(right))
    if shortest < 3:
        return False
    if left.startswith(right) or right.startswith(left):
        return True
    return shortest >= 5 and left[:5] == right[:5]


def query_terms(query: str) -> list[str]:
    seen: set[str] = set()
    terms: list[str] = []
    for stem in tokenize(query):
        if stem not in seen:
            seen.add(stem)
            terms.append(stem)
    return terms


def _load_json(path: Path) -> Any:
    with path.open("r", encoding="utf-8") as handle:
        return json.load(handle)


def load_principles(seed_path: Path = SEED_PATH) -> tuple[str, ...]:
    source = seed_path.read_text(encoding="utf-8")
    tree = ast.parse(source)
    for node in ast.walk(tree):
        if not isinstance(node, ast.Assign):
            continue
        if not any(isinstance(t, ast.Name) and t.id == "PRINCIPLES" for t in node.targets):
            continue
        value = ast.literal_eval(node.value)
        if not isinstance(value, (tuple, list)) or len(value) != 40:
            raise ValueError(f"PRINCIPLES in {seed_path} must contain 40 names")
        names = tuple(value)
        if not all(isinstance(item, str) and item.strip() for item in names):
            raise ValueError(f"PRINCIPLES in {seed_path} must contain non-empty strings")
        return names
    raise ValueError(f"PRINCIPLES not found in {seed_path}")


def load_knowledge() -> dict[str, Any]:
    workbook = _load_json(WORKBOOK_PATH)
    effects = _load_json(EFFECTS_PATH)
    rules = workbook.get("rules")
    cards = effects.get("cards")
    if not isinstance(rules, list) or not isinstance(cards, list):
        raise TypeError("Unexpected structure of local knowledge JSON files")
    principles = load_principles()
    return {
        "rules": rules,
        "effects": cards,
        "effects_version": effects.get("version", ""),
        "principles": principles,
    }


def _text_tokens(value: Any) -> list[str]:
    if value is None:
        return []
    if isinstance(value, (list, tuple)):
        return tokenize(" ".join(str(item) for item in value))
    if isinstance(value, dict):
        return tokenize(" ".join(str(item) for item in value.values()))
    return tokenize(str(value))


def _term_in_fields(term: str, fields: Iterable[tuple[list[str], int]]) -> bool:
    for field_tokens, _weight in fields:
        if any(tokens_match(term, token) for token in field_tokens):
            return True
    return False


def _inverse_document_frequency(
    terms: list[str],
    all_fields: list[list[tuple[list[str], int]]],
) -> dict[str, float]:
    total = len(all_fields)
    result: dict[str, float] = {}
    for term in terms:
        document_frequency = sum(1 for fields in all_fields if _term_in_fields(term, fields))
        result[term] = math.log((total + 1) / (document_frequency + 1)) + 1.0
    return result


def _score_fields(
    terms: list[str],
    idf: dict[str, float],
    fields: list[tuple[list[str], int]],
) -> tuple[float, list[str]]:
    score = 0.0
    matched: list[str] = []
    for field_tokens, weight in fields:
        if not field_tokens:
            continue
        for term in terms:
            if any(tokens_match(term, token) for token in field_tokens):
                score += weight * idf[term]
                if term not in matched:
                    matched.append(term)
    return round(score, 3), matched


def _principle_label(number: int, principles: tuple[str, ...]) -> tuple[str | None, str | None]:
    if isinstance(number, int) and 1 <= number <= len(principles):
        return f"P-{number:02d}", principles[number - 1]
    return None, None


def select_candidates(
    knowledge: dict[str, Any],
    query: str,
    max_rules: int = 5,
    max_effects: int = 5,
    max_principles: int = 3,
) -> dict[str, Any]:
    terms = query_terms(query)
    principles: tuple[str, ...] = knowledge["principles"]

    prepared_rules: list[dict[str, Any]] = []
    for rule in knowledge["rules"]:
        number = rule.get("principle")
        principle_id, principle_name = _principle_label(number, principles)
        fields = [
            (_text_tokens(rule.get("object")), 4),
            (_text_tokens(rule.get("goal")), 4),
            (_text_tokens(rule.get("idea")), 4),
            (_text_tokens(principle_name), 3),
            (_text_tokens(rule.get("rationale")), 3),
            (_text_tokens(rule.get("question")), 2),
            (_text_tokens(rule.get("risks")), 1),
        ]
        prepared_rules.append(
            {
                "rule": rule,
                "number": number,
                "principle_id": principle_id,
                "principle_name": principle_name,
                "fields": fields,
            }
        )
    rule_idf = _inverse_document_frequency(terms, [item["fields"] for item in prepared_rules])
    rules_ranked: list[dict[str, Any]] = []
    for item in prepared_rules:
        score, matched = _score_fields(terms, rule_idf, item["fields"])
        if score < 2.0 or not matched:
            continue
        rule = item["rule"]
        rules_ranked.append(
            {
                "kind": "rule",
                "id": str(rule.get("id", "")),
                "score": score,
                "matched_terms": matched,
                "principle": item["number"],
                "principle_id": item["principle_id"],
                "principle_name": item["principle_name"],
                "record": rule,
            }
        )
    rules_ranked.sort(key=lambda item: (-item["score"], item["id"]))
    rules_selected = rules_ranked[: max(0, max_rules)]

    prepared_effects: list[dict[str, Any]] = []
    for card in knowledge["effects"]:
        original = card.get("original") if isinstance(card.get("original"), dict) else {}
        original_text = " ".join(
            str(original.get(key, ""))
            for key in ("name", "description", "example", "conditions", "limits", "sideEffects")
        )
        fields = [
            (_text_tokens(card.get("name")), 4),
            (_text_tokens(card.get("goal")), 4),
            (_text_tokens(card.get("summary")), 4),
            (_text_tokens(card.get("question")), 2),
            (_text_tokens(card.get("functions")), 1),
            (_text_tokens(original_text), 1),
        ]
        prepared_effects.append({"card": card, "fields": fields})
    effect_idf = _inverse_document_frequency(
        terms, [item["fields"] for item in prepared_effects]
    )
    effects_ranked: list[dict[str, Any]] = []
    for item in prepared_effects:
        score, matched = _score_fields(terms, effect_idf, item["fields"])
        if score < 2.0 or not matched:
            continue
        card = item["card"]
        effects_ranked.append(
            {
                "kind": "effect",
                "id": str(card.get("id", "")),
                "score": score,
                "matched_terms": matched,
                "record": card,
            }
        )
    effects_ranked.sort(key=lambda item: (-item["score"], item["id"]))
    effects_selected = effects_ranked[: max(0, max_effects)]

    principles_ranked: list[dict[str, Any]] = []
    for index, name in enumerate(principles, start=1):
        name_tokens = _text_tokens(name)
        matched = [term for term in terms if any(tokens_match(term, token) for token in name_tokens)]
        if not matched:
            continue
        principles_ranked.append(
            {
                "kind": "principle",
                "id": f"P-{index:02d}",
                "number": index,
                "name": name,
                "score": 4 * len(matched),
                "matched_terms": matched,
            }
        )
    principles_ranked.sort(key=lambda item: (-item["score"], item["id"]))
    principles_selected = principles_ranked[: max(0, max_principles)]

    return {
        "query": query,
        "query_terms": terms,
        "notice": CANDIDATE_NOTICE,
        "rules": rules_selected,
        "effects": effects_selected,
        "principles": principles_selected,
        "total_rule_matches": len(rules_ranked),
        "total_effect_matches": len(effects_ranked),
        "total_principle_matches": len(principles_ranked),
    }


def _clean(value: Any) -> str:
    return " ".join(str(value or "").split())


def render_text(selection: dict[str, Any]) -> str:
    lines: list[str] = []
    lines.append("# Локальные выдержки: кандидаты по словам задачи")
    lines.append("")
    lines.append(f"Запрос: «{_clean(selection['query'])}»")
    lines.append(f"Слова задачи для поиска: {', '.join(selection['query_terms']) or 'нет'}")
    lines.append("")
    lines.append(f"Внимание: {CANDIDATE_NOTICE}")
    lines.append(
        "Запись считается кандидатом только по лексическому совпадению; она не "
        "подтверждает применимость и не является готовым решением."
    )
    lines.append("")

    rules = selection["rules"]
    lines.append(f"## Правила (workbook_knowledge.json): кандидатов {len(rules)}")
    if not rules:
        lines.append(
            "Кандидатов по словам задачи не найдено. Недостаточно данных для "
            "вывода: требуется отказ или уточняющие вопросы."
        )
    for item in rules:
        record = item["record"]
        lines.append("")
        title_object = _clean(record.get("object"))
        title_goal = _clean(record.get("goal"))
        lines.append(f"### {item['id']} — {title_object} — {title_goal}")
        lines.append(f"- ID: {item['id']}")
        if item.get("principle_id"):
            lines.append(
                f"- Приём: {item['principle']} «{item['principle_name']}» "
                f"(ID справочника приёмов: {item['principle_id']})"
            )
        lines.append(f"- Область: {_clean(record.get('domain'))}")
        lines.append(f"- Идея: {_clean(record.get('idea'))}")
        lines.append(f"- Обоснование: {_clean(record.get('rationale'))}")
        lines.append(f"- Вопрос применимости: {_clean(record.get('question'))}")
        lines.append(f"- Ограничения (риски): {_clean(record.get('risks'))}")
        lines.append(
            f"- Метрика и критерий: {_clean(record.get('metric'))}; "
            f"{_clean(record.get('criterion'))}"
        )
        lines.append(f"- Шаги: {_clean(record.get('steps'))}")
        lines.append(
            f"- Связанные факты: scenario_fact={_clean(record.get('scenario_fact'))}, "
            f"condition_fact={_clean(record.get('condition_fact'))}"
        )
        lines.append(f"- Совпадение по словам: {', '.join(item['matched_terms'])}")
        lines.append(f"- Источник: src/triz_dss/infrastructure/data/workbook_knowledge.json#{item['id']}")

    effects = selection["effects"]
    lines.append("")
    lines.append(f"## Эффекты (effects.json): кандидатов {len(effects)}")
    if not effects:
        lines.append(
            "Кандидатов по словам задачи не найдено. Недостаточно данных для "
            "вывода: требуется отказ или уточняющие вопросы."
        )
    for item in effects:
        card = item["record"]
        original = card.get("original") if isinstance(card.get("original"), dict) else {}
        lines.append("")
        lines.append(f"### {card.get('id')} — {_clean(card.get('name'))} — {_clean(card.get('goal'))}")
        lines.append(f"- ID: {card.get('id')}")
        lines.append(
            f"- Область: {_clean(card.get('domain')) or 'не указана'}; "
            f"статус: {_clean(card.get('status')) or 'не указан'}"
        )
        lines.append(f"- Краткое описание: {_clean(card.get('summary'))}")
        lines.append(f"- Вопрос применимости: {_clean(card.get('question'))}")
        functions = card.get("functions") if isinstance(card.get("functions"), list) else []
        lines.append(f"- Функции: {', '.join(str(value) for value in functions) or 'не указаны'}")
        original_name = _clean(original.get("name"))
        original_description = _clean(original.get("description"))
        original_example = _clean(original.get("example"))
        if original_name or original_description or original_example:
            lines.append(
                f"- Оригинал: {original_name}. {original_description}"
                + (f" Пример: {original_example}." if original_example else "")
            )
        original_conditions = _clean(original.get("conditions"))
        original_limits = _clean(original.get("limits"))
        original_side = _clean(original.get("sideEffects"))
        lines.append(
            "- Условия и ограничения оригинала: "
            + "; ".join(
                part
                for part in (
                    f"условия: {original_conditions}" if original_conditions else "",
                    f"ограничения: {original_limits}" if original_limits else "",
                    f"побочные эффекты: {original_side}" if original_side else "",
                )
                if part
            )
            if (original_conditions or original_limits or original_side)
            else "- Условия и ограничения оригинала: не указаны"
        )
        lines.append(f"- Совпадение по словам: {', '.join(item['matched_terms'])}")
        lines.append(f"- Источник: src/triz_dss/infrastructure/data/effects.json#{card.get('id')}")

    matched_principles = selection["principles"]
    lines.append("")
    lines.append(
        f"## Справочник приёмов (seed.py PRINCIPLES): отдельных кандидатов {len(matched_principles)}"
    )
    if not matched_principles:
        lines.append(
            "Отдельных совпадений по названиям приёмов нет; точные названия приёмов "
            "указаны в карточках правил выше по номеру principle из локального справочника."
        )
    for item in matched_principles:
        lines.append("")
        lines.append(f"### {item['id']} — {item['name']}")
        lines.append(f"- ID: {item['id']}; номер приёма: {item['number']}; название: {item['name']}")
        lines.append(f"- Совпадение по словам: {', '.join(item['matched_terms'])}")
        lines.append("- Источник: src/triz_dss/infrastructure/seed.py (PRINCIPLES)")

    lines.append("")
    lines.append(
        "Если среди кандидатов нет подходящей записи или не хватает данных о трубе, "
        "среде и доступе к ней, укажи это прямо и откажись от вывода или рекомендуй "
        "проверку с уточняющими вопросами. Не придумывай записи, ID и механизмы."
    )
    return "\n".join(lines) + "\n"


def _context_contains(context_text: str, record_id: str) -> bool:
    pattern = r"(?<![\w-])" + re.escape(record_id) + r"(?![\w-])"
    return re.search(pattern, context_text) is not None


def check_answer(
    answer_path: Path,
    context_path: Path | None,
    knowledge: dict[str, Any],
) -> dict[str, Any]:
    text = answer_path.read_text(encoding="utf-8")
    context_text = context_path.read_text(encoding="utf-8") if context_path else ""
    rules_by_id = {str(rule.get("id")): rule for rule in knowledge["rules"]}
    effects_by_id = {str(card.get("id")): card for card in knowledge["effects"]}
    principles: tuple[str, ...] = knowledge["principles"]

    rule_tokens = sorted(set(re.findall(r"\bR-\d{3,}\b", text)))
    unknown_rule_tokens = [token for token in rule_tokens if token not in rules_by_id]
    rule_refs: list[dict[str, Any]] = []
    for rule_id in rule_tokens:
        if rule_id not in rules_by_id:
            continue
        rule = rules_by_id[rule_id]
        number = rule.get("principle")
        principle_id, principle_name = _principle_label(number, principles)
        rule_refs.append(
            {
                "id": rule_id,
                "exists_in_base": True,
                "in_context": _context_contains(context_text, rule_id) if context_path else None,
                "principle": number,
                "principle_id": principle_id,
                "principle_name": principle_name,
                "principle_name_in_answer": bool(principle_name and principle_name.lower() in text.lower()),
            }
        )

    known_effect_tokens = sorted(
        effect_id
        for effect_id in effects_by_id
        if re.search(r"(?<![\w-])" + re.escape(effect_id) + r"(?![\w-])", text, re.IGNORECASE)
    )
    effect_refs = [
        {
            "id": effect_id,
            "exists_in_base": True,
            "in_context": _context_contains(context_text, effect_id) if context_path else None,
            "name": _clean(effects_by_id[effect_id].get("name")),
            "name_in_answer": bool(
                _clean(effects_by_id[effect_id].get("name")).lower() in text.lower()
            ),
        }
        for effect_id in known_effect_tokens
    ]

    principle_numbers: set[int] = set()
    for match in re.finditer(r"\bP-?(\d{1,2})\b", text):
        principle_numbers.add(int(match.group(1)))
    for match in re.finditer(r"(?i)\b(?:при[её]м|принцип)[а-яё]*\s*(?:№\s*)?(\d{1,2})\b", text):
        principle_numbers.add(int(match.group(1)))
    principle_refs: list[dict[str, Any]] = []
    unknown_principle_numbers: list[int] = []
    for number in sorted(principle_numbers):
        if 1 <= number <= len(principles):
            pid = f"P-{number:02d}"
            name = principles[number - 1]
            principle_refs.append(
                {
                    "id": pid,
                    "number": number,
                    "exists_in_base": True,
                    "name": name,
                    "in_context": (
                        _context_contains(context_text, pid)
                        or _context_contains(context_text, name)
                    )
                    if context_path
                    else None,
                    "name_in_answer": name.lower() in text.lower(),
                }
            )
        else:
            unknown_principle_numbers.append(number)

    explicit_id_tokens = sorted(
        set(
            re.findall(
                r"(?i)\bID\s*[:—–=-]\s*([A-Za-zА-Яа-яЁё0-9][A-Za-zА-Яа-яЁё0-9_-]*)",
                text,
            )
        )
    )
    known_explicit: set[str] = set(rules_by_id) | set(effects_by_id)
    known_explicit |= {f"P-{index:02d}" for index in range(1, len(principles) + 1)}
    unknown_explicit_ids = sorted(
        token
        for token in explicit_id_tokens
        if token not in known_explicit
        and not re.fullmatch(r"P-?\d{1,2}", token)
        and not (token.startswith("R-") and token in rules_by_id)
    )
    unknown_ids = sorted(set(unknown_rule_tokens) | set(unknown_explicit_ids))
    unknown_ids.extend(f"P-{number:02d}" for number in unknown_principle_numbers)

    hyphenated_latin = sorted(
        set(re.findall(r"\b[a-z][a-z0-9]*(?:-[a-z0-9]+)+\b", text))
    )
    unrecognized_latin_slugs = [
        token for token in hyphenated_latin if token.lower() not in effects_by_id
    ]

    not_in_context: list[str] = []
    if context_path:
        for ref in rule_refs + effect_refs + principle_refs:
            if ref.get("in_context") is False:
                not_in_context.append(str(ref["id"]))
        not_in_context.extend(unknown_ids)

    return {
        "answer_file": str(answer_path),
        "context_file": str(context_path) if context_path else None,
        "rule_refs": rule_refs,
        "effect_refs": effect_refs,
        "principle_refs": principle_refs,
        "unknown_ids": sorted(set(unknown_ids)),
        "unrecognized_latin_slugs": unrecognized_latin_slugs,
        "references_not_in_context": sorted(set(not_in_context)),
        "all_base_ids_valid": not unknown_ids,
        "all_references_in_context": (not not_in_context) if context_path else None,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Локальные выдержки-кандидаты для пилота Qwen3-8B (stdlib)"
    )
    parser.add_argument("words", nargs="*", help="Текст задачи (если не задан --query)")
    parser.add_argument("--query", default=None, help="Текст задачи одной строкой")
    parser.add_argument("--max-rules", type=int, default=5)
    parser.add_argument("--max-effects", type=int, default=5)
    parser.add_argument("--max-principles", type=int, default=3)
    parser.add_argument("--json", action="store_true", help="Вывести выбранные записи как JSON")
    parser.add_argument("--check-answer", default=None, help="Проверить ссылки в файле ответа")
    parser.add_argument("--context", default=None, help="Файл выдержек для проверки ссылок")
    args = parser.parse_args(argv)

    knowledge = load_knowledge()

    if args.check_answer:
        answer_path = Path(args.check_answer)
        if not answer_path.is_file():
            print(f"Answer file not found: {answer_path}", file=sys.stderr)
            return 2
        context_path = Path(args.context) if args.context else None
        if context_path is not None and not context_path.is_file():
            print(f"Context file not found: {context_path}", file=sys.stderr)
            return 2
        report = check_answer(answer_path, context_path, knowledge)
        print(json.dumps(report, ensure_ascii=False, indent=2))
        return 0

    query = args.query if args.query is not None else " ".join(args.words)
    query = query.strip()
    if not query:
        print("Query is empty. Pass task text as positional words or --query.", file=sys.stderr)
        return 2
    selection = select_candidates(
        knowledge,
        query,
        max_rules=args.max_rules,
        max_effects=args.max_effects,
        max_principles=args.max_principles,
    )
    if args.json:
        print(json.dumps(selection, ensure_ascii=False, indent=2))
    else:
        print(render_text(selection), end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

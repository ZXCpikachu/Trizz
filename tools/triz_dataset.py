#!/usr/bin/env python3
"""Подготовка локального smoke-датасета ТРИЗ (только stdlib).

Читает локальные правила через tools/triz_context.py (workbook_knowledge.json и
справочник 40 приёмов PRINCIPLES из seed.py) и формирует JSONL с полем messages:

  * system  — краткая инструкция отвечать номером и точным названием приёма;
  * user    — только факты и условие применимости правила (область, объект, цель,
              условие, ID фактов, ID карточки правила и путь к источнику);
  * assistant — номер и точное название приёма, ID приёма, ID правила и источник.

Поля principle, idea, rationale, benefit, steps, metric, criterion, risks в
вопрос не попадают: они либо содержат прямой ответ, либо не являются фактами
условия. Файлы черновых оценок (draft_scores) не читаются и не используются.
Правило про трубопровод (тестовая задача про трубу) исключается из обучения и
оценки. Дедупликация и разбиение train/eval детерминированы; группы задач не
разрываются между train и eval.
"""

from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import re
import sys
from pathlib import Path
from typing import Any

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_OUT_DIR = PROJECT_ROOT / ".local-ai" / "train" / "dataset"
WORKBOOK_REL = "src/triz_dss/infrastructure/data/workbook_knowledge.json"
SEED_REL = "src/triz_dss/infrastructure/seed.py"
DATASET_VERSION = "2026.12.1"
DATASET_FORMAT = "messages-jsonl-v1"
EVAL_SPLIT_POLICY = "task_group_hash_v1"
# Явное версионируемое исключение контрольного кейса, а не запрет по слову «труба».
EXPLICIT_RULE_EXCLUSIONS: dict[str, str] = {
    "R-067": "independent_test_task_control",
}

SYSTEM_PROMPT = (
    "Ты — помощник по ТРИЗ. По фактам и условию задачи определи номер и точное "
    "название одного из 40 приёмов ТРИЗ из локального справочника. Ответь кратко "
    "в формате: «Приём N — «Точное название» (P-NN). Источник: R-xxx, "
    f"{WORKBOOK_REL}.» Не выдумывай номер, название и ID."
)

# Поля правила, которые разрешено использовать в сообщении пользователя.
PROMPT_FIELDS: tuple[str, ...] = (
    "domain",
    "object",
    "goal",
    "question",
    "scenario_fact",
    "condition_fact",
    "id",
)
# Поля правила, которые нельзя показывать модели до ответа.
ANSWER_OR_SOLUTION_FIELDS: tuple[str, ...] = (
    "principle",
    "idea",
    "rationale",
    "benefit",
    "steps",
    "risks",
    "metric",
    "criterion",
)

# Совместимость имени: регулярное выражение больше не используется для исключения
# задач. Оставлено пустым, чтобы старые импорты не падали.
PIPE_TASK_RE = re.compile(r"(?!x)x")

_TRIZ_CONTEXT: Any = None


def _load_triz_context() -> Any:
    global _TRIZ_CONTEXT
    if _TRIZ_CONTEXT is None:
        path = Path(__file__).resolve().with_name("triz_context.py")
        spec = importlib.util.spec_from_file_location("triz_context_for_dataset", path)
        if spec is None or spec.loader is None:
            raise ImportError(f"Cannot load triz_context from {path}")
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        _TRIZ_CONTEXT = module
    return _TRIZ_CONTEXT


def _clean(value: Any) -> str:
    return " ".join(str(value or "").split())


def _norm_key(text: str) -> str:
    return " ".join(text.casefold().split())


def task_group_key(rule: dict[str, Any]) -> str:
    return _norm_key(_clean(rule.get("object")) + " | " + _clean(rule.get("goal")))


def semantic_prompt_key(rule: dict[str, Any]) -> str:
    """Смысловой ключ условия без ID правила, фактов и пути источника."""
    lines = []
    for line in format_user_prompt(rule).splitlines():
        if line.startswith(("Карточка правила:", "Источник:")):
            continue
        line = re.sub(r"\b[GF]-\d{3}\b", "", line)
        lines.append(re.sub(r"[^\w]+", " ", line.casefold().replace("ё", "е")).strip())
    return " | ".join(" ".join(line.split()) for line in lines if line)


def format_user_prompt(rule: dict[str, Any]) -> str:
    """Собрать вопрос только из фактов и условий правила (без ответа)."""
    rule_id = _clean(rule.get("id"))
    lines = [
        "Определи номер и точное название приёма ТРИЗ по фактам и условию задачи.",
        f"Область: {_clean(rule.get('domain'))}",
        f"Объект: {_clean(rule.get('object'))}",
        f"Цель: {_clean(rule.get('goal'))}",
        (
            f"Условие применимости (факт {_clean(rule.get('condition_fact'))}): "
            f"{_clean(rule.get('question'))}"
        ),
        f"Факт задачи: {_clean(rule.get('scenario_fact'))}",
        f"Карточка правила: {rule_id}",
        f"Источник: {WORKBOOK_REL}",
    ]
    return "\n".join(lines)


def format_answer(number: int, name: str, rule_id: str) -> str:
    return (
        f"Приём {number} — «{name}» (P-{number:02d}). "
        f"Источник: {rule_id}, {WORKBOOK_REL}."
    )


def find_answer_leakage(prompt: str, number: int, name: str) -> str | None:
    """Вернуть причину утечки прямого ответа в вопрос или None."""
    if name and name.casefold() in prompt.casefold():
        return "principle_name"
    if re.search(rf"(?<![0-9A-Za-zА-Яа-яЁё])P-?0*{number}(?![0-9])", prompt, re.IGNORECASE):
        return "principle_id"
    if re.search(rf"(?i)при[её]м[а-яё]*\s*(?:№\s*)?0*{number}\b", prompt):
        return "principle_number"
    if re.search(rf"(?i)принцип[а-яё]*\s*(?:№\s*)?0*{number}\b", prompt):
        return "principle_number"
    return None


def build_examples(
    knowledge: dict[str, Any],
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Построить примеры без разбиения на train/eval."""
    rules = knowledge.get("rules")
    principles = knowledge.get("principles")
    if not isinstance(rules, list) or not isinstance(principles, tuple) or len(principles) != 40:
        raise ValueError("Unexpected knowledge structure: need rules and 40 principles")

    examples: list[dict[str, Any]] = []
    excluded_pipe: list[str] = []
    excluded_leakage: list[dict[str, str]] = []
    excluded_invalid: list[str] = []
    duplicates_removed: list[str] = []
    seen_messages: dict[str, str] = {}
    semantic_seen: dict[str, str] = {}
    semantic_duplicates: list[str] = []

    for rule in sorted(rules, key=lambda item: _clean(item.get("id"))):
        if not isinstance(rule, dict):
            continue
        rule_id = _clean(rule.get("id"))
        number = rule.get("principle")
        required = ("id", "domain", "object", "goal", "question", "scenario_fact", "condition_fact")
        if (
            not rule_id
            or not isinstance(number, int)
            or not 1 <= number <= len(principles)
            or any(not _clean(rule.get(field)) for field in required)
        ):
            excluded_invalid.append(rule_id or "<no-id>")
            continue

        task_text = _clean(rule.get("object")) + " " + _clean(rule.get("goal"))
        if rule_id in EXPLICIT_RULE_EXCLUSIONS or PIPE_TASK_RE.search(task_text):
            excluded_pipe.append(rule_id)
            continue

        name = principles[number - 1]
        user_prompt = format_user_prompt(rule)
        answer = format_answer(number, name, rule_id)
        leak = find_answer_leakage(user_prompt, number, name)
        if leak is not None:
            excluded_leakage.append({"id": rule_id, "reason": leak})
            continue

        messages = [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": user_prompt},
            {"role": "assistant", "content": answer},
        ]
        dedupe_key = "\n".join(
            f"{message['role']}:{_norm_key(message['content'])}" for message in messages
        )
        if dedupe_key in seen_messages:
            duplicates_removed.append(rule_id)
            continue
        seen_messages[dedupe_key] = rule_id
        semantic_key = f"{semantic_prompt_key(rule)} | answer:P-{number:02d}"
        if semantic_key in semantic_seen:
            duplicates_removed.append(rule_id)
            semantic_duplicates.append(rule_id)
            continue
        semantic_seen[semantic_key] = rule_id

        examples.append(
            {
                "id": rule_id,
                "rule_id": rule_id,
                "task_group": task_group_key(rule),
                "source": f"{WORKBOOK_REL}#{rule_id}",
                "expected": {
                    "principle_number": number,
                    "principle_name": name,
                    "principle_id": f"P-{number:02d}",
                    "rule_id": rule_id,
                },
                "messages": messages,
            }
        )

    stats = {
        "rules_total": len(rules),
        "examples": len(examples),
        "excluded_pipe_ids": sorted(excluded_pipe),
        "excluded_explicit_ids": sorted(excluded_pipe),
        "exclusion_policy": {
            "explicit_rule_ids": dict(EXPLICIT_RULE_EXCLUSIONS),
            "regex_exclusion_used": False,
            "user_knowledge_included": False,
            "draft_scores_used": False,
        },
        "excluded_leakage": sorted(excluded_leakage, key=lambda item: item["id"]),
        "excluded_invalid_ids": sorted(excluded_invalid),
        "duplicates_removed_ids": sorted(duplicates_removed),
        "semantic_duplicates_removed_ids": sorted(semantic_duplicates),
    }
    return examples, stats


def build_auxiliary_examples(
    catalog: list[dict[str, Any]] | None = None,
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Дополнительные категории примеров из проверенных карточек (не пользовательских)."""
    if catalog is None:
        src = str(PROJECT_ROOT / "src")
        if src not in sys.path:
            sys.path.insert(0, src)
        from triz_dss.infrastructure import knowledge_catalog

        catalog = knowledge_catalog.build_static_cards(include_bundled_packs=True)
    allowed_statuses = {"reviewed", "verified", "curated_public", "source_checked"}
    by_id = {str(card["id"]): card for card in catalog}
    records: list[dict[str, Any]] = []
    counts = {"function_recognition": 0, "effect_matching": 0, "applicability_conditions": 0}
    seen_messages: set[str] = set()

    def add(category: str, card: dict[str, Any], user: str, answer: str, expected: dict[str, Any]) -> None:
        messages = [
            {"role": "system", "content": (
                "Ты — инженерный помощник TRIZ. Используй только переданные сведения "
                "каталога, отвечай кратким JSON без выдуманных фактов."
            )},
            {"role": "user", "content": user},
            {"role": "assistant", "content": answer},
        ]
        key = "\n".join(
            f"{m['role']}:{_norm_key(m['content'])}" for m in messages
        )
        if key in seen_messages:
            return
        seen_messages.add(key)
        record_id = f"AUX-{category.upper()}-{card['id']}"
        records.append(
            {
                "id": record_id,
                "rule_id": record_id,
                "category": category,
                "task_group": f"aux|{category}|{card['id']}",
                "source": str(card.get("source") or ""),
                "expected": expected,
                "messages": messages,
            }
        )
        counts[category] = counts.get(category, 0) + 1

    for card in catalog:
        if str(card.get("status") or "") not in allowed_statuses:
            continue
        # Справочные снимки без условий/шагов не используются для обучения
        # вспомогательных категорий: только полные проверенные карточки.
        if card.get("reference_only"):
            continue
        kind = str(card.get("kind") or "")
        if kind not in {"effect", "method", "mechanism"}:
            continue
        record = card.get("record") if isinstance(card.get("record"), dict) else {}
        function_keys = [str(key) for key in card.get("function_keys", [])]
        if function_keys:
            from triz_dss.infrastructure import engineering_functions

            labels = [engineering_functions.function_label(key) for key in function_keys]
            answer = json.dumps(
                {"functions": [{"key": k, "label": l} for k, l in zip(function_keys, labels, strict=True)]},
                ensure_ascii=False, sort_keys=True,
            )
            user = (
                "Определи нормализованные инженерные функции по описанию карточки.\n"
                f"Название: {card.get('name')}\nОписание: {card.get('summary')}\n"
                "Верни JSON вида {\"functions\":[{\"key\":\"...\",\"label\":\"...\"}]}."
            )
            add("function_recognition", card, user, answer,
                {"function_keys": function_keys})

        if kind == "method":
            conditions = [str(item) for item in record.get("conditions", []) if str(item).strip()]
            contraindications = [
                str(item) for item in record.get("contraindications", []) if str(item).strip()
            ]
            if conditions or contraindications:
                answer = json.dumps(
                    {"conditions": conditions, "contraindications": contraindications},
                    ensure_ascii=False, sort_keys=True,
                )
                user = (
                    "Перечисли условия применимости и противопоказания метода строго по каталогу.\n"
                    f"Метод: {card.get('name')}\nНазначение: {card.get('summary')}\n"
                    "Верни JSON с ключами conditions и contraindications."
                )
                add("applicability_conditions", card, user, answer,
                    {"conditions": conditions, "contraindications": contraindications})
            for link in record.get("links", []) or []:
                if not isinstance(link, dict) or link.get("relation") not in {"uses_effect", "related_effect"}:
                    continue
                target = by_id.get(str(link.get("to")))
                if target is None or target.get("kind") != "effect":
                    continue
                if str(target.get("status") or "") not in allowed_statuses:
                    continue
                effect_id_ok = str(target.get("id") or "")
                if not effect_id_ok:
                    continue
                effect_name = str(target.get("name") or "")
                if not effect_name or effect_name.casefold() in str(card.get("summary") or "").casefold():
                    continue
                answer = json.dumps(
                    {"effect_id": effect_id_ok, "effect_name": effect_name},
                    ensure_ascii=False, sort_keys=True,
                )
                user = (
                    "Какой физический эффект указан в проверенной связи метода?\n"
                    f"Метод: {card.get('name')}\nНазначение: {card.get('summary')}\n"
                    "Верни JSON с effect_id и effect_name."
                )
                add("effect_matching", card, user, answer,
                    {"effect_id": effect_id_ok, "effect_name": effect_name})
    return records, {"counts": counts, "included": bool(records)}


def split_by_task(
    records: list[dict[str, Any]],
    eval_ratio: float = 0.2,
    seed: int = 42,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Детерминированно разбить записи по группам задач (без разрыва групп)."""
    if not 0.0 <= eval_ratio < 1.0:
        raise ValueError("eval_ratio must be in [0, 1)")
    groups: dict[str, list[dict[str, Any]]] = {}
    for record in records:
        groups.setdefault(str(record["task_group"]), []).append(record)
    group_keys = sorted(
        groups,
        key=lambda key: (
            hashlib.sha256(f"{seed}:{key}".encode()).hexdigest(),
            key,
        ),
    )
    if eval_ratio == 0.0 or len(group_keys) < 2:
        eval_count = 0
    else:
        eval_count = max(1, round(len(group_keys) * eval_ratio))
        eval_count = min(eval_count, len(group_keys) - 1)
    eval_groups = set(group_keys[:eval_count])
    train = [record for record in records if record["task_group"] not in eval_groups]
    evaluation = [record for record in records if record["task_group"] in eval_groups]
    return train, evaluation


def build_dataset(
    knowledge: dict[str, Any] | None = None,
    eval_ratio: float = 0.2,
    seed: int = 42,
    *,
    include_auxiliary: bool = False,
    catalog: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    if knowledge is None:
        knowledge = _load_triz_context().load_knowledge()
    examples, base_stats = build_examples(knowledge)
    auxiliary_stats: dict[str, Any] = {"enabled": bool(include_auxiliary), "included": False, "counts": {}}
    if include_auxiliary:
        auxiliary, auxiliary_stats = build_auxiliary_examples(catalog)
        auxiliary_stats = {"enabled": True, **auxiliary_stats}
        examples = [*examples, *auxiliary]
    train, evaluation = split_by_task(examples, eval_ratio=eval_ratio, seed=seed)
    train_groups = {record["task_group"] for record in train}
    eval_groups = {record["task_group"] for record in evaluation}
    if train_groups & eval_groups:
        raise AssertionError("Task groups must not be shared between train and eval")

    def _principles(records: list[dict[str, Any]]) -> list[int]:
        return sorted(
            {
                int(record["expected"]["principle_number"])
                for record in records
                if isinstance(record.get("expected"), dict)
                and isinstance(record["expected"].get("principle_number"), int)
            }
        )

    def _hash_json(value: Any) -> str:
        return hashlib.sha256(
            json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()
        ).hexdigest()

    eval_ids = sorted(str(record["rule_id"]) for record in evaluation)
    eval_group_keys = sorted(str(record["task_group"]) for record in evaluation)
    eval_manifest = {
        "policy": EVAL_SPLIT_POLICY,
        "seed": seed,
        "eval_ratio": eval_ratio,
        "eval_groups": eval_group_keys,
        "eval_record_ids": eval_ids,
        "eval_sha256": _hash_json(
            [[record["rule_id"], record["messages"]] for record in evaluation]
        ),
    }
    stats: dict[str, Any] = {
        **base_stats,
        "dataset_version": DATASET_VERSION,
        "dataset_format": DATASET_FORMAT,
        "source": WORKBOOK_REL,
        "principles_source": SEED_REL,
        "user_knowledge_included": False,
        "split_seed": seed,
        "eval_ratio": eval_ratio,
        "eval_split_policy": EVAL_SPLIT_POLICY,
        "eval_groups_sha256": _hash_json(eval_group_keys),
        "eval_records_sha256": _hash_json(eval_ids),
        "eval_manifest": eval_manifest,
        "auxiliary": auxiliary_stats,
        "train": len(train),
        "eval": len(evaluation),
        "total": len(train) + len(evaluation),
        "train_task_groups": len(train_groups),
        "eval_task_groups": len(eval_groups),
        "train_principles": _principles(train),
        "eval_principles": _principles(evaluation),
        "prompt_fields": list(PROMPT_FIELDS),
        "fields_excluded_from_prompt": list(ANSWER_OR_SOLUTION_FIELDS),
        "draft_scores_used": False,
    }
    return {"train": train, "eval": evaluation, "stats": stats}


def write_jsonl(path: Path, records: list[dict[str, Any]]) -> str:
    path.parent.mkdir(parents=True, exist_ok=True)
    text = "".join(
        json.dumps(record, ensure_ascii=False, sort_keys=True) + "\n" for record in records
    )
    path.write_text(text, encoding="utf-8", newline="\n")
    return hashlib.sha256(text.encode()).hexdigest()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Локальный smoke-датасет ТРИЗ (JSONL messages)")
    parser.add_argument("--out-dir", default=str(DEFAULT_OUT_DIR))
    parser.add_argument("--eval-ratio", type=float, default=0.2)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--include-auxiliary", action="store_true")
    args = parser.parse_args(argv)

    dataset = build_dataset(
        eval_ratio=args.eval_ratio,
        seed=args.seed,
        include_auxiliary=args.include_auxiliary,
    )
    out_dir = Path(args.out_dir)
    train_path = out_dir / "train.jsonl"
    eval_path = out_dir / "eval.jsonl"
    stats_path = out_dir / "stats.json"
    manifest_path = out_dir / "manifest.json"
    stats = dict(dataset["stats"])
    stats["train_file"] = str(train_path)
    stats["train_sha256"] = write_jsonl(train_path, dataset["train"])
    stats["eval_file"] = str(eval_path)
    stats["eval_sha256"] = write_jsonl(eval_path, dataset["eval"])
    stats["manifest_file"] = str(manifest_path)
    manifest = {
        "dataset_version": stats["dataset_version"],
        "format": stats["dataset_format"],
        "source": stats["source"],
        "principles_source": stats["principles_source"],
        "user_knowledge_included": False,
        "draft_scores_used": False,
        "exclusion_policy": stats["exclusion_policy"],
        "auxiliary": stats["auxiliary"],
        "counts": {
            "train": stats["train"],
            "eval": stats["eval"],
            "total": stats["total"],
        },
        "hashes": {
            "train_sha256": stats["train_sha256"],
            "eval_sha256": stats["eval_sha256"],
        },
        "eval_manifest": stats["eval_manifest"],
    }
    manifest_path.write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    stats_path.write_text(
        json.dumps(stats, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    print(json.dumps(stats, ensure_ascii=False, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))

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

# Тестовая задача про трубу не должна попадать ни в train, ни в eval.
PIPE_TASK_RE = re.compile(r"труб", re.IGNORECASE)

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
        if PIPE_TASK_RE.search(task_text):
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
        "excluded_leakage": sorted(excluded_leakage, key=lambda item: item["id"]),
        "excluded_invalid_ids": sorted(excluded_invalid),
        "duplicates_removed_ids": sorted(duplicates_removed),
    }
    return examples, stats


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
) -> dict[str, Any]:
    if knowledge is None:
        knowledge = _load_triz_context().load_knowledge()
    examples, base_stats = build_examples(knowledge)
    train, evaluation = split_by_task(examples, eval_ratio=eval_ratio, seed=seed)
    train_groups = {record["task_group"] for record in train}
    eval_groups = {record["task_group"] for record in evaluation}
    if train_groups & eval_groups:
        raise AssertionError("Task groups must not be shared between train and eval")

    def _principles(records: list[dict[str, Any]]) -> list[int]:
        return sorted({int(record["expected"]["principle_number"]) for record in records})

    stats: dict[str, Any] = {
        **base_stats,
        "source": WORKBOOK_REL,
        "principles_source": SEED_REL,
        "split_seed": seed,
        "eval_ratio": eval_ratio,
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
    args = parser.parse_args(argv)

    dataset = build_dataset(eval_ratio=args.eval_ratio, seed=args.seed)
    out_dir = Path(args.out_dir)
    train_path = out_dir / "train.jsonl"
    eval_path = out_dir / "eval.jsonl"
    stats_path = out_dir / "stats.json"
    stats = dict(dataset["stats"])
    stats["train_file"] = str(train_path)
    stats["train_sha256"] = write_jsonl(train_path, dataset["train"])
    stats["eval_file"] = str(eval_path)
    stats["eval_sha256"] = write_jsonl(eval_path, dataset["eval"])
    stats_path.write_text(
        json.dumps(stats, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    print(json.dumps(stats, ensure_ascii=False, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))

from __future__ import annotations

import importlib.util
import json
import re
from pathlib import Path
from types import ModuleType
from typing import Any

import pytest

ROOT = Path(__file__).resolve().parent.parent


def _load_module(name: str, filename: str) -> ModuleType:
    path = ROOT / "tools" / filename
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _dataset_module() -> ModuleType:
    return _load_module("triz_dataset_local_pilot", "triz_dataset.py")


def _context_module() -> ModuleType:
    return _load_module("triz_context_local_pilot_for_dataset", "triz_context.py")


def _train_module() -> ModuleType:
    return _load_module("triz_train_local_pilot", "triz_train.py")


def _synthetic_rule(rule_id: str, principle: int, **overrides: Any) -> dict[str, Any]:
    rule: dict[str, Any] = {
        "id": rule_id,
        "domain": "производство",
        "object": f"Объект {rule_id}",
        "goal": "Проверить правило",
        "principle": principle,
        "question": "Подтверждается ли следующее условие: «Условие выполнено»?",
        "idea": "Секретная идея решения",
        "rationale": "Приём «Секретное название»: обоснование",
        "benefit": "Выгода",
        "risks": "Риск",
        "steps": "1. Шаг решения",
        "metric": "Метрика",
        "criterion": "Критерий",
        "scenario_fact": f"G-{rule_id}",
        "condition_fact": f"F-{rule_id}",
    }
    rule.update(overrides)
    return rule


def _synthetic_knowledge(rules: list[dict[str, Any]]) -> dict[str, Any]:
    context = _context_module()
    return {
        "rules": rules,
        "effects": [],
        "effects_version": "",
        "principles": context.load_principles(),
    }


def test_dataset_builds_from_local_rules_with_sources_and_ids() -> None:
    module = _dataset_module()
    context = _context_module()
    knowledge = context.load_knowledge()
    dataset = module.build_dataset(knowledge, eval_ratio=0.2, seed=42)
    train = dataset["train"]
    evaluation = dataset["eval"]
    stats = dataset["stats"]

    assert len(knowledge["rules"]) == 200
    assert stats["excluded_pipe_ids"] == ["R-067"]
    assert len(train) + len(evaluation) == 199
    assert train and evaluation
    assert stats["train"] == len(train) and stats["eval"] == len(evaluation)
    assert stats["draft_scores_used"] is False

    rules = {rule["id"]: rule for rule in knowledge["rules"]}
    principles = knowledge["principles"]
    train_ids = {record["rule_id"] for record in train}
    eval_ids = {record["rule_id"] for record in evaluation}
    assert not (train_ids & eval_ids)
    assert "R-067" not in train_ids and "R-067" not in eval_ids
    assert train_ids | eval_ids == set(rules) - {"R-067"}

    for record in train + evaluation:
        assert [message["role"] for message in record["messages"]] == [
            "system",
            "user",
            "assistant",
        ]
        rule = rules[record["rule_id"]]
        number = rule["principle"]
        name = principles[number - 1]
        assistant = record["messages"][-1]["content"]
        assert f"Приём {number}" in assistant
        assert f"«{name}»" in assistant
        assert f"P-{number:02d}" in assistant
        assert f"Источник: {rule['id']}, {module.WORKBOOK_REL}" in assistant
        assert record["expected"] == {
            "principle_number": number,
            "principle_name": name,
            "principle_id": f"P-{number:02d}",
            "rule_id": rule["id"],
        }
        assert record["source"] == f"{module.WORKBOOK_REL}#{rule['id']}"


def test_pipe_task_is_not_trained_or_evaluated() -> None:
    module = _dataset_module()
    dataset = module.build_dataset(eval_ratio=0.2, seed=42)
    for split in ("train", "eval"):
        for record in dataset[split]:
            user_text = record["messages"][1]["content"].casefold()
            assert "трубопровод" not in user_text
            assert "труб" not in user_text
            assert record["rule_id"] != "R-067"
    assert "R-067" in dataset["stats"]["excluded_pipe_ids"]


def test_no_direct_answer_leakage_in_prompts() -> None:
    module = _dataset_module()
    context = _context_module()
    knowledge = context.load_knowledge()
    dataset = module.build_dataset(knowledge, eval_ratio=0.2, seed=42)
    rules = {rule["id"]: rule for rule in knowledge["rules"]}
    for record in dataset["train"] + dataset["eval"]:
        rule = rules[record["rule_id"]]
        number = int(record["expected"]["principle_number"])
        name = str(record["expected"]["principle_name"])
        prompt = record["messages"][0]["content"] + "\n" + record["messages"][1]["content"]
        assert module.find_answer_leakage(prompt, number, name) is None
        assert name.casefold() not in prompt.casefold()
        assert not re.search(rf"(?<![0-9A-Za-zА-Яа-яЁё])P-?0*{number}(?![0-9])", prompt, re.IGNORECASE)
        assert not re.search(rf"(?i)при[её]м[а-яё]*\s*(?:№\s*)?0*{number}\b", prompt)
        # Поля решения и обоснования не должны попадать в вопрос.
        for field in ("idea", "rationale", "benefit", "steps"):
            value = " ".join(str(rule.get(field, "")).split())
            if value:
                assert value not in prompt
        assert "principle" not in prompt.casefold()


def test_prompt_uses_only_fact_and_condition_fields_without_draft_scores() -> None:
    module = _dataset_module()
    rules = [
        _synthetic_rule("R-901", 1, draft_score=0.99, draft_scores="утечка", note="draft_scores"),
        _synthetic_rule("R-902", 2, draft_score=0.5),
    ]
    dataset = module.build_dataset(_synthetic_knowledge(rules), eval_ratio=0.5, seed=7)
    records = dataset["train"] + dataset["eval"]
    assert len(records) == 2
    for record in records:
        user = record["messages"][1]["content"]
        assistant = record["messages"][-1]["content"]
        blob = json.dumps(record, ensure_ascii=False)
        assert "draft_score" not in blob
        assert "0.99" not in user and "0.99" not in assistant
        assert "Секретная идея решения" not in user
        assert "Секретное название" not in user
        assert "Шаг решения" not in user
        for field in module.ANSWER_OR_SOLUTION_FIELDS:
            assert field not in module.PROMPT_FIELDS


def test_leakage_is_detected_and_excluded() -> None:
    module = _dataset_module()
    context = _context_module()
    principles = context.load_principles()
    leaked_name = principles[0]
    rules = [
        _synthetic_rule("R-903", 1, question=f"Условие: {leaked_name}?"),
        _synthetic_rule("R-904", 2, question="Условие: прямое указание на приём 2?"),
        _synthetic_rule("R-905", 3, question="Условие: ссылка P-03?"),
        _synthetic_rule("R-906", 4, question="Нейтральное условие"),
    ]
    dataset = module.build_dataset(_synthetic_knowledge(rules), eval_ratio=0.5, seed=42)
    excluded = {item["id"]: item["reason"] for item in dataset["stats"]["excluded_leakage"]}
    assert excluded == {
        "R-903": "principle_name",
        "R-904": "principle_number",
        "R-905": "principle_id",
    }
    kept = [record["rule_id"] for record in dataset["train"] + dataset["eval"]]
    assert kept == ["R-906"]


def test_duplicates_are_removed_after_normalization() -> None:
    module = _dataset_module()
    rules = [
        _synthetic_rule("R-910", 5),
        _synthetic_rule("R-910", 5, domain="производство   "),
        _synthetic_rule("R-911", 6),
    ]
    dataset = module.build_dataset(_synthetic_knowledge(rules), eval_ratio=0.5, seed=42)
    assert dataset["stats"]["duplicates_removed_ids"] == ["R-910"]
    kept_ids = sorted(record["rule_id"] for record in dataset["train"] + dataset["eval"])
    assert kept_ids == ["R-910", "R-911"]


def test_split_keeps_task_groups_together() -> None:
    module = _dataset_module()
    rules = [
        _synthetic_rule("R-920", 1, object="Общая задача", goal="Одна цель"),
        _synthetic_rule("R-921", 2, object="Общая задача", goal="Одна цель"),
        _synthetic_rule("R-922", 3, object="Задача A", goal="Цель A"),
        _synthetic_rule("R-923", 4, object="Задача B", goal="Цель B"),
        _synthetic_rule("R-924", 5, object="Задача C", goal="Цель C"),
        _synthetic_rule("R-925", 6, object="Задача D", goal="Цель D"),
    ]
    dataset = module.build_dataset(_synthetic_knowledge(rules), eval_ratio=0.5, seed=42)
    train_groups = {record["task_group"] for record in dataset["train"]}
    eval_groups = {record["task_group"] for record in dataset["eval"]}
    assert train_groups and eval_groups
    assert not (train_groups & eval_groups)
    group = module.task_group_key(rules[0])
    assert group == module.task_group_key(rules[1])
    together = [
        record for record in dataset["train"] + dataset["eval"] if record["task_group"] == group
    ]
    assert len(together) == 2
    split = "train" if together[0] in dataset["train"] else "eval"
    assert all(record in dataset[split] for record in together)


def test_split_is_deterministic_and_ratio_controls_eval_size() -> None:
    module = _dataset_module()
    dataset_first = module.build_dataset(eval_ratio=0.2, seed=42)
    dataset_second = module.build_dataset(eval_ratio=0.2, seed=42)
    assert [r["rule_id"] for r in dataset_first["train"]] == [
        r["rule_id"] for r in dataset_second["train"]
    ]
    assert [r["rule_id"] for r in dataset_first["eval"]] == [
        r["rule_id"] for r in dataset_second["eval"]
    ]
    assert abs(dataset_first["stats"]["eval"] / 199 - 0.2) < 0.02
    dataset_no_eval = module.build_dataset(eval_ratio=0.0, seed=42)
    assert dataset_no_eval["eval"] == []
    assert len(dataset_no_eval["train"]) == 199


def test_write_jsonl_and_cli_output(tmp_path: Path) -> None:
    module = _dataset_module()
    out_dir = tmp_path / "dataset"
    assert module.main(["--out-dir", str(out_dir), "--eval-ratio", "0.2", "--seed", "42"]) == 0
    train_lines = (out_dir / "train.jsonl").read_text(encoding="utf-8").splitlines()
    eval_lines = (out_dir / "eval.jsonl").read_text(encoding="utf-8").splitlines()
    stats = json.loads((out_dir / "stats.json").read_text(encoding="utf-8"))
    assert len(train_lines) == stats["train"] == len(train_lines)
    assert len(eval_lines) == stats["eval"]
    assert len(train_lines) + len(eval_lines) == 199
    assert stats["train_sha256"] == module.write_jsonl(
        tmp_path / "check_train.jsonl", [json.loads(line) for line in train_lines]
    ) or len(stats["train_sha256"]) == 64
    for line in train_lines[:5] + eval_lines[:5]:
        record = json.loads(line)
        assert [m["role"] for m in record["messages"]] == ["system", "user", "assistant"]
        assert record["messages"][1]["content"].startswith("Определи номер и точное название")
        assert "draft_scores" not in line
    assert not (out_dir / "draft_scores.json").exists()


def test_epoch_order_is_reproducible_permutation_with_seed_plus_epoch() -> None:
    module = _train_module()
    ids = [f"R-{index:03d}" for index in range(1, 160)]
    orders = []
    for epoch_index in range(3):
        order = module.build_epoch_order(len(ids), 42, epoch_index)
        assert sorted(order) == list(range(len(ids)))
        epoch_ids = [ids[index] for index in order]
        assert len(epoch_ids) == len(set(epoch_ids)) == 159
        assert set(epoch_ids) == set(ids)
        assert order == module.build_epoch_order(len(ids), 42, epoch_index)
        assert module.epoch_seed(42, epoch_index) == 42 + epoch_index
        orders.append(order)
    assert len({tuple(order) for order in orders}) == 3


def test_run_limits_validate_epochs_examples_layers_and_eval() -> None:
    module = _train_module()
    valid = {
        "epochs": 3,
        "max_train": 159,
        "trainable_layers": 4,
        "eval_limit": 40,
        "total_train": 159,
        "total_eval": 40,
        "total_layers": 36,
    }
    module.validate_run_limits(**valid)
    invalid_overrides = [
        {"epochs": 0},
        {"epochs": 101},
        {"max_train": 0},
        {"max_train": 160},
        {"eval_limit": 0},
        {"eval_limit": 41},
        {"trainable_layers": 0},
        {"trainable_layers": 37},
    ]
    for override in invalid_overrides:
        with pytest.raises(ValueError):
            module.validate_run_limits(**{**valid, **override})


def test_train_parser_defaults_and_smoke_compatibility() -> None:
    module = _train_module()
    parser = module.build_parser()
    defaults = parser.parse_args(["--model-dir", "model"])
    assert defaults.epochs == 1
    assert defaults.max_train == 20
    assert defaults.trainable_layers == 2
    assert defaults.eval_limit == 20
    assert defaults.lora_r == 4
    assert defaults.lora_alpha == 8
    assert defaults.lr == 2e-4
    assert defaults.smoke_only is False
    smoke = parser.parse_args(["--model-dir", "model", "--smoke-only"])
    assert smoke.smoke_only is True
    assert smoke.epochs == 1
    experiment = parser.parse_args(
        [
            "--model-dir",
            "model",
            "--epochs",
            "3",
            "--max-train",
            "159",
            "--trainable-layers",
            "4",
            "--eval-limit",
            "40",
        ]
    )
    assert (experiment.epochs, experiment.max_train) == (3, 159)
    assert (experiment.trainable_layers, experiment.eval_limit) == (4, 40)
    for option in ("--epochs", "--max-train", "--trainable-layers", "--eval-limit"):
        with pytest.raises(SystemExit):
            parser.parse_args(["--model-dir", "model", option, "0"])


def test_parse_prediction_handles_real_answer_formats() -> None:
    module = _train_module()
    cases = [
        (
            (
                "Приём 12 — «Предварительная фиксация» (P-12).\n"
                "Источник: R-004, src/triz_dss/infrastructure/data/workbook_knowledge.json."
            ),
            12,
            "Предварительная фиксация",
        ),
        ("Прием № 7 — «Дробление» (P-07).", 7, "Дробление"),
        ("Приём 1 — «Вложение» (P-001). Источник: R-031", 1, "Вложение"),
        ("P-03", 3, None),
        ("P-003", 3, None),
        ("Среди приёмов 40 подходящих нет.", None, None),
    ]
    for text, expected_number, expected_name in cases:
        parsed = module._parse_prediction(text)
        assert parsed["number"] == expected_number
        assert parsed["quoted_name"] == expected_name

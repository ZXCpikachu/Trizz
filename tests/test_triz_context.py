from __future__ import annotations

import importlib.util
from pathlib import Path
from types import ModuleType

ROOT = Path(__file__).resolve().parent.parent


def _load_context_module() -> ModuleType:
    path = ROOT / "tools" / "triz_context.py"
    spec = importlib.util.spec_from_file_location("triz_context_local_pilot", path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_knowledge_sources_load_without_optional_dependencies() -> None:
    module = _load_context_module()
    knowledge = module.load_knowledge()
    assert len(knowledge["rules"]) == 200
    assert len(knowledge["effects"]) == 61
    assert len(knowledge["principles"]) == 40
    assert knowledge["principles"][0] == "Дробление"
    assert knowledge["principles"][-1] == "Применение композиционных материалов"


def test_retrieval_returns_candidates_with_ids_not_confirmation() -> None:
    module = _load_context_module()
    knowledge = module.load_knowledge()
    selection = module.select_candidates(
        knowledge,
        "Как определить направление воды в трубе, не вскрывая её?",
        max_rules=5,
        max_effects=5,
        max_principles=3,
    )
    assert "труб" in selection["query_terms"]
    assert "вод" in selection["query_terms"]
    assert selection["rules"], "expected lexical candidates from workbook knowledge"
    assert selection["effects"], "expected lexical candidates from effects catalog"
    rule_ids = {rule["id"] for rule in knowledge["rules"]}
    effect_ids = {card["id"] for card in knowledge["effects"]}
    principle_ids = {f"P-{index:02d}" for index in range(1, 41)}
    for item in selection["rules"]:
        assert item["id"] in rule_ids
        assert item["principle_id"] in principle_ids
    for item in selection["effects"]:
        assert item["id"] in effect_ids
    for item in selection["principles"]:
        assert item["id"] in principle_ids
    text = module.render_text(selection)
    assert "кандидатами, а не подтверждением применимости" in text
    assert "ID: R-" in text
    assert "draft_scores" not in text


def test_retrieval_without_matches_marks_insufficient_data() -> None:
    module = _load_context_module()
    knowledge = module.load_knowledge()
    selection = module.select_candidates(knowledge, "ъъъ", max_rules=5, max_effects=5)
    assert not selection["rules"]
    assert not selection["effects"]
    text = module.render_text(selection)
    assert "Недостаточно данных для вывода" in text


def test_answer_reference_check_finds_base_ids_and_unknown(tmp_path: Path) -> None:
    module = _load_context_module()
    knowledge = module.load_knowledge()
    context_file = tmp_path / "context.txt"
    context_file.write_text(
        "ID: R-067\nID: coriolis-effect\nПриём: 14 «Сфероидность» (ID: P-14)\n",
        encoding="utf-8",
    )
    answer_file = tmp_path / "answer.md"
    answer_file.write_text(
        "ID: R-067, приём 14 «Сфероидальность» (P-14), эффект ID: coriolis-effect. "
        "Выдуманная ссылка ID: R-999 и ID: unknown-effect.",
        encoding="utf-8",
    )
    report = module.check_answer(answer_file, context_file, knowledge)
    assert report["all_base_ids_valid"] is False
    assert any(ref["id"] == "R-067" and ref["exists_in_base"] for ref in report["rule_refs"])
    assert any(ref["id"] == "coriolis-effect" for ref in report["effect_refs"])
    assert any(ref["id"] == "P-14" and ref["name"] == "Сфероидальность" for ref in report["principle_refs"])
    assert "R-999" in report["unknown_ids"]
    assert "unknown-effect" in report["unknown_ids"]
    assert report["all_references_in_context"] is False

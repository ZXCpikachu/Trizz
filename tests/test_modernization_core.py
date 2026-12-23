"""Регрессии модернизации: модель задачи, функции, поиск, оценка и справочные знания."""

from __future__ import annotations

import copy

from triz_dss.application.deterministic_solver import build_deterministic_analysis
from triz_dss.application.evaluation import evaluate_tasks
from triz_dss.application.knowledge_search import (
    clear_search_caches,
    search_knowledge,
)
from triz_dss.engine.task_model import build_task_model
from triz_dss.engine.text import analyze
from triz_dss.infrastructure import (
    knowledge_audit,
    knowledge_catalog,
    knowledge_dedup,
    knowledge_quality,
    knowledge_sources,
)


def test_general_task_model_routes_new_domain_and_contradiction_tasks() -> None:
    cards = knowledge_catalog.build_static_cards()

    mech = build_task_model(
        "Определить наличие усталостной трещины в стальной оси без разборки узла.",
        analyze("Определить наличие усталостной трещины в стальной оси без разборки узла."),
    )
    assert mech.object == "ось"
    assert "усталостной трещины" in mech.goal
    assert "detection" in mech.classifications
    assert [item.tool_id for item in mech.tools] == ["effects_guide"]
    assert "detect_defect" in mech.function_keys

    paraphrase = build_task_model(
        "Как узнать, куда движется вода в герметичной трубе?", analyze("вода в трубе")
    )
    assert paraphrase.object == "труба"
    assert paraphrase.goal == "определить направление потока"
    assert paraphrase.function_keys == ("determine_direction",)
    assert "material" not in " ".join(paraphrase.function_keys)
    assert "effects_guide" in [item.tool_id for item in paraphrase.tools]

    tech_text = "Снизить массу кронштейна при сохранении его жёсткости без увеличения стоимости."
    tech = build_task_model(tech_text, analyze(tech_text))
    assert "technical_contradiction" in tech.classifications
    assert tech.contradictions and tech.contradictions[0].kind == "technical"
    assert {"contradiction_matrix", "resource_ikr"} <= {
        item.tool_id for item in tech.tools
    }
    tech_analysis = build_deterministic_analysis(tech_text, session=analyze(tech_text), cards=cards)
    assert all(item.id.startswith("STD:") for item in tech_analysis.candidates)

    phys_text = "Обеспечить жёсткость конструкции при работе и гибкость при транспортировке."
    phys = build_task_model(phys_text, analyze(phys_text))
    assert "physical_contradiction" in phys.classifications
    assert phys.contradictions and phys.contradictions[0].kind == "physical"
    assert "по условиям" in phys.contradictions[0].separation
    assert [item.tool_id for item in phys.tools] == ["physical_contradiction"]

    incomplete_text = "Устранить шум в узле без данных о причине и доступных ресурсах."
    incomplete = build_task_model(incomplete_text, analyze(incomplete_text))
    assert {"cause_effect_analysis", "su_field_analysis", "resource_ikr"} <= {
        item.tool_id for item in incomplete.tools
    }
    assert "причина нежелательного эффекта" in incomplete.unknowns
    assert "доступные ресурсы" in incomplete.unknowns


def test_function_keys_reference_enrichments_and_dedup_after_cleanup() -> None:
    cards = knowledge_catalog.build_static_cards()
    by_id = {card["id"]: card for card in cards}
    # Общие методики ТРИЗ и справочные WUMM-узлы не получают случайных функций.
    assert by_id["M-002"]["function_keys"] == []
    assert by_id["M-006"]["function_keys"] == []
    assert by_id["WUMM-S_1"]["function_keys"] == []
    assert set(by_id["FX-009"]["function_keys"]) == {
        "detect", "measure", "convert_energy", "transmit_signal"
    }
    # «под нагрузкой» больше не превращается в функцию move.
    assert "move" not in by_id["M-011"]["function_keys"]
    # Справочные эффекты сохраняют reference_only и не получают выдуманных условий.
    for card_id in ("EDB-a8", "EDB-a14"):
        card = by_id[card_id]
        assert card["record"]["maturity"] == "structured"
        assert card["reference_only"] is True
        assert card["record"]["source_evidence"]
        assert card["record"]["conditions"] == []
        assert card["record"]["steps"] == []
    levels = knowledge_quality.maturity_summary(cards)["levels"]
    assert levels == {
        "reference_only": 1023,
        "structured": 149,
        "rule_ready": 200,
        "expert_verified": 0,
    }
    report = knowledge_dedup.find_duplicates(cards)
    summary = report.summary()
    assert summary["by_classification"].get("exact_duplicate", 0) == 0
    assert summary["by_classification"].get("alias_duplicate", 0) == 0
    pairs = [{item.id_a, item.id_b} for item in report.findings]
    assert {"EDB-a366", "EDB-a397"} in pairs
    assert all(item.manual_review for item in report.findings)
    assert knowledge_sources.verify_manifest()["ok"] is True


def test_search_inverted_index_cache_and_invalidation() -> None:
    clear_search_caches()
    cards = copy.deepcopy(knowledge_catalog.build_static_cards())
    allowed = {"M-009", "M-010", "M-011", "PH-001", "FX-009"}
    subset = [card for card in cards if card["id"] in allowed]
    first = search_knowledge("ультразвуковой контроль дефектов", subset, limit=5)
    assert first["results"]
    assert first["meta"]["prefilter"] == "inverted_index"
    assert first["meta"]["fts5_used"] is False
    assert first["meta"]["index_cache_hit"] is False
    assert first["meta"]["candidates"] > 0
    empty = search_knowledge("несопоставимыйтерминбезсовпадений", subset, limit=5)
    assert empty["results"] == [] and empty["meta"]["candidates"] == 0
    second = search_knowledge("ультразвуковой контроль дефектов", subset, limit=5)
    assert second["meta"]["index_cache_hit"] is True
    assert [item["id"] for item in second["results"]] == [
        item["id"] for item in first["results"]
    ]

    changed = copy.deepcopy(subset)
    target = next(card for card in changed if card["id"] == "M-010")
    target["name"] = "Уникальный тестовый вихревой метод"
    target["fields"] = [("Уникальный тестовый вихревой метод", 4.0)]
    target["function_keys"] = []
    updated = search_knowledge("Уникальный тестовый вихревой метод", changed, limit=5)
    assert updated["meta"]["index_cache_hit"] is False
    assert updated["results"] and updated["results"][0]["id"] == "M-010"

    removed = [card for card in changed if card["id"] != "M-010"]
    after_remove = search_knowledge("Уникальный тестовый вихревой метод", removed, limit=5)
    assert after_remove["meta"]["index_cache_hit"] is False
    assert after_remove["results"] == []


def test_independent_eval_metrics_are_reproducible_and_honest() -> None:
    data = knowledge_audit.load_independent_eval_tasks()
    tasks = data["tasks"]
    info = knowledge_audit.audit_eval_set()
    assert info["tasks"] == len(tasks) == 17
    assert len(info["domains"]) == 13
    assert info["with_expected_tools"] == 17
    assert info["expert_verified"] == 0
    assert info["statuses"] == {"pending_independent_expert": 17}
    cards = knowledge_catalog.build_static_cards()
    report = evaluate_tasks(tasks, cards, limit=5)
    assert report["tasks_total"] == 17
    assert report["tasks_with_allowed_methods"] == 14
    assert report["forbidden_top5"] == 0
    assert report["tool_recall"] >= 0.95
    assert report["reference_only_tasks"] >= 1
    assert report["standard_tasks"] >= 1
    assert 0.0 <= report["precision_at_3"] <= 1.0
    assert 0.0 <= report["ndcg_at_5"] <= 1.0
    for row in report["rows"]:
        assert len(row["candidates"]) <= 5
        for forbidden in row["forbidden_method_ids"]:
            assert forbidden not in row["candidates"]
    chem_row = next(row for row in report["rows"] if row["id"] == "EVAL-CHEM-01")
    assert chem_row["candidates"][-1] == "EDB-a8"
    assert chem_row["reference_only_in_top5"] is True
    # Не выдаём справочный эффект за структурированный проверенный метод.
    chem_analysis = build_deterministic_analysis(
        "Определить концентрацию растворённого кислорода в воде без отбора пробы и без контакта с жидкостью.",
        session=analyze("Определить концентрацию растворённого кислорода в воде."),
        cards=cards,
    )
    reference = next(item for item in chem_analysis.candidates if item.id == "EDB-a8")
    assert reference.status == "reference_only"
    assert "reference_only" in reference.status_label

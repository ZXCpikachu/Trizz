"""Формализованная модель задачи, маршрутизатор ТРИЗ, стандарты и кандидаты."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from triz_dss.application.deterministic_solver import (
    build_deterministic_analysis,
    describe_candidate,
)
from triz_dss.engine import standards
from triz_dss.engine.task_model import (
    build_task_model,
    classification_labels,
    select_tools,
    summarize_task_model,
)
from triz_dss.engine.text import analyze
from triz_dss.infrastructure import knowledge_catalog, knowledge_quality, knowledge_sources

ROOT = Path(__file__).resolve().parent.parent


def _model(text: str, **known: Any):
    return build_task_model(text, analyze(text), known_facts=known)


def test_pipe_example_formalized_without_hallucinating_contradiction() -> None:
    text = "Необходимо определить направление течения воды в трубе без её вскрытия."
    model = _model(text)
    assert model.object == "труба"
    assert model.medium == "вода"
    assert model.goal == "определить направление потока"
    assert model.main_function == "определить направление потока"
    assert "determine_direction" in model.function_keys
    assert model.classifications == ("measurement",)
    assert any("вскрытия" in item for item in model.constraints)
    assert any("вскрытия" in item for item in model.prohibitions)
    assert model.contradictions == ()
    assert set(model.unknowns) >= {
        "материал трубы", "доступ к наружной поверхности",
        "допустимость локального теплового воздействия",
    }
    assert [item.tool_id for item in model.tools] == ["effects_guide"]
    assert "ИКР" in model.ideal_result and "не гарантия" not in model.ideal_result
    lines = summarize_task_model(model)
    assert any("Классификация" in line for line in lines)
    assert any("Указатель физических эффектов" in line for line in lines)
    assert "Измерение физических параметров" in classification_labels(model.classifications)


def test_task_model_distinguishes_known_facts_and_explicit_contradictions() -> None:
    text = (
        "Конструкция должна быть жёсткой при эксплуатации и гибкой при транспортировке. "
        "Труба стальная, доступ к наружной поверхности есть, локальный нагрев допустим."
    )
    model = _model(text)
    assert "physical_contradiction" in model.classifications
    assert model.contradictions and model.contradictions[0].kind == "physical"
    assert model.contradictions[0].physical_parameter
    assert next(item.tool_id for item in model.tools) == "physical_contradiction"
    facts = {item.key: item for item in model.facts}
    assert facts["external_access"].value is True
    assert facts["heat_allowed"].value is True
    assert "доступ к наружной поверхности" not in model.unknowns
    assert "допустимость локального теплового воздействия" not in model.unknowns
    # Противоречие из текста не превращается в готовое инженерное решение.
    assert all(item.standard_id for item in standards.select_for_problem(
        model.classifications, context_text=text, total_limit=2
    ))


def test_router_selects_minimal_tool_for_each_situation() -> None:
    def ids(categories: tuple[str, ...], **kwargs: Any) -> list[str]:
        return [item.tool_id for item in select_tools(categories, **kwargs)]

    assert "functional_search" in ids((), has_known_method=False)
    assert "functional_search" not in ids(("measurement",), has_known_method=True)
    assert "effects_guide" in ids(("measurement",), has_known_method=True)
    assert "effects_guide" in ids(("physical_principle_search",))
    assert "contradiction_matrix" in ids(("technical_contradiction",))
    assert "physical_contradiction" in ids(("physical_contradiction",))
    assert "su_field_analysis" in ids(("harmful_interaction",))
    assert "inventive_standards" in ids(("useful_interaction",))
    assert "functional_trimming" in ids(("component_reduction",))
    assert "resource_ikr" in ids(("resource_utilization",))
    assert "multi_criteria_ranking" in ids(("multi_candidate",))
    assert "cause_effect_analysis" in ids(
        (), text="Неизвестна причина дефекта насоса"
    )
    high_load = _model("Неизвестна причина дефекта подшипника. Есть вредная вибрация, "
                       "нужно сократить число компонентов и использовать доступные ресурсы.")
    tool_ids = {item.tool_id for item in high_load.tools}
    assert {"cause_effect_analysis", "su_field_analysis", "functional_trimming", "resource_ikr"} <= tool_ids
    assert len(tool_ids) < len(select_tools(("measurement", "resource_utilization",
                                             "harmful_interaction", "component_reduction",
                                             "useful_interaction", "technical_contradiction"))) 

    negated = _model("Не увеличивать производительность сервера")
    assert negated.goal == ""
    assert not negated.contradictions
    # Ошибочное нечёткое совпадение «направление» → «управление» устранено.
    assert analyze("Необходимо определить направление течения воды в трубе без её вскрытия.").facts.get("domain") is None


def test_wumm_structure_76_standards_and_24_classes_algorithmic_choice() -> None:
    structure = standards.load_standards_structure()
    summary = structure.summary()
    assert summary["nodes_total"] == 100
    assert summary["standalone_standards"] == 76
    assert summary["class_and_section_nodes"] == 24
    assert summary["omitted_duplicates"] == ["S_311", "S_321", "S_431", "S_441", "S_445", "S_511"]
    assert len(structure.standards) == 76 and len(structure.groups) == 24
    assert structure.by_id("S_11") is not None and not structure.by_id("S_11").is_standard
    assert structure.by_id("S_111") is not None and structure.by_id("S_111").is_standard

    missing = standards.select_standards("missing_interaction", limit=5)
    assert missing and all(choice.standard_id != "S_11" for choice in missing)
    assert all(structure.by_id(choice.standard_id).is_standard for choice in missing)
    harmful = standards.select_standards("harmful_interaction", limit=5, context_text="устранить вредное взаимодействие")
    assert all(choice.top_class in {"1", "2", "5"} for choice in harmful)
    measurement = standards.select_standards("measurement_detection", limit=5)
    assert all(choice.top_class == "4" for choice in measurement)
    assert len(measurement) == 5
    pipe_choices = standards.select_for_problem(
        ("measurement",),
        context_text="определить направление потока воды в трубе",
        limit_per_situation=2,
        total_limit=3,
    )
    assert pipe_choices and all(choice.situation == "measurement_detection" for choice in pipe_choices)
    assert all(structure.by_id(choice.standard_id).is_standard for choice in pipe_choices)


def test_deterministic_candidates_prefer_structured_methods_and_filter_prohibitions() -> None:
    cards = knowledge_catalog.build_static_cards()
    text = "Необходимо определить направление течения воды в трубе без её вскрытия."
    unknown_conditions = build_deterministic_analysis(
        text, session=analyze(text), cards=cards, fact_overrides={}, limit=5
    )
    ids = [item.id for item in unknown_conditions.candidates]
    assert "PH-001" in ids
    assert "PH-004" not in ids and "PH-006" not in ids  # врезка запрещена условием «не вскрывая»
    assert any(item.source_kind == "standard" for item in unknown_conditions.candidates)
    assert all(item.status != "applicable" for item in unknown_conditions.candidates)
    assert all(item.status != "reference_only" for item in unknown_conditions.candidates)

    known = build_deterministic_analysis(
        text,
        session=analyze(text),
        cards=cards,
        known_facts={"heat_allowed": True, "external_access": True, "pipe_material": "стальная"},
        limit=5,
    )
    known_ids = [item.id for item in known.candidates]
    assert "PH-002" in known_ids and "PH-001" in known_ids
    assert all(item.status in {"conditional", "hypothesis"} for item in known.candidates)
    assert "Справочный" not in "\n".join(describe_candidate(item) for item in known.candidates)
    assert any("Тепловая метка" in item.name for item in known.candidates)

    # Информация о материале/доступе/нагреве не должна теряться в компактной модели.
    model = build_task_model(text, analyze(text), known_facts={"external_access": True, "heat_allowed": True})
    assert "доступ к наружной поверхности" not in model.unknowns
    assert "допустимость локального теплового воздействия" not in model.unknowns


def test_reference_effects_have_structured_enrichment_without_expert_status() -> None:
    cards = {card["id"]: card for card in knowledge_catalog.build_static_cards()}
    assert knowledge_quality.card_maturity(cards["EDB-a677"]) == "structured"
    assert "measure" in cards["EDB-a677"]["record"]["functions"]
    assert cards["EDB-a677"]["record"]["source_evidence"]
    assert cards["EDB-a677"]["reference_only"] is True
    summary = knowledge_quality.maturity_summary(cards.values())
    assert summary["levels"] == {
        "reference_only": 1023,
        "structured": 149,
        "rule_ready": 200,
        "expert_verified": 0,
    }
    # Панель статистики должна показывать уровни зрелости, но не выдавать
    # справочные записи за экспертно подтверждённые.
    assert summary["labels"]["expert_verified"].startswith("Прошло")


def test_source_license_classes_manifest_and_archive_verification() -> None:
    summary = knowledge_sources.source_summary()
    assert summary["ok"] is True
    assert summary["checked_files"] >= 15
    classes = summary["license_policy"]["counts"]
    assert classes["personal_only"] == 1
    assert classes["noncommercial"] == 1
    assert classes["unconfirmed"] == 1
    assert classes["redistributable_cc_by_4"] == 1
    assert classes["redistributable_cc0"] == 1
    plan = "\n".join(summary["license_policy"]["distribution_plan"])
    assert "effects_database.json" in plan
    assert "triz_bytes.json" in plan
    assert "WUMM" in plan
    assert any("personal non-commercial" in item["distribution_note"].lower() for item in summary["sources"])

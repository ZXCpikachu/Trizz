"""Проверка предположений из словаря пользовательской книги."""

from triz_dss.engine.text import analyze
from triz_dss.infrastructure.workbook_data import load_workbook_lexicon


def test_workbook_matches_extract_object_and_goal_without_confirming_rule():
    lexicon = load_workbook_lexicon()
    assert len(lexicon) == 840
    session = analyze("Монолитный сервис: уменьшить время выпуска обновлений.", workbook_lexicon=lexicon)
    assert session.facts["object"] == "монолитный сервис"
    assert session.facts["goal"] == "уменьшить время выпуска обновлений"
    assert not any(key.startswith(("workbook_G-", "custom_rule_WB_")) for key in session.facts)


def test_negated_goal_is_not_assumed():
    session = analyze("Монолитный сервис: не уменьшить время выпуска обновлений.",
                      workbook_lexicon=load_workbook_lexicon())
    assert session.facts.get("goal") != "уменьшить время выпуска обновлений"


def test_ambiguous_objects_are_not_guessed():
    session = analyze("Монолитный сервис и оснастка станка требуют доработки.",
                      domain_terms={}, workbook_lexicon=load_workbook_lexicon())
    assert len(session.facts["workbook_matches"]["object"]) >= 2
    assert "object" not in session.facts

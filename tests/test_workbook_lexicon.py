"""Проверка предположений из словаря пользовательской книги."""

from triz_dss.engine.text import analyze
from triz_dss.engine.workbook_lexicon import match_workbook_lexicon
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


def test_workbook_lexicon_domain_is_case_insensitive():
    matched = match_workbook_lexicon("Монолитный сервис", load_workbook_lexicon(),
                                     "Информационные технологии")
    assert matched["object"] == ("монолитный сервис",)


def test_negated_workbook_object_is_not_assumed():
    lexicon = load_workbook_lexicon()
    for text in ("Без монолитного сервиса уменьшить время выпуска обновлений.",
                 "Монолитный сервис не нужен.",
                 "Не использовать монолитный сервис."):
        assert "object" not in analyze(text, workbook_lexicon=lexicon).facts
    assert analyze("Не только монолитный сервис, но и другой.",
                   workbook_lexicon=lexicon).facts.get("object") == "монолитный сервис"
    assert analyze("Монолитный сервис: уменьшить время выпуска обновлений.",
                   workbook_lexicon=lexicon).facts.get("object") == "монолитный сервис"

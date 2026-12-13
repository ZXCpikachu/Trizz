"""Приоритет точного, нормализованного, синонимического и нечёткого сопоставления."""

import pytest

from triz_dss.engine.matching import DEFAULT_FUZZY_THRESHOLD, find_term, normalize_text


def test_normalization_unifies_case_spaces_quotes_and_yo():
    assert normalize_text("  Ёлка — «Дом»\n") == 'елка - "дом"'


def test_match_priority_exact_then_normalized_then_synonym():
    exact = find_term("сервер", "сервер")
    assert exact is not None and exact.method == "точное совпадение"
    assert exact.confidence == 1.0

    normalized = find_term("Сервер", "сервер")
    assert normalized is not None and normalized.method == "нормализованное совпадение"
    assert normalized.confidence < 1.0

    synonym = find_term("Нужно поднять быстродействие", "производительность")
    assert synonym is not None and synonym.method == "синоним"
    assert synonym.variant == "быстродействие"


def test_fuzzy_threshold_is_configurable_and_last_in_priority():
    assert find_term("сервре", "сервер", 0.8) is not None
    assert find_term("сервре", "сервер", 0.95) is None
    assert find_term("совершенно другой текст", "сервер",
                     DEFAULT_FUZZY_THRESHOLD) is None


def test_empty_and_unrelated_terms_do_not_invent_matches():
    assert find_term("сервер", "") is None
    assert find_term("сервер", "кредит", 0.99) is None


@pytest.mark.parametrize(("text", "term", "method"), [
    ("уровень шума", "шум", "синоним"),
    ("расход энергии", "энергопотребление", "синоним"),
    ("озу", "память", "синоним"),
])
def test_multivord_synonyms_are_matched(text, term, method):
    found = find_term(text, term)
    assert found is not None
    assert found.method == method

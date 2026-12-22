"""Отбор принципов ТРИЗ без модели и проверки границ матрицы."""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))

import triz_catalog
import triz_strategy as strategy


@pytest.mark.parametrize(
    ("task", "first"),
    [
        ("Как сделать балку жёстче без утолщения?", "P-17"),
        ("Повысить жесткость профиля", "P-17"),
        ("Устранить износ при трении поверхностей", "P-24"),
        ("Как подавить вибрации двигателя?", "P-02"),
    ],
)
def test_select_transformation_instead_of_foreign_example(task: str, first: str) -> None:
    cards = triz_catalog.cards_by_id(triz_catalog.build_cards())
    result = strategy.shortlist(task, {}, [cards["R-153"]], cards, 2)
    assert result[0]["id"] == first
    assert len(result) <= 2
    assert all(c["kind"] == "principle" for c in result)
    assert "Вакуумный захват" not in triz_catalog.card_prompt_text(result[0])


def test_matrix_verified_empty_and_unresolved_are_distinct() -> None:
    assert strategy.matrix_cell((14, 33)) == [2, 28, 32, 40]
    assert strategy.matrix_cell((14, 14)) == []
    assert strategy.matrix_cell((26, 28)) is None
    assert strategy.matrix_pair("Увеличить прочность, сохранив надёжность") == (14, 27)
    assert strategy.matrix_pair("Увеличить жёсткость при сохранении массы") is None
    assert strategy.matrix_pair("Увеличить скорость и силу") is None


def test_permission_is_not_availability() -> None:
    task = "Внутренние вставки разрешены."
    assert strategy.permission_question("Можно ли использовать внутренние вставки?", task)
    assert not strategy.permission_question("Есть ли внутренние вставки?", task)
    assert not strategy.permission_question("Можно ли использовать внешние вставки?", task)


def test_no_guessing_outside_catalog() -> None:
    original = [{"id": "X", "kind": "rule", "record": {}}]
    assert strategy.shortlist("Другая задача", {}, original, {}, 2) == original
    assert strategy.shortlist("Изгиб", {}, original, {}, 2) == original

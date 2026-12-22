"""Рабочий selection: строгая структура + фильтрация эвристики вопросов."""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

import pytest

ROOT = Path(__file__).resolve().parent.parent
for _path in (ROOT / "tools", ROOT / "src", ROOT / ".deps"):
    if str(_path) not in sys.path:
        sys.path.insert(0, str(_path))

import triz_catalog
import triz_pipeline

ISSUED_IDS = ["PH-001", "PH-002", "M-006", "R-007"]


@pytest.fixture(scope="module")
def cards_by_id() -> dict[str, dict[str, Any]]:
    return triz_catalog.cards_by_id(triz_catalog.build_cards())


def _analysis() -> dict[str, Any]:
    return {
        "facts": ["в трубе течёт вода"],
        "unknowns": ["материал трубы"],
        "goal": "определить направление потока",
        "search_queries": ["направление потока воды в трубе"],
    }


def _issued(cards_by_id: dict[str, dict[str, Any]]) -> list[dict[str, Any]]:
    return [cards_by_id[card_id] for card_id in ISSUED_IDS]


def _mixed_selection() -> dict[str, Any]:
    # Смешанный набор из скриншота: валидные вопросы + альтернативы/союзы «и».
    return {
        "selected": [
            {
                "id": "PH-001",
                "reason": "подходит по условиям",
                "questions": [
                    "Труба стальная?",
                    "Есть ли доступ к наружной поверхности?",
                ],
            },
            {
                "id": "PH-002",
                "reason": "требует проверки нагрева",
                "questions": [
                    "Труба стальная?",
                    "Труба стальная или пластиковая?",
                ],
            },
            {
                "id": "M-006",
                "reason": "системный оператор",
                "questions": [
                    "Труба заполнена жидкостью?",
                    "Есть ли доступ либо нагрев?",
                ],
            },
            {
                "id": "R-007",
                "reason": "правило про вибрацию",
                "questions": [
                    "Труба стальная и заполнена жидкостью?",
                    "Есть ли доступ и материал?",
                ],
            },
        ]
    }


def _all_bad_selection() -> dict[str, Any]:
    return {
        "selected": [
            {
                "id": "PH-001",
                "reason": "подходит",
                "questions": ["Есть ли доступ или нагрев?"],
            },
            {
                "id": "PH-002",
                "reason": "условно",
                "questions": ["Труба стальная и заполнена водой?"],
            },
        ]
    }


def test_mixed_selection_keeps_all_methods_and_filters_only_bad_questions(
    cards_by_id: dict[str, dict[str, Any]], tmp_path: Path
) -> None:
    raw = _mixed_selection()
    calls: list[int] = []

    def runner(prompt: str, stage: str, attempt: int) -> str:
        calls.append(attempt)
        return json.dumps(raw, ensure_ascii=False)

    selection, meta, selected_cards = triz_pipeline.run_selection_stage(
        "задача",
        _analysis(),
        _issued(cards_by_id),
        cards_by_id,
        4,
        runner,
        tmp_path,
        repeated=False,
    )
    assert calls == [1]  # смешанный набор не требует повтора
    assert meta["attempts"] == 1
    assert [item["id"] for item in selection["selected"]] == ISSUED_IDS
    assert [item["questions"] for item in selection["selected"]] == [
        ["Труба стальная?", "Есть ли доступ к наружной поверхности?"],
        ["Труба стальная?"],
        ["Труба заполнена жидкостью?"],
        [],
    ]
    assert [card["id"] for card in selected_cards] == ISSUED_IDS
    for item in selection["selected"]:
        assert cards_by_id[item["id"]]["name"] == item["name"]
    assert len(meta["filtered_questions"]) >= 4
    assert any("альтернатива" in error for error in meta["filtered_questions"])
    assert any("одно условие" in error for error in meta["filtered_questions"])
    # Строгий validate_selection по умолчанию сохранён и отклоняет тот же набор.
    with pytest.raises(triz_pipeline.ValidationError):
        triz_pipeline.validate_selection(raw, set(ISSUED_IDS), 4)


def test_all_bad_questions_primary_retries_once_then_accepts_empty_questions(
    cards_by_id: dict[str, dict[str, Any]], tmp_path: Path
) -> None:
    raw = _all_bad_selection()
    calls: list[int] = []

    def runner(prompt: str, stage: str, attempt: int) -> str:
        calls.append(attempt)
        return json.dumps(raw, ensure_ascii=False)

    selection, meta, _cards = triz_pipeline.run_selection_stage(
        "задача",
        _analysis(),
        _issued(cards_by_id),
        cards_by_id,
        2,
        runner,
        tmp_path,
        repeated=False,
    )
    assert calls == [1, 2]
    assert meta["attempts"] == 2 and meta["retries"] == 1
    assert len(meta["validation_errors"]) == 1
    assert "нет ни одного пригодного" in meta["validation_errors"][0]
    assert "альтернатива" in meta["validation_errors"][0]
    assert "закрытый вопрос" in meta["validation_errors"][0]
    assert [item["id"] for item in selection["selected"]] == ["PH-001", "PH-002"]
    assert [item["questions"] for item in selection["selected"]] == [[], []]
    assert all(item["reason"] for item in selection["selected"])


def test_repeated_selection_with_bad_questions_does_not_retry_or_block(
    cards_by_id: dict[str, dict[str, Any]], tmp_path: Path
) -> None:
    raw = _all_bad_selection()
    calls: list[int] = []

    def runner(prompt: str, stage: str, attempt: int) -> str:
        calls.append(attempt)
        assert "ПОВТОРНЫЙ выбор" in prompt
        return json.dumps(raw, ensure_ascii=False)

    selection, meta, _cards = triz_pipeline.run_selection_stage(
        "задача + уточнения",
        _analysis(),
        _issued(cards_by_id),
        cards_by_id,
        2,
        runner,
        tmp_path,
        answers_text="- PH-001 | Условие?: Да — пользователь подтвердил это условие",
        repeated=True,
    )
    assert calls == [1]  # повторный выбор не повторяется из-за эвристики вопросов
    assert meta["attempts"] == 1
    assert "validation_errors" not in meta or meta["validation_errors"] == []
    assert [item["id"] for item in selection["selected"]] == ["PH-001", "PH-002"]
    assert [item["questions"] for item in selection["selected"]] == [[], []]
    assert meta["filtered_questions"]


def test_working_selection_keeps_strict_structure_id_and_forbidden_checks(
    cards_by_id: dict[str, dict[str, Any]], tmp_path: Path
) -> None:
    cases = (
        (
            {
                "selected": [
                    {
                        "id": "R-999",
                        "reason": "x",
                        "questions": ["Труба стальная?"],
                    }
                ]
            },
            "отсутствует среди выданных",
        ),
        (
            {
                "selected": [
                    {
                        "id": "PH-001",
                        "reason": "x",
                        "questions": ["Труба стальная?"],
                        "score": 1,
                    }
                ]
            },
            "запрещённые поля оценок",
        ),
        (
            {"selected": [{"id": "PH-001", "reason": "", "questions": ["Труба стальная?"]}]},
            "reason: ожидалась непустая строка",
        ),
        (
            {"selected": [{"id": "PH-001", "reason": "x", "questions": []}]},
            "нужно не менее 1",
        ),
        (
            {"selected": []},
            "Не удалось получить решения",
        ),
        (
            {
                "selected": [
                    {
                        "id": "PH-001",
                        "reason": "x",
                        "questions": ["Труба стальная?"],
                    },
                    {
                        "id": "PH-001",
                        "reason": "y",
                        "questions": ["Труба стальная?"],
                    },
                ]
            },
            "повторный ID",
        ),
    )
    def make_runner(payload: dict[str, Any], calls: list[int]) -> Any:
        def runner(prompt: str, stage: str, attempt: int) -> str:
            calls.append(attempt)
            return json.dumps(payload, ensure_ascii=False)

        return runner

    for case_index, (payload, expected) in enumerate(cases, start=1):
        calls: list[int] = []
        runner = make_runner(payload, calls)
        with pytest.raises(triz_pipeline.StageError) as exc_info:
            triz_pipeline.run_selection_stage(
                "задача",
                _analysis(),
                _issued(cards_by_id),
                cards_by_id,
                4,
                runner,
                tmp_path / f"case-{case_index}",
                repeated=False,
            )
        error = exc_info.value
        assert error.stage == "selection"
        assert expected in str(error)
        assert calls == [1, 2]
    # Пустой selected по-прежнему распознаётся как fallback-условие только для
    # повторного выбора, но в рабочем первичном выборе это явная ошибка.
    with pytest.raises(triz_pipeline.StageError) as empty_exc:
        triz_pipeline.run_selection_stage(
            "задача",
            _analysis(),
            _issued(cards_by_id),
            cards_by_id,
            4,
            lambda prompt, stage, attempt: json.dumps({"selected": []}),
            tmp_path / "case-empty",
        )
    assert triz_pipeline.is_empty_selection_failure(empty_exc.value)

"""Пакетные application/critique: мини-группы, частичный успех, повторы и ошибки."""

from __future__ import annotations

import json
import re
import sys
import threading
import time
from collections import Counter
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest

ROOT = Path(__file__).resolve().parent.parent
TESTS = Path(__file__).resolve().parent
for _path in (TESTS, ROOT / "tools", ROOT / "src", ROOT / ".deps"):
    if str(_path) not in sys.path:
        sys.path.insert(0, str(_path))

import triz_catalog
import triz_gui_worker
import triz_pipeline
from local_ai_helpers import TASK, make_result

from triz_dss.application.local_ai import (
    AnalyzeRequest,
    AnswerGroup,
    AnswerItem,
    CancelledMessage,
    ClarificationMessage,
    ErrorMessage,
    LocalAIResult,
    ResultMessage,
    StageMeta,
    validate_catalog_references,
)

ANALYSIS = {
    "facts": ["внутри трубы движется среда", "трубу нельзя вскрывать"],
    "unknowns": ["свойства среды", "доступ к внутренним частям"],
    "goal": "определить направление движения без вскрытия",
    "search_queries": ["направление потока в трубе"],
    "task_card": {
        "domain": "",
        "object": "труба",
        "goal": "определить направление движения без вскрытия",
        "conditions": ["среда внутри трубы"],
        "constraints": ["не вскрывать трубу"],
        "resources": [],
        "technical_contradiction": "",
        "physical_contradiction": "",
        "ideal_result": "",
        "unknowns": ["свойства среды"],
    },
}

IDEA_MAGNETIC = {
    "name": "Магнитная метка потока",
    "reason": "Регистрирует движение среды по внешнему полю.",
    "steps": ["Установить магнитный датчик снаружи", "Сравнить сигналы при движении"],
    "hypotheses": ["Поле различимо через стенку."],
    "verification": ["Проверить на контрольном участке."],
}
IDEA_OPTICAL = {
    "name": "Оптическая спекл-интерферометрия",
    "reason": "Отслеживает смещение рассеивателей в среде.",
    "steps": ["Осветить участок когерентным светом", "Сравнить спекл-картины"],
    "hypotheses": ["Рассеиватели есть в среде."],
    "verification": ["Сравнить картины до и после движения."],
}

TASK_TEXT = (
    f"{TASK}\n\n"
    "Уточнения пользователя:\n- Труба стальная?: Да — пользователь подтвердил это условие\n\n"
    "Правки пользователя:\n- Цель: проверить пакетный сценарий"
)


def _prompt_ids(prompt: str, stage: str) -> list[str]:
    pattern = (
        r"Для каждой карточки из списка \(([^)]+)\)"
        if stage == "application"
        else r"Для каждого ID из списка \(([^)]+)\)"
    )
    match = re.search(pattern, prompt)
    assert match is not None, prompt[:500]
    return [part.strip() for part in match.group(1).split(",") if part.strip()]


def _app_item(card_id: str, **overrides: Any) -> dict[str, Any]:
    item: dict[str, Any] = {
        "id": card_id,
        "essence": "Суть применения.",
        "steps": ["Шаг применения с объяснением соблюдения запретов."],
        "confirmed": [],
        "hypotheses": ["Требует проверки."],
        "data_gaps": ["Не хватает данных."],
        "resources": ["Ресурс"],
        "calculations": [],
        "pros": ["Плюс"],
        "cons": ["Минус"],
        "risks": ["Неизвестные свойства отмечены как риск."],
        "limitations": ["Соблюдение запрета объяснено."],
        "preliminary_estimates": {
            "goal": {"value": 0.7, "rationale": "Предварительно."},
            "risks": {"value": None, "rationale": "Неизвестно."},
        },
    }
    item.update(overrides)
    return item


def _crit_item(card_id: str, **overrides: Any) -> dict[str, Any]:
    item: dict[str, Any] = {
        "id": card_id,
        "verdict": "conditional",
        "conditions_met": [],
        "conditions_unclear": ["Свойства среды не подтверждены."],
        "contraindications_triggered": [],
        "critique": "Нужно проверить соблюдение запретов и доступ.",
        "verification": ["Проверить на стенде."],
    }
    item.update(overrides)
    return item


def _select_idea(idea: dict[str, Any], index: int = 1) -> tuple[dict[str, Any], dict[str, Any]]:
    validated = triz_pipeline.validate_ideas_expansion({"ideas": [idea]})["ideas"]
    selection, cards = triz_pipeline.build_idea_selection(
        validated, {}, reserved_ids={f"IDEA-{i:03d}" for i in range(1, index)}
    )
    return selection["selected"][0], cards[0]


def _mixed_selection(
    order: list[str],
) -> tuple[dict[str, Any], list[dict[str, Any]], dict[str, dict[str, Any]]]:
    cards = triz_catalog.build_cards()
    catalog_by_id = triz_catalog.cards_by_id(cards)
    idea_item, idea_card = _select_idea(IDEA_MAGNETIC, 1)
    items: dict[str, dict[str, Any]] = {"IDEA-001": idea_item}
    card_map: dict[str, dict[str, Any]] = {"IDEA-001": idea_card}
    for card_id in order:
        if card_id == "IDEA-001":
            continue
        card = catalog_by_id[card_id]
        items[card_id] = {
            "id": card_id,
            "origin": "catalog",
            "name": card["name"],
            "kind": card["kind"],
            "source": card["source"],
            "status": card["status"],
            "reason": "Подходит по ограничениям задачи.",
            "questions": [],
        }
        card_map[card_id] = card
    selection = {"selected": [items[card_id] for card_id in order]}
    selected_cards = [card_map[card_id] for card_id in order]
    return selection, selected_cards, card_map


class BatchRunner:
    local_context_limited = False

    def __init__(
        self,
        app_handler: Callable[[str, list[str], int], Any],
        crit_handler: Callable[[str, list[str], int], Any],
    ) -> None:
        self.handlers = {"application": app_handler, "critique": crit_handler}
        self.calls: list[tuple[str, int, str, list[str]]] = []

    def cancel(self) -> None:
        pass

    def __call__(self, prompt: str, stage: str, attempt: int) -> str:
        ids = _prompt_ids(prompt, stage)
        self.calls.append((stage, attempt, prompt, ids))
        result = self.handlers[stage](prompt, ids, attempt)
        if isinstance(result, str):
            return result
        return json.dumps(result, ensure_ascii=False)

    def stage_calls(self, stage: str) -> list[tuple[int, str, list[str]]]:
        return [
            (attempt, prompt, ids)
            for name, attempt, prompt, ids in self.calls
            if name == stage
        ]


# ------------------------------------------------------------------ pipeline
def test_screenshot_five_mixed_ids_processed_in_groups_of_two(tmp_path: Path) -> None:
    ids = ["IDEA-001", "PH-001", "PH-002", "PH-003", "PH-007"]
    selection, selected_cards, card_map = _mixed_selection(ids)
    events: list[dict[str, Any]] = []
    runner = BatchRunner(
        lambda _prompt, ids_, _attempt: {
            "applications": [_app_item(card_id) for card_id in ids_]
        },
        lambda _prompt, ids_, _attempt: {
            "critiques": [_crit_item(card_id) for card_id in ids_]
        },
    )
    applications, app_meta = triz_pipeline.run_application_stage(
        TASK_TEXT,
        ANALYSIS,
        selected_cards,
        selection,
        card_map,
        runner,
        tmp_path,
        allow_partial=True,
        progress_callback=events.append,
    )
    app_calls = runner.stage_calls("application")
    assert [ids_ for _attempt, _prompt, ids_ in app_calls] == [
        ["IDEA-001", "PH-001"],
        ["PH-002", "PH-003"],
        ["PH-007"],
    ]
    assert [attempt for attempt, _prompt, _ids in app_calls] == [1, 1, 1]
    first_prompt = app_calls[0][1]
    assert TASK in first_prompt
    assert "Труба стальная?: Да — пользователь подтвердил это условие" in first_prompt
    assert "Правки пользователя" in first_prompt
    assert "проверить пакетный сценарий" in first_prompt
    assert '"id":"IDEA-001"' in first_prompt
    assert '"id":"PH-001"' in first_prompt
    assert '"id":"PH-002"' not in first_prompt
    assert '"id":"PH-007"' not in first_prompt
    assert [item["id"] for item in applications["applications"]] == ids
    assert applications["applications"][0]["name"] == IDEA_MAGNETIC["name"]
    assert applications["applications"][1]["name"] == card_map["PH-001"]["name"]
    assert app_meta["attempts"] == 1
    assert app_meta["retries"] == 0
    assert app_meta["total_attempts"] == 3
    assert app_meta["batches"] == 3
    assert app_meta["items_total"] == 5
    assert app_meta["items_passed"] == 5
    assert app_meta["failed_ids"] == []
    prompt_files = sorted((tmp_path / "prompts").glob("application-group-*-attempt-1.txt"))
    raw_files = sorted((tmp_path / "raw").glob("application-group-*-attempt-1.txt"))
    assert len(prompt_files) == 3 and len(raw_files) == 3
    assert len({path.name for path in prompt_files}) == 3
    assert events
    assert any(e["phase"] == "start" and e["group"] == 2 for e in events)
    assert any(e["phase"] == "done" and e["passed"] == 2 for e in events)

    events_crit: list[dict[str, Any]] = []
    critiques, crit_meta = triz_pipeline.run_critique_stage(
        TASK_TEXT,
        ANALYSIS,
        selected_cards,
        selection,
        applications,
        card_map,
        runner,
        tmp_path,
        allow_partial=True,
        progress_callback=events_crit.append,
    )
    crit_calls = runner.stage_calls("critique")
    assert [ids_ for _attempt, _prompt, ids_ in crit_calls] == [
        ["IDEA-001", "PH-001"],
        ["PH-002", "PH-003"],
        ["PH-007"],
    ]
    crit_first = crit_calls[0][1]
    assert '"id":"IDEA-001"' in crit_first
    assert '"id":"PH-001"' in crit_first
    assert '"id":"PH-002"' not in crit_first
    assert "проверить пакетный сценарий" in crit_first
    assert [item["id"] for item in critiques["critiques"]] == ids
    assert crit_meta["attempts"] == 1
    assert crit_meta["total_attempts"] == 3
    assert crit_meta["batches"] == 3
    assert crit_meta["items_total"] == 5
    assert crit_meta["items_passed"] == 5
    assert len(list((tmp_path / "prompts").glob("critique-group-*-attempt-1.txt"))) == 3


def test_incomplete_batch_keeps_valid_item_and_retries_only_missing_single(tmp_path: Path) -> None:
    selection, selected_cards, card_map = _mixed_selection(["PH-001", "PH-002"])

    def app_handler(prompt: str, ids: list[str], attempt: int) -> dict[str, Any]:
        if attempt == 1:
            assert ids == ["PH-001", "PH-002"]
            return {"applications": [_app_item("PH-001")]}
        assert ids == ["PH-002"]
        assert "Компактная схема" in prompt
        assert '"id": "PH-002"' in prompt
        assert "Для каждой карточки из списка (PH-002)" in prompt
        assert '"id":"PH-001"' not in prompt
        assert "проверить пакетный сценарий" in prompt
        assert '"applications": [' not in prompt
        return {"applications": [_app_item("PH-002")]}

    runner = BatchRunner(
        app_handler,
        lambda _prompt, ids, _attempt: {"critiques": [_crit_item(cid) for cid in ids]},
    )
    applications, meta = triz_pipeline.run_application_stage(
        TASK_TEXT,
        ANALYSIS,
        selected_cards,
        selection,
        card_map,
        runner,
        tmp_path,
        allow_partial=True,
    )
    calls = runner.stage_calls("application")
    assert [(attempt, ids_) for attempt, _prompt, ids_ in calls] == [
        (1, ["PH-001", "PH-002"]),
        (2, ["PH-002"]),
    ]
    assert [item["id"] for item in applications["applications"]] == ["PH-001", "PH-002"]
    assert meta["attempts"] == 2
    assert meta["retries"] == 1
    assert meta["total_attempts"] == 2
    assert meta["items_passed"] == 2


def test_screenshot_five_mixed_ids_missing_applications_recovered_singly_bounded(
    tmp_path: Path,
) -> None:
    ids = ["IDEA-001", "PH-001", "PH-002", "PH-003", "PH-007"]
    selection, selected_cards, card_map = _mixed_selection(ids)

    def app_handler(_prompt: str, ids_: list[str], attempt: int) -> dict[str, Any]:
        if attempt == 1:
            return {"note": "applications отсутствует"}
        return {"applications": [_app_item(cid) for cid in ids_]}

    runner = BatchRunner(
        app_handler,
        lambda _prompt, ids_, _attempt: {"critiques": [_crit_item(cid) for cid in ids_]},
    )
    applications, meta = triz_pipeline.run_application_stage(
        TASK_TEXT,
        ANALYSIS,
        selected_cards,
        selection,
        card_map,
        runner,
        tmp_path,
        allow_partial=True,
    )
    calls = runner.stage_calls("application")
    assert len(calls) == 8  # 3 группы + 5 одиночных повторов, без повтора групп целиком
    assert [attempt for attempt, _prompt, _ids in calls] == [1, 2, 2, 1, 2, 2, 1, 2]
    assert [ids_ for _attempt, _prompt, ids_ in calls] == [
        ["IDEA-001", "PH-001"],
        ["IDEA-001"],
        ["PH-001"],
        ["PH-002", "PH-003"],
        ["PH-002"],
        ["PH-003"],
        ["PH-007"],
        ["PH-007"],
    ]
    assert [item["id"] for item in applications["applications"]] == ids
    assert meta["attempts"] == 2
    assert meta["retries"] == 1
    assert meta["total_attempts"] == 8
    assert meta["batches"] == 3
    assert meta["items_total"] == 5
    assert meta["items_passed"] == 5


@pytest.mark.parametrize("compact", [False, True])
def test_rescore_retries_incomplete_estimates_and_accepts_explicit_unknown(
    tmp_path: Path, compact: bool,
) -> None:
    selection, cards, card_map = _mixed_selection(["PH-002"])

    def critique(prompt: str, ids: list[str], attempt: int) -> dict[str, Any]:
        assert "Труба стальная?" in prompt
        assert "preliminary_estimates" in prompt
        estimates = {
            k: {"value": 0.7, "rationale": "Уточнено по ответу"}
            for k in triz_pipeline.ESTIMATE_CRITERIA
        }
        if attempt == 1:
            del estimates["risks"]
        else:
            estimates["risks"] = {"value": None, "rationale": "Данных нет"}
        return _crit_item(ids[0], preliminary_estimates=estimates)

    runner = BatchRunner(lambda *_: None, critique)
    runner.local_context_limited = compact
    result, _ = triz_pipeline.run_critique_stage(
        TASK_TEXT, ANALYSIS, cards, selection, {"applications": [_app_item("PH-002")]},
        card_map, runner, tmp_path, rescore=True,
    )
    assert len(runner.stage_calls("critique")) == 2
    scores = result["critiques"][0]["preliminary_scores"]
    assert len(scores) == 8
    assert scores["risks"]["value"] is None
    assert scores["goal"]["value"] == 0.7


def test_critique_incomplete_packet_retries_missing_single_and_normalizes_object(
    tmp_path: Path,
) -> None:
    selection, selected_cards, card_map = _mixed_selection(["PH-001", "PH-002"])
    runner = BatchRunner(
        lambda _prompt, ids, _attempt: {"applications": [_app_item(cid) for cid in ids]},
        lambda prompt, ids, attempt: (
            {"critiques": [_crit_item("PH-001")]}
            if attempt == 1
            else _crit_item("PH-002")
        ),
    )
    applications, _app_meta = triz_pipeline.run_application_stage(
        TASK_TEXT,
        ANALYSIS,
        selected_cards,
        selection,
        card_map,
        runner,
        tmp_path,
        allow_partial=True,
    )
    critiques, meta = triz_pipeline.run_critique_stage(
        TASK_TEXT,
        ANALYSIS,
        selected_cards,
        selection,
        applications,
        card_map,
        runner,
        tmp_path,
        allow_partial=True,
    )
    calls = runner.stage_calls("critique")
    assert [(attempt, ids_) for attempt, _prompt, ids_ in calls] == [
        (1, ["PH-001", "PH-002"]),
        (2, ["PH-002"]),
    ]
    retry_prompt = calls[1][1]
    assert "Компактная схема" in retry_prompt
    assert '"id": "PH-002"' in retry_prompt
    assert "Для каждого ID из списка (PH-002)" in retry_prompt
    assert '"id":"PH-001"' not in retry_prompt
    assert [item["id"] for item in critiques["critiques"]] == ["PH-001", "PH-002"]
    assert meta["attempts"] == 2
    assert meta["total_attempts"] == 2
    assert meta["items_total"] == 2
    assert meta["items_passed"] == 2


def test_missing_applications_retried_singly_and_single_objects_normalized(tmp_path: Path) -> None:
    selection, selected_cards, card_map = _mixed_selection(["PH-001", "PH-002"])

    def app_handler(_prompt: str, ids: list[str], attempt: int) -> Any:
        if attempt == 1:
            return {"unexpected": "no applications key"}
        if ids == ["PH-001"]:
            return _app_item("PH-001")
        assert ids == ["PH-002"]
        return {"applications": _app_item("PH-002")}

    runner = BatchRunner(
        app_handler,
        lambda _prompt, ids, _attempt: {"critiques": [_crit_item(cid) for cid in ids]},
    )
    applications, meta = triz_pipeline.run_application_stage(
        TASK_TEXT,
        ANALYSIS,
        selected_cards,
        selection,
        card_map,
        runner,
        tmp_path,
        allow_partial=True,
    )
    calls = runner.stage_calls("application")
    assert [(attempt, ids_) for attempt, _prompt, ids_ in calls] == [
        (1, ["PH-001", "PH-002"]),
        (2, ["PH-001"]),
        (2, ["PH-002"]),
    ]
    assert [item["id"] for item in applications["applications"]] == ["PH-001", "PH-002"]
    assert meta["attempts"] == 2
    assert meta["total_attempts"] == 3
    assert meta["batches"] == 1
    assert meta["items_passed"] == 2
    assert any("applications: ожидался список" in err for err in meta["validation_errors"])

    # Строгая проверка отвергает одиночный объект с чужим ID, нормализация однозначна.
    item = _app_item("PH-001")
    assert triz_pipeline.normalize_application_payload(item, ["PH-001"]) == {
        "applications": [item]
    }
    assert triz_pipeline.normalize_application_payload(item, ["PH-002"]) == item
    wrapped = {"applications": _app_item("PH-001")}
    assert triz_pipeline.normalize_application_payload(wrapped, ["PH-001"]) == {
        "applications": [wrapped["applications"]]
    }
    wrong = triz_pipeline.normalize_application_payload(_app_item("PH-002"), ["PH-001"])
    with pytest.raises(triz_pipeline.ValidationError, match="ожидался список"):
        triz_pipeline.validate_applications(wrong, ["PH-001"])
    crit = _crit_item("PH-001")
    assert triz_pipeline.normalize_critique_payload(crit, ["PH-001"]) == {
        "critiques": [crit]
    }
    wrong_crit = triz_pipeline.normalize_critique_payload(crit, ["PH-002"])
    with pytest.raises(triz_pipeline.ValidationError, match="ожидался список"):
        triz_pipeline.validate_critiques(wrong_crit, ["PH-002"])


def test_foreign_duplicate_and_invalid_items_are_not_accepted(tmp_path: Path) -> None:
    accepted, errors = triz_pipeline.parse_applications_partial(
        {
            "applications": [
                _app_item("PH-001"),
                _app_item("PH-001"),
                _app_item("PH-007"),
                _app_item("PH-002", steps=[]),
            ]
        },
        ["PH-001", "PH-002"],
    )
    assert accepted == {}
    assert any("повторный ID" in error for error in errors)
    assert any("ID не входит в выбранные карточки" in error for error in errors)
    assert any("steps" in error for error in errors)
    crit_accepted, crit_errors = triz_pipeline.parse_critiques_partial(
        {
            "critiques": [
                _crit_item("PH-001"),
                _crit_item("PH-001"),
                _crit_item("PH-007"),
                _crit_item("PH-002", verdict="bad"),
            ]
        },
        ["PH-001", "PH-002"],
    )
    assert crit_accepted == {}
    assert any("повторный ID" in error for error in crit_errors)
    assert any("ID не входит в выбранные карточки" in error for error in crit_errors)
    assert any("verdict" in error for error in crit_errors)

    selection, selected_cards, card_map = _mixed_selection(["PH-001", "PH-002"])

    def app_handler(_prompt: str, ids: list[str], attempt: int) -> dict[str, Any]:
        if attempt == 1:
            # Валидный PH-001 сохраняется, посторонний PH-007 не принимается.
            return {"applications": [_app_item("PH-001"), _app_item("PH-007")]}
        assert ids == ["PH-002"]
        # Смешение ожидаемого ID с посторонним отклоняется строгой проверкой.
        return {"applications": [_app_item("PH-002"), _app_item("PH-007")]}

    runner = BatchRunner(
        app_handler,
        lambda _prompt, ids, _attempt: {"critiques": [_crit_item(cid) for cid in ids]},
    )
    applications, meta = triz_pipeline.run_application_stage(
        TASK_TEXT,
        ANALYSIS,
        selected_cards,
        selection,
        card_map,
        runner,
        tmp_path / "partial",
        allow_partial=True,
    )
    assert [item["id"] for item in applications["applications"]] == ["PH-001"]
    assert meta["items_total"] == 2
    assert meta["items_passed"] == 1
    assert meta["failed_ids"] == ["PH-002"]
    assert any("ID не входит в выбранные карточки" in err for err in meta["validation_errors"])

    strict_runner = BatchRunner(app_handler, lambda *_args: {})
    with pytest.raises(triz_pipeline.StageError) as exc_info:
        triz_pipeline.run_application_stage(
            TASK_TEXT,
            ANALYSIS,
            selected_cards,
            selection,
            card_map,
            strict_runner,
            tmp_path / "strict",
        )
    assert exc_info.value.stage == "application"
    assert exc_info.value.attempts == 2
    assert "applications: нет применения для ID PH-002" in str(exc_info.value)
    assert "ID не входит в выбранные карточки" in str(exc_info.value)
    assert not (tmp_path / "strict" / "stage-4-application.json").exists()


def test_critique_receives_only_application_passed_and_keeps_order(tmp_path: Path) -> None:
    ids = ["IDEA-001", "PH-001", "PH-002"]
    selection, selected_cards, card_map = _mixed_selection(ids)

    def app_handler(_prompt: str, ids_: list[str], attempt: int) -> dict[str, Any]:
        if "PH-002" in ids_:
            return {"applications": []}
        return {"applications": [_app_item(cid) for cid in ids_]}

    def crit_handler(prompt: str, ids_: list[str], _attempt: int) -> dict[str, Any]:
        assert "PH-002" not in ids_
        assert '"id":"PH-002"' not in prompt
        return {"critiques": [_crit_item(cid) for cid in ids_]}

    runner = BatchRunner(app_handler, crit_handler)
    applications, app_meta = triz_pipeline.run_application_stage(
        TASK_TEXT,
        ANALYSIS,
        selected_cards,
        selection,
        card_map,
        runner,
        tmp_path,
        allow_partial=True,
    )
    app_ids = [item["id"] for item in applications["applications"]]
    assert app_ids == ["IDEA-001", "PH-001"]
    assert app_meta["items_passed"] == 2
    assert app_meta["failed_ids"] == ["PH-002"]

    app_set = set(app_ids)
    app_selection = {
        "selected": [
            item for item in selection["selected"] if str(item["id"]) in app_set
        ]
    }
    app_cards = [card for card in selected_cards if str(card["id"]) in app_set]
    critiques, crit_meta = triz_pipeline.run_critique_stage(
        TASK_TEXT,
        ANALYSIS,
        app_cards,
        app_selection,
        applications,
        card_map,
        runner,
        tmp_path,
        allow_partial=True,
    )
    crit_calls = runner.stage_calls("critique")
    assert len(crit_calls) == 1
    assert crit_calls[0][2] == ["IDEA-001", "PH-001"]
    assert [item["id"] for item in critiques["critiques"]] == ["IDEA-001", "PH-001"]
    assert crit_meta["items_total"] == 2
    assert crit_meta["items_passed"] == 2
    assert crit_meta["failed_ids"] == []


def test_cancellation_and_network_errors_are_not_swallowed(tmp_path: Path) -> None:
    selection, selected_cards, card_map = _mixed_selection(["PH-001", "PH-002"])

    cancelled = BatchRunner(
        lambda *_args: (_ for _ in ()).throw(
            triz_pipeline.PipelineCancelled("Отмена пользователем")
        ),
        lambda *_args: {},
    )
    with pytest.raises(triz_pipeline.PipelineCancelled):
        triz_pipeline.run_application_stage(
            TASK_TEXT,
            ANALYSIS,
            selected_cards,
            selection,
            card_map,
            cancelled,
            tmp_path / "cancel",
            allow_partial=True,
        )
    assert len(cancelled.stage_calls("application")) == 1

    def cancel_on_retry(_prompt: str, ids: list[str], attempt: int) -> dict[str, Any]:
        if attempt == 1:
            return {"applications": [_app_item("PH-001")]}
        raise triz_pipeline.PipelineCancelled("Отмена на повторе")

    retry_cancel = BatchRunner(cancel_on_retry, lambda *_args: {})
    with pytest.raises(triz_pipeline.PipelineCancelled):
        triz_pipeline.run_application_stage(
            TASK_TEXT,
            ANALYSIS,
            selected_cards,
            selection,
            card_map,
            retry_cancel,
            tmp_path / "cancel-retry",
            allow_partial=True,
        )
    assert len(retry_cancel.stage_calls("application")) == 2

    network = BatchRunner(
        lambda *_args: (_ for _ in ()).throw(triz_pipeline.LLMError("HTTP 429")),
        lambda *_args: {},
    )
    with pytest.raises(triz_pipeline.StageError) as exc_info:
        triz_pipeline.run_application_stage(
            TASK_TEXT,
            ANALYSIS,
            selected_cards,
            selection,
            card_map,
            network,
            tmp_path / "network",
            allow_partial=True,
        )
    assert exc_info.value.stage == "application"
    assert "ошибка вызова LLM: HTTP 429" in str(exc_info.value)
    assert len(network.stage_calls("application")) == 1

    def network_on_retry(_prompt: str, _ids: list[str], attempt: int) -> dict[str, Any]:
        if attempt == 1:
            return {"applications": [_app_item("PH-001")]}
        raise triz_pipeline.LLMError("HTTP 503")

    retry_network = BatchRunner(network_on_retry, lambda *_args: {})
    with pytest.raises(triz_pipeline.StageError) as exc_info2:
        triz_pipeline.run_application_stage(
            TASK_TEXT,
            ANALYSIS,
            selected_cards,
            selection,
            card_map,
            retry_network,
            tmp_path / "network-retry",
            allow_partial=True,
        )
    assert "ошибка вызова LLM: HTTP 503" in str(exc_info2.value)
    assert exc_info2.value.attempts == 2
    assert len(retry_network.stage_calls("application")) == 2


# -------------------------------------------------------------------- worker
class WorkerBatchRunner:
    def __init__(
        self,
        *,
        app_handler: Callable[[str, list[str], int], Any],
        crit_handler: Callable[[str, list[str], int], Any],
        selection_ideas: list[dict[str, Any]] | None = None,
    ) -> None:
        self.app_handler = app_handler
        self.crit_handler = crit_handler
        self.selection_ideas = selection_ideas or []
        self.prompts: list[tuple[str, int, str]] = []
        self.stage_calls: Counter[str] = Counter()
        self.catalog_id = ""
        self.expansion_prompts: list[str] = []

    def cancel(self) -> None:
        pass

    def prompts_for(self, stage: str) -> list[str]:
        return [prompt for name, _attempt, prompt in self.prompts if name == stage]

    def __call__(self, prompt: str, stage: str, attempt: int) -> str:
        if "Дополнительные независимые идеи" in prompt:
            self.expansion_prompts.append(prompt)
            return json.dumps({"ideas": []}, ensure_ascii=False)
        self.prompts.append((stage, attempt, prompt))
        self.stage_calls[stage] += 1
        if stage == "initial_questions":
            return json.dumps({"questions": ["Возможна установка датчиков?", "Допустима остановка потока?"]})
        if stage == "analysis":
            return json.dumps(ANALYSIS, ensure_ascii=False)
        if stage == "selection":
            match = re.search(r"Допустимые ID: ([^\n]+)", prompt)
            assert match is not None
            allowed = [part.strip() for part in match.group(1).split(",") if part.strip()]
            self.catalog_id = allowed[0]
            return json.dumps(
                {
                    "selected": [
                        {
                            "id": self.catalog_id,
                            "reason": "Подходит по ограничениям задачи.",
                            "questions": ["Труба стальная?"],
                        }
                    ],
                    "ideas": self.selection_ideas,
                },
                ensure_ascii=False,
            )
        ids = _prompt_ids(prompt, stage)
        if stage == "application":
            result = self.app_handler(prompt, ids, attempt)
        elif stage == "critique":
            result = self.crit_handler(prompt, ids, attempt)
        else:
            raise AssertionError(f"неожиданная стадия: {stage}")
        if isinstance(result, str):
            return result
        return json.dumps(result, ensure_ascii=False)


def _run_worker(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    runner: WorkerBatchRunner,
) -> tuple[list[Any], Any]:
    messages: list[Any] = []
    lock = threading.Lock()

    def capture(message: Any) -> None:
        with lock:
            messages.append(message)

    monkeypatch.setattr(triz_gui_worker, "emit_model", capture)
    tmp_root = tmp_path / "tmp"
    request_id = "req-batches"
    request = AnalyzeRequest(
        id=request_id,
        task=TASK,
        retrieval_mode="lexical",
        max_cards=5,
        max_methods=4,
        tmp_dir=str(tmp_root / "job"),
    )
    session = triz_gui_worker.WorkerSession(
        request,
        runner_factory=lambda _tmp: runner,
        cards=triz_catalog.build_cards(),
        cache_dir=tmp_path / "cache",
        tmp_root=tmp_root,
        check_local_resources=False,
    )
    thread = threading.Thread(target=session.run, daemon=True)
    thread.start()
    handled = 0
    deadline = time.monotonic() + 20
    while thread.is_alive() and time.monotonic() < deadline:
        with lock:
            clarifications = [
                message for message in messages if isinstance(message, ClarificationMessage)
            ]
        if len(clarifications) > handled:
            current = clarifications[handled]
            handled += 1
            method = current.methods[0]
            ok = session.provide_answers(
                [
                    AnswerGroup(
                        id=method.id,
                        answers=[
                            AnswerItem(question=question, answer="Да")
                            for question in method.questions
                        ],
                    )
                ],
                round_no=current.round,
            )
            assert ok
        time.sleep(0.02)
    thread.join(timeout=20)
    assert not thread.is_alive()
    result_messages = [m for m in messages if isinstance(m, ResultMessage)]
    result = result_messages[0].result if result_messages else None
    return messages, result


def test_worker_partial_success_reports_counts_without_idea_labels(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    def app_handler(_prompt: str, ids: list[str], _attempt: int) -> dict[str, Any]:
        if ids == ["IDEA-002"]:
            return {"applications": []}
        return {"applications": [_app_item(cid) for cid in ids]}

    def crit_handler(_prompt: str, ids: list[str], _attempt: int) -> dict[str, Any]:
        assert "IDEA-002" not in ids
        return {"critiques": [_crit_item(cid) for cid in ids]}

    runner = WorkerBatchRunner(
        app_handler=app_handler,
        crit_handler=crit_handler,
        selection_ideas=[IDEA_MAGNETIC, IDEA_OPTICAL],
    )
    messages, result = _run_worker(tmp_path, monkeypatch, runner)
    assert not any(isinstance(m, ErrorMessage) for m in messages)
    assert result is not None
    assert [method.id for method in result.methods] == [runner.catalog_id, "IDEA-001"]
    assert result.selected_total == 3
    assert result.application_dropped == 1
    assert result.critique_dropped == 0
    app_meta = result.stage_meta["application"]
    assert app_meta.attempts == 2
    assert app_meta.retries == 1
    assert app_meta.total_attempts == 3
    assert app_meta.batches == 2
    assert app_meta.items_total == 3
    assert app_meta.items_passed == 2
    crit_meta = result.stage_meta["critique"]
    assert crit_meta.attempts == 1
    assert crit_meta.total_attempts == 1
    assert crit_meta.batches == 1
    assert crit_meta.items_total == 2
    assert crit_meta.items_passed == 2
    validate_catalog_references(result, triz_catalog.cards_by_id(triz_catalog.build_cards()))
    progress = [
        m.message
        for m in messages
        if getattr(m, "stage", None) is not None
        and getattr(m.stage, "value", "") == "application"
        and getattr(m, "state", None) is not None
        and getattr(m.state, "value", "") == "running"
    ]
    assert any("группа 1 из 2" in message for message in progress)
    assert any("группа 2 из 2" in message for message in progress)
    assert all("IDEA-" not in message for message in progress)


def test_worker_all_application_failed_gives_clear_russian_error(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    runner = WorkerBatchRunner(
        app_handler=lambda _prompt, _ids, _attempt: {"applications": []},
        crit_handler=lambda *_args: (_ for _ in ()).throw(AssertionError("critique не должен вызываться")),
    )
    messages, result = _run_worker(tmp_path, monkeypatch, runner)
    assert result is None
    errors = [m for m in messages if isinstance(m, ErrorMessage)]
    assert len(errors) == 1
    assert errors[0].code == "pipeline"
    assert errors[0].stage == "application"
    assert "Не удалось получить применимые решения" in errors[0].message
    assert "ни для одного из 1" in errors[0].message
    assert "IDEA-" not in errors[0].message
    assert len(runner.stage_calls) > 0
    assert runner.stage_calls["application"] == 2
    assert runner.prompts_for("critique") == []


def test_worker_all_critique_failed_gives_clear_russian_error(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    runner = WorkerBatchRunner(
        app_handler=lambda _prompt, ids, _attempt: {
            "applications": [_app_item(cid) for cid in ids]
        },
        crit_handler=lambda _prompt, _ids, _attempt: {"critiques": []},
    )
    messages, result = _run_worker(tmp_path, monkeypatch, runner)
    assert result is None
    errors = [m for m in messages if isinstance(m, ErrorMessage)]
    assert len(errors) == 1
    assert errors[0].code == "pipeline"
    assert errors[0].stage == "critique"
    assert "Не удалось получить проверенные решения" in errors[0].message
    assert "прошедших применение" in errors[0].message
    assert "IDEA-" not in errors[0].message
    assert runner.stage_calls["critique"] == 2


def test_worker_cancellation_and_network_error_not_swallowed(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    cancelled = WorkerBatchRunner(
        app_handler=lambda _prompt, _ids, _attempt: (_ for _ in ()).throw(
            triz_pipeline.PipelineCancelled("Отмена пользователем")
        ),
        crit_handler=lambda *_args: {},
    )
    messages, result = _run_worker(tmp_path / "cancel", monkeypatch, cancelled)
    assert result is None
    assert any(isinstance(m, CancelledMessage) for m in messages)
    assert not any(isinstance(m, ErrorMessage) for m in messages)

    network = WorkerBatchRunner(
        app_handler=lambda _prompt, _ids, _attempt: (_ for _ in ()).throw(
            triz_pipeline.LLMError("HTTP 429")
        ),
        crit_handler=lambda *_args: {},
    )
    messages2, result2 = _run_worker(tmp_path / "net", monkeypatch, network)
    assert result2 is None
    errors = [m for m in messages2 if isinstance(m, ErrorMessage)]
    assert len(errors) == 1
    assert errors[0].stage == "application"
    assert "ошибка вызова LLM: HTTP 429" in errors[0].message
    assert network.stage_calls["application"] == 1


# --------------------------------------------------------------- UI/contract
def test_gui_shows_partial_counts_without_internal_idea_labels(qtbot: Any) -> None:
    from local_ai_helpers import make_result
    from test_local_ai_gui import FakeBackend

    from triz_dss.ui.local_ai import LocalAITab

    holder = {"text": TASK}
    backend = FakeBackend()
    backend.auto_clarify = False
    tab = LocalAITab(lambda: holder["text"], backend=backend)
    qtbot.addWidget(tab)
    tab.start_analysis()
    request_id = backend.started[-1][0]
    result = make_result(task=TASK).model_copy(
        update={
            "selected_total": 3,
            "application_dropped": 1,
            "critique_dropped": 0,
        }
    )
    backend.emit_result(request_id, result)
    qtbot.waitUntil(
        lambda: tab._current_result is not None and not tab._running, timeout=5000
    )
    warning = tab.result_warning.text()
    assert not tab.result_warning.isHidden()
    assert "решений 2 из 3" in warning
    assert "отсеяно на применении: 1" in warning
    assert "на критике: 0" in warning
    assert "IDEA-" not in warning
    assert "Частичный результат: решений 2 из 3" in tab.analysis_label.text()
    assert "частично" in tab.stage_label.text().lower()


def test_contract_stage_meta_per_item_limits_and_aggregates() -> None:
    meta = StageMeta(
        attempts=2,
        retries=1,
        elapsed_seconds=1.0,
        total_attempts=8,
        batches=3,
        items_total=5,
        items_passed=4,
    )
    assert (meta.attempts, meta.retries) == (2, 1)
    assert (meta.total_attempts, meta.batches, meta.items_total, meta.items_passed) == (
        8,
        3,
        5,
        4,
    )
    with pytest.raises(ValueError):
        StageMeta(attempts=4, retries=3, elapsed_seconds=1.0)
    with pytest.raises(ValueError):
        StageMeta(
            attempts=2,
            retries=1,
            elapsed_seconds=1.0,
            total_attempts=2,
            batches=3,
            items_total=5,
            items_passed=5,
        )
    with pytest.raises(ValueError):
        StageMeta(
            attempts=2,
            retries=1,
            elapsed_seconds=1.0,
            total_attempts=6,
            batches=2,
            items_total=3,
            items_passed=4,
        )
    data = json.loads(make_result().model_dump_json())
    data["selected_total"] = 2
    data["application_dropped"] = 1
    data["critique_dropped"] = 0
    with pytest.raises(ValueError):
        LocalAIResult.model_validate(data)


def test_critique_batch_splits_to_single_on_output_limit_error(tmp_path: Path) -> None:
    ids = ["IDEA-001", "PH-001"]
    selection, selected_cards, card_map = _mixed_selection(ids)
    applications = {
        "applications": [_app_item(card_id) for card_id in ids]
    }
    attempts: list[list[str]] = []

    def critique_handler(_prompt: str, group_ids: list[str], _attempt: int) -> Any:
        attempts.append(group_ids)
        if len(group_ids) > 1:
            raise triz_pipeline.LLMError(
                "OpenCode Go: ответ обрезан по лимиту токенов."
            )
        return {"critiques": [_crit_item(card_id) for card_id in group_ids]}

    runner = BatchRunner(
        lambda _prompt, group_ids, _attempt: {
            "applications": [_app_item(card_id) for card_id in group_ids]
        },
        critique_handler,
    )
    critiques, meta = triz_pipeline.run_critique_stage(
        TASK_TEXT,
        ANALYSIS,
        selected_cards,
        selection,
        applications,
        card_map,
        runner,
        tmp_path,
        allow_partial=True,
    )
    assert [item["id"] for item in critiques["critiques"]] == ids
    assert attempts == [["IDEA-001", "PH-001"], ["IDEA-001"], ["PH-001"]]
    assert meta["attempts"] >= 1
    assert meta["total_attempts"] == 2
    assert meta["batches"] == 2


def test_application_reports_normalized_triz_principles() -> None:
    data = {
        "applications": [
            {
                "id": "PH-001",
                "steps": ["Шаг применения."],
                "confirmed": [],
                "hypotheses": ["Требует проверки."],
                "data_gaps": [],
                "triz_principles": [
                    "Принцип 1. Дробление",
                    "Обратить вред в пользу",
                    "выдуманный приём",
                    "Дробление",
                    "Посредник",
                    "Динамичность",
                ],
            }
        ]
    }
    validated = triz_pipeline.validate_applications(data, ["PH-001"])
    app = validated["applications"][0]
    assert app["triz_principles"] == [
        "Дробление",
        "Обратить вред в пользу",
        "Посредник",
    ]
    assert "выдуманный приём" not in app["triz_principles"]

    no_field = triz_pipeline.validate_applications(
        {
            "applications": [
                {
                    "id": "PH-001",
                    "steps": ["Шаг."],
                    "confirmed": [],
                    "hypotheses": ["Проверка."],
                    "data_gaps": [],
                }
            ]
        },
        ["PH-001"],
    )
    assert no_field["applications"][0]["triz_principles"] == []

    prompt = triz_pipeline.build_application_prompt(
        TASK_TEXT,
        ANALYSIS,
        [{"id": "PH-001", "name": "Метод", "kind": "mechanism", "source": "x", "status": "ok", "record": {}}],
        {"selected": [{"id": "PH-001", "reason": "Подходит.", "questions": []}]},
    )
    assert "triz_principles" in prompt and "Дробление" in prompt


def test_worker_recovers_missing_application_estimates_during_audit(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    def critique(prompt: str, ids: list[str], attempt: int) -> dict[str, Any]:
        assert "В preliminary_estimates обязательны все 8" in prompt
        scores = {
            key: {"value": 0.6, "rationale": "По описанию метода"}
            for key in triz_pipeline.ESTIMATE_CRITERIA
        }
        return {"critiques": [_crit_item(cid, preliminary_estimates=scores) for cid in ids]}

    runner = WorkerBatchRunner(
        app_handler=lambda prompt, ids, attempt: {
            "applications": [_app_item(cid, preliminary_estimates={}) for cid in ids]
        },
        crit_handler=critique,
    )
    _, result = _run_worker(tmp_path, monkeypatch, runner)
    assert result is not None
    assert len(result.methods[0].preliminary_scores) == 8
    assert result.methods[0].preliminary_scores["goal"].value == 0.6


def test_pending_questions_prioritize_unknown_steps_before_general_checks() -> None:
    questions = triz_pipeline._pending_method_questions({
        "steps": [
            {"text": "Подключить датчик.", "status": "met"},
            {"text": "Снять показания.", "status": "unknown"},
        ]
    })
    assert questions[0] == "Выполним ли шаг «Снять показания» в ваших условиях?"
    assert all("Подключить" not in q for q in questions)
    assert len(set(questions)) >= 2


@pytest.mark.parametrize("on_retry", [False, True])
def test_timeout_keeps_completed_applications_without_resending(tmp_path: Path, on_retry: bool) -> None:
    ids = ["PH-001", "PH-002"] if on_retry else ["PH-001", "PH-002", "PH-003"]
    selection, cards, card_map = _mixed_selection(ids)

    def application(prompt: str, group: list[str], attempt: int) -> dict[str, Any]:
        if attempt == 2 or group == ["PH-003"]:
            raise triz_pipeline.LLMTimeout("Тайм-аут запроса")
        return {"applications": [_app_item(i) for i in (group[:1] if on_retry else group)]}

    runner = BatchRunner(application, lambda *_: {})
    result, meta = triz_pipeline.run_application_stage(
        TASK_TEXT, ANALYSIS, cards, selection, card_map, runner, tmp_path, allow_partial=True,
    )
    assert [item["id"] for item in result["applications"]] == ids[:-1]
    assert len(runner.calls) == meta["total_attempts"] == 2
    assert "Тайм-аут" in str(meta["validation_errors"])


def test_timeout_in_first_batch_still_checks_other_methods(tmp_path: Path) -> None:
    selection, cards, card_map = _mixed_selection(["PH-001", "PH-002", "PH-003"])

    def application(prompt: str, group: list[str], attempt: int) -> dict[str, Any]:
        if "PH-001" in group:
            raise triz_pipeline.LLMTimeout("Тайм-аут запроса")
        return {"applications": [_app_item("PH-003")]}

    runner = BatchRunner(application, lambda *_: {})
    result, meta = triz_pipeline.run_application_stage(
        TASK_TEXT, ANALYSIS, cards, selection, card_map, runner, tmp_path, allow_partial=True,
    )
    assert [item["id"] for item in result["applications"]] == ["PH-003"]
    assert meta["failed_ids"] == ["PH-001", "PH-002"]
    assert len(runner.calls) == 2

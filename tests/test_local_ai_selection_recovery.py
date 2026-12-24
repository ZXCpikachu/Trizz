"""Регрессии recovery первичного selection: промпты, форма, сети, ID, отмена."""

from __future__ import annotations

import json
import re
import sys
from collections import Counter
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
from local_ai_helpers import TASK

from triz_dss.application.local_ai import (
    AnalyzeRequest,
    CancelledMessage,
    ErrorMessage,
    LocalAIResult,
    ProgressMessage,
    ResultMessage,
    StageMeta,
    TaskContextEdits,
    validate_catalog_references,
)

ANALYSIS = {
    "facts": ["в трубе течёт вода", "трубу нельзя вскрывать"],
    "unknowns": ["материал стенки", "доступ к поверхности"],
    "goal": "определить направление потока без вскрытия",
    "search_queries": ["направление потока воды в трубе"],
}
MINIMAL_IDEA = {
    "name": "Корреляционный акустический способ",
    "reason": "Не требует вскрытия трубы.",
    "steps": ["Установить два датчика на поверхности трубы."],
    "hypotheses": ["Акустический сигнал различим на фоне шума."],
    "verification": ["Проверить знак сдвига сигналов на контрольном участке."],
}


@pytest.fixture(scope="module")
def cards_by_id() -> dict[str, dict[str, Any]]:
    return triz_catalog.cards_by_id(triz_catalog.build_cards())


def _analysis() -> dict[str, Any]:
    return dict(ANALYSIS)


def _issued(cards_by_id: dict[str, dict[str, Any]]) -> list[dict[str, Any]]:
    return [cards_by_id["PH-001"], cards_by_id["PH-002"]]


def _ids_from_prompt(prompt: str, pattern: str) -> list[str]:
    match = re.search(pattern, prompt)
    assert match is not None, prompt[:400]
    return [part.strip() for part in match.group(1).split(",") if part.strip()]


# --------------------------------------------------------------------- pipeline
def test_selection_prompt_is_compact_and_allows_one_idea_with_catalog(
    cards_by_id: dict[str, dict[str, Any]],
) -> None:
    prompt = triz_pipeline.build_selection_prompt(
        "задача", _analysis(), _issued(cards_by_id), 4
    )
    assert "Компактная схема ответа" in prompt
    assert prompt.count("Компактная схема ответа") == 1
    assert "Пример корректного JSON" in prompt
    assert prompt.count("Пример корректного JSON") == 1
    assert '"selected":[]' in prompt
    assert "одна конкретная идея допустима и при непустом каталоге" in prompt
    assert "пустой selected запрещён" not in prompt
    assert "Не выдумывай ID каталога" in prompt
    assert "Допустимые ID: PH-001, PH-002" in prompt
    # В компактной схеме только минимальные поля по валидатору, без двух огромных схем.
    assert '"name":"название идеи"' in prompt
    assert '"steps":["шаг"]' in prompt
    assert '"hypotheses":["что проверить"]' in prompt
    assert '"verification":["как проверить"]' in prompt
    assert "preliminary_estimates" not in prompt
    assert "IDEA-001" not in prompt
    empty_prompt = triz_pipeline.build_selection_prompt(
        "задача", _analysis(), [], 4
    )
    assert "Каталог пуст" in empty_prompt
    assert "Допустимые ID:" not in empty_prompt
    assert '"selected":[]' in empty_prompt


def test_pipeline_second_attempt_uses_targeted_recovery_prompt(
    cards_by_id: dict[str, dict[str, Any]], tmp_path: Path
) -> None:
    calls: list[tuple[str, int, str]] = []

    def runner(prompt: str, stage: str, attempt: int) -> str:
        calls.append((stage, attempt, prompt))
        if attempt == 1:
            return json.dumps({"selected": []}, ensure_ascii=False)
        return json.dumps(
            {"selected": [], "ideas": [MINIMAL_IDEA]}, ensure_ascii=False
        )

    task_text = (
        "Как определить направление воды в трубе, не вскрывая её?"
        "\n\nПравки пользователя (приоритетнее предложений модели):\n"
        "- цель: определить направление без вскрытия\n"
        "- снято/исключено пользователем: object"
    )
    selection, meta, selected_cards = triz_pipeline.run_selection_stage(
        task_text,
        _analysis(),
        _issued(cards_by_id),
        cards_by_id,
        4,
        runner,
        tmp_path,
        repeated=False,
    )
    assert [(stage, attempt) for stage, attempt, _ in calls] == [
        ("selection", 1),
        ("selection", 2),
    ]
    first_prompt = calls[0][2]
    recovery_prompt = calls[1][2]
    assert "Компактная схема ответа" in first_prompt
    assert recovery_prompt != first_prompt
    assert len(recovery_prompt) < len(first_prompt)
    assert "Короткий повтор выбора после пустого ответа" in recovery_prompt
    assert "Как определить направление воды в трубе" in recovery_prompt
    assert "Правки пользователя" in recovery_prompt
    assert "определить направление без вскрытия" in recovery_prompt
    assert "object" in recovery_prompt
    assert "Допустимые ID: PH-001, PH-002" in recovery_prompt
    assert "ideas" in recovery_prompt
    assert "name" in recovery_prompt and "steps" in recovery_prompt
    assert "hypotheses" in recovery_prompt and "verification" in recovery_prompt
    assert "Не выдумывай ID" in recovery_prompt
    assert meta["attempts"] == 2 and meta["retries"] == 1
    assert meta["validation_errors"] == [
        "попытка 1: selected: ожидался непустой список"
    ]
    assert len(selection["selected"]) == 1
    idea = selection["selected"][0]
    assert idea["id"] == "IDEA-001"
    assert idea["origin"] == "model"
    assert idea["name"] == MINIMAL_IDEA["name"]
    assert selected_cards[0]["id"] == "IDEA-001"
    assert selected_cards[0]["kind"] == "idea"


def test_pipeline_accepts_minimal_idea_with_nonempty_catalog(
    cards_by_id: dict[str, dict[str, Any]], tmp_path: Path
) -> None:
    calls: list[int] = []

    def runner(prompt: str, stage: str, attempt: int) -> str:
        calls.append(attempt)
        return json.dumps(
            {"selected": [], "ideas": [MINIMAL_IDEA]}, ensure_ascii=False
        )

    selection, meta, selected_cards = triz_pipeline.run_selection_stage(
        "задача",
        _analysis(),
        _issued(cards_by_id),
        cards_by_id,
        4,
        runner,
        tmp_path,
    )
    assert calls == [1]
    assert meta["attempts"] == 1
    assert selection["selected"][0]["id"] == "IDEA-001"
    assert selected_cards[0]["source"] == triz_pipeline.MODEL_IDEA_SOURCE
    # Минимальные поля идеи прошли валидатор; необязательные списки пусты.
    item = selection["selected"][0]
    assert item["confirmed"] == [] and item["resources"] == []
    assert item["preliminary_estimates"] == {}


def test_pipeline_shape_diagnostics_are_distinct_and_safe(
    cards_by_id: dict[str, dict[str, Any]],
) -> None:
    allowed = {"PH-001", "PH-002"}
    cases = (
        ({}, "selected: поле отсутствует"),
        ({"selected": None}, "selected: ожидался массив, получен null"),
        ({"selected": "SECRET-RAW-VALUE"}, "selected: ожидался массив, получен строка"),
        ({"selected": 123}, "selected: ожидался массив, получен число"),
        ({"selected": {}}, "selected: ожидался массив, получен объект"),
        ({"selected": []}, "selected: ожидался непустой список"),
        (
            {"selected": [], "ideas": "SECRET-RAW-VALUE"},
            "ideas: ожидался массив, получен строка",
        ),
        (
            {"selected": [], "ideas": None},
            "ideas: ожидался массив, получен null",
        ),
    )
    for payload, expected in cases:
        with pytest.raises(triz_pipeline.ValidationError) as exc_info:
            triz_pipeline.validate_selection_working(payload, allowed, 4)
        message = str(exc_info.value)
        assert expected in message
        assert "SECRET-RAW-VALUE" not in message
    # Отсутствующие необязательные поля идеи допустимы, но неверный тип — нет.
    with pytest.raises(triz_pipeline.ValidationError) as exc_info:
        triz_pipeline.validate_selection_working(
            {
                "selected": [],
                "ideas": [{"name": "Идея", "reason": "Причина", "steps": ["шаг"],
                           "hypotheses": "SECRET-RAW-VALUE", "verification": ["проверка"]}],
            },
            allowed,
            4,
        )
    assert "ideas[0].hypotheses: ожидался массив, получен строка" in str(exc_info.value)
    assert "SECRET-RAW-VALUE" not in str(exc_info.value)
    with pytest.raises(triz_pipeline.ValidationError) as exc_info:
        triz_pipeline.validate_selection_working(
            {
                "selected": [],
                "ideas": [{"name": "Идея", "reason": "Причина", "steps": [],
                           "hypotheses": ["проверить"], "verification": ["проверка"]}],
            },
            allowed,
            4,
        )
    assert "ideas[0].steps: пустой массив" in str(exc_info.value)


def test_pipeline_invented_id_error_is_safe_and_not_empty_fallback(
    cards_by_id: dict[str, dict[str, Any]], tmp_path: Path
) -> None:
    calls: list[int] = []

    def runner(prompt: str, stage: str, attempt: int) -> str:
        calls.append(attempt)
        return json.dumps(
            {
                "selected": [
                    {
                        "id": "SECRET-RAW-ID",
                        "reason": "x",
                        "questions": ["Труба стальная?"],
                    }
                ]
            },
            ensure_ascii=False,
        )

    with pytest.raises(triz_pipeline.StageError) as exc_info:
        triz_pipeline.run_selection_stage(
            "задача",
            _analysis(),
            _issued(cards_by_id),
            cards_by_id,
            4,
            runner,
            tmp_path,
        )
    message = str(exc_info.value)
    assert calls == [1, 2]
    assert "ID отсутствует среди выданных карточек" in message
    assert "SECRET-RAW-ID" not in message
    assert not triz_pipeline.is_empty_selection_failure(exc_info.value)


def test_pipeline_primary_empty_two_attempts_clear_error(
    cards_by_id: dict[str, dict[str, Any]], tmp_path: Path
) -> None:
    calls: list[tuple[int, str]] = []

    def runner(prompt: str, stage: str, attempt: int) -> str:
        calls.append((attempt, prompt))
        return json.dumps({"selected": []}, ensure_ascii=False)

    with pytest.raises(triz_pipeline.StageError) as exc_info:
        triz_pipeline.run_selection_stage(
            "задача\n\nПравки пользователя:\n- цель: моя цель",
            _analysis(),
            _issued(cards_by_id),
            cards_by_id,
            4,
            runner,
            tmp_path,
        )
    error = exc_info.value
    assert error.stage == "selection" and error.attempts == 2
    assert error.message if hasattr(error, "message") else str(error)
    assert "Не удалось получить решения" in str(error)
    assert "selected:" not in str(error)
    assert triz_pipeline.is_empty_selection_failure(error)
    assert len(calls) == 2
    assert "Правки пользователя" in calls[1][1]
    assert calls[1][1] != calls[0][1]


# --------------------------------------------------------------------- worker
class RecoveryRunner:
    def __init__(self, mode: str) -> None:
        self.mode = mode
        self.prompts: list[tuple[str, int, str]] = []
        self.stage_calls: Counter[str] = Counter()

    def __call__(self, prompt: str, stage: str, attempt: int) -> str:
        if "Дополнительные независимые идеи" in prompt:
            return json.dumps({"ideas": []}, ensure_ascii=False)
        self.prompts.append((stage, attempt, prompt))
        self.stage_calls[stage] += 1
        if stage == "initial_questions":
            return json.dumps({"questions": ["Возможна установка датчиков?", "Допустима остановка потока?"]})
        if stage == "analysis":
            return json.dumps(_analysis(), ensure_ascii=False)
        if stage == "selection":
            if self.mode == "screenshot_idea":
                if attempt in {1, 2}:
                    return json.dumps({"selected": []}, ensure_ascii=False)
                return json.dumps(MINIMAL_IDEA, ensure_ascii=False)
            if self.mode in {"idea_first", "idea_empty_catalog"}:
                return json.dumps(
                    {"selected": [], "ideas": [MINIMAL_IDEA]}, ensure_ascii=False
                )
            if self.mode == "recovery_invalid":
                if attempt in {1, 2}:
                    return json.dumps({"selected": []}, ensure_ascii=False)
                return json.dumps(
                    {"selected": [], "ideas": [MINIMAL_IDEA]}, ensure_ascii=False
                )
            if self.mode == "network_first":
                raise triz_pipeline.LLMError(
                    "DeepSeek API: превышен лимит запросов (HTTP 429). Повторите позже."
                )
            if self.mode == "network_recovery":
                if attempt in {1, 2}:
                    return json.dumps({"selected": []}, ensure_ascii=False)
                raise triz_pipeline.LLMError("сетевая ошибка при запросе стадии.")
            if self.mode == "cancel_first":
                raise triz_pipeline.PipelineCancelled("Запуск остановлен пользователем")
            if self.mode == "cancel_recovery":
                if attempt in {1, 2}:
                    return json.dumps({"selected": []}, ensure_ascii=False)
                raise triz_pipeline.PipelineCancelled("Запуск остановлен пользователем")
            if self.mode == "invented_id":
                return json.dumps(
                    {
                        "selected": [
                            {
                                "id": "SECRET-RAW-ID",
                                "reason": "x",
                                "questions": ["Труба стальная?"],
                            }
                        ]
                    },
                    ensure_ascii=False,
                )
            raise AssertionError(f"неизвестный режим selection: {self.mode}")
        if stage == "application":
            ids = _ids_from_prompt(prompt, r"Для каждой карточки из списка \(([^)]+)\)")
            return json.dumps(
                {
                    "applications": [
                        {
                            "id": card_id,
                            "essence": "Суть применения.",
                            "steps": ["Шаг применения."],
                            "confirmed": [],
                            "hypotheses": ["Требует проверки."],
                            "data_gaps": [],
                            "preliminary_estimates": {
                                "goal": {"value": 0.7, "rationale": "Предварительно."}
                            },
                        }
                        for card_id in ids
                    ]
                },
                ensure_ascii=False,
            )
        if stage == "critique":
            ids = _ids_from_prompt(prompt, r"Для каждого ID из списка \(([^)]+)\)")
            return json.dumps(
                {
                    "critiques": [
                        {
                            "id": card_id,
                            "verdict": "conditional",
                            "conditions_met": [],
                            "conditions_unclear": ["Материал стенки."],
                            "contraindications_triggered": [],
                            "critique": "Нужна проверка.",
                            "verification": ["Проверить на стенде."],
                        }
                        for card_id in ids
                    ]
                },
                ensure_ascii=False,
            )
        raise AssertionError(f"неожиданная стадия: {stage}")

    def prompts_for(self, stage: str) -> list[str]:
        return [prompt for name, _attempt, prompt in self.prompts if name == stage]


def _run_worker(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    runner: RecoveryRunner,
    *,
    cards: list[dict[str, Any]],
    user_edits: TaskContextEdits | None = None,
) -> tuple[Any, list[Any], LocalAIResult | None]:
    messages: list[Any] = []
    monkeypatch.setattr(triz_gui_worker, "emit_model", messages.append)
    tmp_root = tmp_path / "tmp"
    request = AnalyzeRequest(
        id=f"req-{runner.mode}",
        task=TASK,
        retrieval_mode="lexical",
        max_cards=3,
        max_methods=2,
        tmp_dir=str(tmp_root / "job"),
        user_edits=user_edits,
    )
    session = triz_gui_worker.WorkerSession(
        request,
        runner_factory=lambda _tmp: runner,
        cards=cards,
        cache_dir=tmp_path / "cache",
        tmp_root=tmp_root,
        check_local_resources=False,
    )
    def capture(message: Any) -> None:
        messages.append(message)
        if isinstance(message, triz_gui_worker.ClarificationMessage):
            assert session.provide_continue(finish=True)

    monkeypatch.setattr(triz_gui_worker, "emit_model", capture)
    session.run()
    result_messages = [m for m in messages if isinstance(m, ResultMessage)]
    result = result_messages[0].result if result_messages else None
    return session, messages, result


def test_worker_screenshot_two_empty_then_one_flat_idea_recovery(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    cards_by_id = triz_catalog.cards_by_id(triz_catalog.build_cards())
    cards = [cards_by_id["PH-001"], cards_by_id["PH-002"]]
    runner = RecoveryRunner("screenshot_idea")
    edits = TaskContextEdits(
        values={"goal": "пользовательская цель", "constraints": "не вскрывать"},
        suppressed=["object"],
    )
    session, messages, result = _run_worker(
        tmp_path, monkeypatch, runner, cards=cards, user_edits=edits
    )
    assert not any(isinstance(m, ErrorMessage) for m in messages)
    assert result is not None
    assert result.methods[0].id == "IDEA-001"
    assert result.methods[0].origin == "model"
    assert result.methods[0].name == MINIMAL_IDEA["name"]
    assert result.methods[0].reason == MINIMAL_IDEA["reason"]
    assert result.methods[0].steps == ["Шаг применения."]
    validate_catalog_references(result, cards_by_id)
    # Метаданные: 2 обычные попытки + 1 ограниченный recovery-запрос.
    meta = result.stage_meta["selection"]
    assert (meta.attempts, meta.retries, meta.recovery_attempts) == (3, 2, 1)
    assert len(runner.prompts_for("selection")) == 3
    first, second, third = runner.prompts_for("selection")
    assert first != second != third
    assert "Компактная схема ответа" in first
    assert "Короткий повтор выбора после пустого ответа" in second
    assert "Правки пользователя" in second and "пользовательская цель" in second
    assert "object" in second
    assert "ideas" in second and "Допустимые ID: PH-001, PH-002" in second
    # Третий запрос — плоская схема одной идеи без selected.
    assert "selected" not in third
    assert '"name":"название идеи"' in third
    assert '"steps":["шаг"]' in third
    assert '"hypotheses":["что проверить"]' in third
    assert '"verification":["как проверить"]' in third
    assert "Правки пользователя" in third and "пользовательская цель" in third
    assert "object" in third
    progress = [
        m
        for m in messages
        if isinstance(m, ProgressMessage)
        and m.stage.value == "selection"
        and m.state.value == "done"
    ]
    assert progress and progress[-1].attempts == 3
    assert "независимая идея" in progress[-1].message.lower()
    assert not (tmp_path / "tmp" / "job").exists()
    assert session.finished.is_set()


def test_worker_idea_first_reaches_result_with_nonempty_and_empty_catalog(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    cards_by_id = triz_catalog.cards_by_id(triz_catalog.build_cards())
    nonempty = [cards_by_id["PH-001"], cards_by_id["PH-002"]]
    for case, cards in (("nonempty", nonempty), ("empty", [])):
        sub = tmp_path / case
        runner = RecoveryRunner(
            "idea_first" if cards else "idea_empty_catalog"
        )
        _session, messages, result = _run_worker(
            sub, monkeypatch, runner, cards=cards
        )
        assert not any(isinstance(m, ErrorMessage) for m in messages)
        assert result is not None
        assert result.methods[0].origin == "model"
        assert result.methods[0].name == MINIMAL_IDEA["name"]
        validate_catalog_references(result, cards_by_id)
        selection_prompt = runner.prompts_for("selection")[0]
        if cards:
            assert "Допустимые ID: PH-001, PH-002" in selection_prompt
            assert '"selected":[]' in selection_prompt
        else:
            assert "Допустимые ID:" not in selection_prompt
            assert "Каталог пуст" in selection_prompt
        assert len(runner.prompts_for("selection")) == 1
        assert result.stage_meta["selection"].attempts == 1
        assert result.stage_meta["selection"].recovery_attempts == 0


def test_worker_recovery_invalid_flat_answer_gives_clear_russian_error(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    cards_by_id = triz_catalog.cards_by_id(triz_catalog.build_cards())
    cards = [cards_by_id["PH-001"]]
    runner = RecoveryRunner("recovery_invalid")
    session, messages, result = _run_worker(tmp_path, monkeypatch, runner, cards=cards)
    assert result is None
    errors = [m for m in messages if isinstance(m, ErrorMessage)]
    assert len(errors) == 1
    assert errors[0].code == "pipeline"
    assert errors[0].stage == "selection"
    assert errors[0].message == triz_pipeline.NO_SOLUTIONS_MESSAGE
    assert "selected:" not in errors[0].message
    assert "IDEA" not in errors[0].message
    assert len(runner.prompts_for("selection")) == 3
    assert "selected" not in runner.prompts_for("selection")[2]
    assert not (tmp_path / "tmp" / "job").exists()
    assert session.finished.is_set()


def test_worker_network_error_and_id_error_are_not_substituted(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    cards_by_id = triz_catalog.cards_by_id(triz_catalog.build_cards())
    cards = [cards_by_id["PH-001"]]

    # Сетевая ошибка на первом запросе: без recovery и без подмены решений.
    runner = RecoveryRunner("network_first")
    _session, messages, result = _run_worker(
        tmp_path / "first", monkeypatch, runner, cards=cards
    )
    assert result is None
    errors = [m for m in messages if isinstance(m, ErrorMessage)]
    assert len(errors) == 1 and errors[0].code == "pipeline"
    assert "HTTP 429" in errors[0].message
    assert len(runner.prompts_for("selection")) == 1
    assert triz_pipeline.NO_SOLUTIONS_MESSAGE not in errors[0].message

    # Сетевая ошибка в ограниченном recovery не превращается в «нет решений».
    runner2 = RecoveryRunner("network_recovery")
    _session2, messages2, result2 = _run_worker(
        tmp_path / "recovery", monkeypatch, runner2, cards=cards
    )
    assert result2 is None
    errors2 = [m for m in messages2 if isinstance(m, ErrorMessage)]
    assert len(errors2) == 1
    assert "сетевая ошибка" in errors2[0].message
    assert errors2[0].message != triz_pipeline.NO_SOLUTIONS_MESSAGE
    assert len(runner2.prompts_for("selection")) == 3

    # Выдуманный ID: понятная безопасная диагностика без сырого ID и без idea-recovery.
    runner3 = RecoveryRunner("invented_id")
    _session3, messages3, result3 = _run_worker(
        tmp_path / "id", monkeypatch, runner3, cards=cards
    )
    assert result3 is None
    errors3 = [m for m in messages3 if isinstance(m, ErrorMessage)]
    assert len(errors3) == 1
    assert "ID отсутствует среди выданных карточек" in errors3[0].message
    assert "SECRET-RAW-ID" not in errors3[0].message
    assert "IDEA" not in errors3[0].message
    assert len(runner3.prompts_for("selection")) == 2


def test_worker_cancellation_first_and_during_recovery(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    cards_by_id = triz_catalog.cards_by_id(triz_catalog.build_cards())
    cards = [cards_by_id["PH-001"]]
    for mode in ("cancel_first", "cancel_recovery"):
        runner = RecoveryRunner(mode)
        session, messages, result = _run_worker(
            tmp_path / mode, monkeypatch, runner, cards=cards
        )
        assert result is None
        assert not any(isinstance(m, ErrorMessage) for m in messages)
        cancelled = [m for m in messages if isinstance(m, CancelledMessage)]
        assert len(cancelled) == 1
        assert session.finished.is_set()
        assert len(runner.prompts_for("selection")) == (1 if mode == "cancel_first" else 3)


def test_contract_metadata_limits_for_recovery() -> None:
    ok = StageMeta(attempts=3, retries=2, elapsed_seconds=1.0, recovery_attempts=1)
    assert ok.recovery_attempts == 1
    with pytest.raises(ValueError):
        StageMeta(attempts=4, retries=3, elapsed_seconds=1.0)
    with pytest.raises(ValueError):
        StageMeta(attempts=1, retries=0, elapsed_seconds=1.0, recovery_attempts=2)
    progress = ProgressMessage(
        id="req-1", stage="selection", state="done", message="Готово", attempts=3
    )
    assert progress.attempts == 3
    with pytest.raises(ValueError):
        ProgressMessage(
            id="req-1", stage="selection", state="done", message="Готово", attempts=4
        )


def test_selection_limit_covers_catalog_and_extra_ideas(
    cards_by_id: dict[str, dict[str, Any]], tmp_path: Path
) -> None:
    def runner(prompt: str, stage: str, attempt: int) -> str:
        return json.dumps({
            "selected": [
                {"id": "PH-001", "reason": "Проверка", "questions": ["Труба доступна?"]}
            ],
            "ideas": [MINIMAL_IDEA],
        })

    result, _, cards = triz_pipeline.run_selection_stage(
        "задача", _analysis(), _issued(cards_by_id), cards_by_id, 1, runner, tmp_path
    )
    assert [item["id"] for item in result["selected"]] == ["PH-001"]
    assert [card["id"] for card in cards] == ["PH-001"]

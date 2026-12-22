"""Контракт, рекомендации, рейтинг и worker-сессия локального ИИ (без сети и модели)."""

from __future__ import annotations

import json
import sys
import threading
import time
from pathlib import Path
from typing import Any

import pytest
from pydantic import ValidationError

ROOT = Path(__file__).resolve().parent.parent
TESTS = Path(__file__).resolve().parent
if str(TESTS) not in sys.path:
    sys.path.insert(0, str(TESTS))
for _path in (ROOT / "tools", ROOT / "src", ROOT / ".deps"):
    if str(_path) not in sys.path:
        sys.path.insert(0, str(_path))

import triz_catalog
from local_ai_helpers import (
    TASK,
    FakeProcedureRunner,
    make_clarification,
    make_result,
    make_result_message,
)

from triz_dss.application.local_ai import (
    AnalyzeRequest,
    AnswerGroup,
    AnswerItem,
    AnswersRequest,
    CancelledMessage,
    ClarificationMessage,
    ConstraintStatus,
    ErrorMessage,
    LocalAIResult,
    MethodResult,
    ProgressMessage,
    RecommendationStatus,
    ResultMessage,
    StageMeta,
    build_method_ratings,
    determine_winner,
    evaluate_recommendation,
    parse_worker_message,
    task_digest,
    validate_catalog_references,
)
from triz_dss.engine.ranking import DEFAULT_WEIGHTS, rank


def test_worker_message_roundtrip_and_stage_validation() -> None:
    result_message = make_result_message("req-1")
    parsed = parse_worker_message(result_message.model_dump_json())
    assert isinstance(parsed, ResultMessage)
    assert parsed.result.methods[0].name == make_result().methods[0].name

    clarification = make_clarification("req-1")
    parsed_clarification = parse_worker_message(clarification.model_dump_json())
    assert isinstance(parsed_clarification, ClarificationMessage)
    assert parsed_clarification.stage.value == "clarification"

    progress = ProgressMessage(
        id="req-1", stage="analysis", state="done", message="Готово", attempts=1, elapsed_seconds=1.0
    )
    assert parse_worker_message(progress.model_dump_json()).type == "progress"
    cancelled = parse_worker_message(CancelledMessage(id="req-1").model_dump_json())
    assert isinstance(cancelled, CancelledMessage)
    error = parse_worker_message(
        ErrorMessage(id="req-1", stage="analysis", code="llm", message="ошибка").model_dump_json()
    )
    assert isinstance(error, ErrorMessage)

    with pytest.raises(ValidationError):
        ProgressMessage(id="req-1", stage="result", state="done", message="нельзя")
    with pytest.raises(ValidationError):
        ProgressMessage(id="req-1", stage="application", state="waiting", message="нельзя")
    with pytest.raises(ValidationError):
        ClarificationMessage(
            id="req-1",
            stage="analysis",
            goal="цель",
            analysis=make_clarification().analysis,
            methods=make_clarification().methods,
        )
    with pytest.raises(ValidationError):
        StageMeta(attempts=2, retries=0, elapsed_seconds=1.0)
    with pytest.raises(ValidationError):
        ErrorMessage(id="req-1", stage="неизвестная", code="pipeline", message="ошибка")
    with pytest.raises(ValueError):
        parse_worker_message('{"type":"unknown","id":"1"}')


def test_contract_rejects_extra_fields_and_model_scores() -> None:
    data = json.loads(make_result().model_dump_json())
    data["methods"][0]["score"] = 99.0
    with pytest.raises(ValidationError):
        LocalAIResult.model_validate(data)
    data = json.loads(make_result().model_dump_json())
    data["methods"][0]["name"] = "Выдуманное моделью название"
    data["methods"][1]["id"] = "PH-001"
    with pytest.raises(ValidationError):
        LocalAIResult.model_validate(data)
    data = json.loads(make_result().model_dump_json())
    data["offline"] = False
    with pytest.raises(ValidationError):
        LocalAIResult.model_validate(data)
    data = json.loads(make_result().model_dump_json())
    del data["stage_meta"]["critique"]
    with pytest.raises(ValidationError):
        LocalAIResult.model_validate(data)
    with pytest.raises(ValidationError):
        MethodResult.model_validate(
            {**make_result().methods[0].model_dump(), "confidence": 0.9}
        )
    with pytest.raises(ValidationError):
        ProgressMessage.model_validate(
            {
                "type": "progress",
                "id": "req-1",
                "stage": "analysis",
                "state": "done",
                "message": "x",
                "score": 1,
            }
        )


def test_validate_catalog_references_uses_catalog_only() -> None:
    cards = {card["id"]: card for card in triz_catalog.build_cards()}
    result = make_result()
    validate_catalog_references(result, cards)
    tampered = result.model_copy(
        update={
            "methods": [
                result.methods[0].model_copy(update={"name": "Подмена названия"}),
                result.methods[1],
            ]
        }
    )
    with pytest.raises(ValueError, match="name"):
        validate_catalog_references(tampered, cards)
    tampered_source = result.model_copy(
        update={
            "methods": [
                result.methods[0].model_copy(update={"source": "http://example.invalid"}),
                result.methods[1],
            ]
        }
    )
    with pytest.raises(ValueError, match="source"):
        validate_catalog_references(tampered_source, cards)
    not_issued = result.model_copy(
        update={
            "retrieval": result.retrieval.model_copy(update={"issued_ids": ["PH-001"]}),
        }
    )
    with pytest.raises(ValueError, match="не входил"):
        validate_catalog_references(not_issued, cards)


def test_request_models_validate_answers_and_limits() -> None:
    request = AnalyzeRequest(id="req-1", task="  задача  ", tmp_dir="x")
    assert request.task == "задача"
    with pytest.raises(ValidationError):
        AnalyzeRequest(id="req-1", task="   ", tmp_dir="x")
    with pytest.raises(ValidationError):
        AnalyzeRequest(id="req-1", task="задача", tmp_dir="x", max_cards=100)
    answers = AnswersRequest(
        id="req-1",
        answers=[AnswerGroup(id="PH-001", answers=[AnswerItem(question="вопрос?", answer="")])],
    )
    assert answers.answers[0].answers[0].answer == ""
    with pytest.raises(ValidationError):
        AnswerItem(question="вопрос?", answer="x" * 2001)


def test_recommendation_rules_for_manual_constraints_and_critique() -> None:
    status, text = evaluate_recommendation("supported", ConstraintStatus.violated)
    assert status is RecommendationStatus.excluded and "нарушены" in text.lower()
    status, text = evaluate_recommendation("not_applicable", ConstraintStatus.satisfied)
    assert status is RecommendationStatus.not_recommended and "критик" in text.lower()
    status, text = evaluate_recommendation("supported", ConstraintStatus.unchecked)
    assert status is RecommendationStatus.not_recommended and "не проверены" in text
    status, _ = evaluate_recommendation("conditional", ConstraintStatus.satisfied)
    assert status is RecommendationStatus.recommended
    status, _ = evaluate_recommendation("supported", ConstraintStatus.satisfied)
    assert status is RecommendationStatus.recommended
    # Нарушение ограничений исключает даже при supported/not_applicable.
    status, _ = evaluate_recommendation("not_applicable", ConstraintStatus.violated)
    assert status is RecommendationStatus.excluded


def test_rating_unknown_is_none_not_zero_and_matches_rank() -> None:
    methods = make_result().methods
    rows = build_method_ratings(
        methods,
        {"PH-001": ConstraintStatus.satisfied, "PH-002": ConstraintStatus.satisfied},
        {},
    )
    by_id = {row.method_id: row for row in rows}
    assert by_id["PH-001"].rating.score is None
    assert by_id["PH-001"].rating.completeness == 0.0
    assert by_id["PH-001"].rating.coverage == 0.0
    assert not by_id["PH-001"].complete

    # Неизвестные критерии не подменяются нулём: балл совпадает с rank().
    partial = {"goal": 0.8, "constraints": 0.5, "risks": 0.25}
    rows = build_method_ratings(methods[:1], {"PH-001": ConstraintStatus.satisfied}, {"PH-001": partial})
    row = rows[0]
    expected = rank({name: partial.get(name) for name in DEFAULT_WEIGHTS}, DEFAULT_WEIGHTS)
    assert row.rating.score == pytest.approx(expected.score)
    assert row.rating.coverage == pytest.approx(expected.coverage)
    assert row.rating.completeness == pytest.approx(3 / 8)
    assert not row.complete
    assert row.rating.score is not None and row.rating.score > 0

    # Инверсия минимизируемых критериев выполняется только в rank().
    # Для ресурсоёмкости, сложности и рисков 0 — хорошо (минимум затрат/риска).
    good = {
        name: (0.0 if name in {"resources", "complexity", "risks"} else 1.0)
        for name in DEFAULT_WEIGHTS
    }
    bad_risk = dict(good, risks=1.0)  # 1 — максимальный риск (плохо)
    good_risk = dict(good, risks=0.0)
    high = build_method_ratings(methods[:1], {"PH-001": ConstraintStatus.satisfied}, {"PH-001": good_risk})[0]
    low = build_method_ratings(methods[:1], {"PH-001": ConstraintStatus.satisfied}, {"PH-001": bad_risk})[0]
    assert high.rating.score is not None and low.rating.score is not None
    assert high.rating.score == pytest.approx(100.0)
    assert low.rating.score == pytest.approx(95.0)
    assert high.rating.score > low.rating.score


def test_winner_requires_complete_comparable_recommended_ratings() -> None:
    methods = make_result().methods
    constraints = {"PH-001": ConstraintStatus.satisfied, "PH-002": ConstraintStatus.satisfied}

    def scores(goal: float, other: float) -> dict[str, float | None]:
        return {name: (goal if name == "goal" else other) for name in DEFAULT_WEIGHTS}

    full = {"PH-001": scores(0.9, 0.8), "PH-002": scores(0.4, 0.4)}
    rows = build_method_ratings(methods, constraints, full)
    winner, text = determine_winner(rows)
    assert winner == "PH-001" and "Победитель: " in text
    assert rows[0].method_id == "PH-001"

    # Неполные оценки: победитель не объявляется.
    incomplete = {"PH-001": {**scores(0.9, 0.8), "risks": None}, "PH-002": scores(0.4, 0.4)}
    rows = build_method_ratings(methods, constraints, incomplete)
    winner, text = determine_winner(rows)
    assert winner is None and "неполные" in text

    # Отклонённые критикой не участвуют в выборе победителя, даже с полными баллами.
    rejected = [method.model_copy(update={"verdict": "not_applicable"}) for method in methods]
    rows = build_method_ratings(
        rejected,
        constraints,
        {"PH-001": scores(1.0, 1.0), "PH-002": scores(1.0, 1.0)},
    )
    winner, text = determine_winner(rows)
    assert winner is None and "нет рекомендованных" in text
    # Непроверенные ограничения не рекомендуются и не дают победителя.
    rows = build_method_ratings(methods, {}, full)
    assert all(row.status is not RecommendationStatus.recommended for row in rows)
    winner, text = determine_winner(rows)
    assert winner is None and "нет рекомендованных" in text

    # Равные полные баллы: победитель не объявляется.
    tie = {"PH-001": scores(0.7, 0.7), "PH-002": scores(0.7, 0.7)}
    both_ok = [methods[0], methods[1].model_copy(update={"verdict": "conditional"})]
    rows = build_method_ratings(both_ok, constraints, tie)
    winner, text = determine_winner(rows)
    assert winner is None and "равные" in text

    # Сортировка: рекомендованные выше, внутри — по убыванию балла, исключённые внизу.
    rows = build_method_ratings(
        methods,
        {"PH-001": ConstraintStatus.violated, "PH-002": ConstraintStatus.satisfied},
        {"PH-001": scores(1.0, 1.0), "PH-002": scores(0.3, 0.3)},
    )
    assert [row.method_id for row in rows] == ["PH-002", "PH-001"]
    assert rows[-1].status is RecommendationStatus.excluded


def test_worker_session_pause_answers_and_cleanup(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    import triz_gui_worker

    cards = triz_catalog.build_cards()
    cards_by_id = {card["id"]: card for card in cards}
    tmp_root = tmp_path / "tmp"
    request = AnalyzeRequest(
        id="req-42",
        task=TASK,
        retrieval_mode="lexical",
        max_cards=5,
        max_methods=2,
        tmp_dir=str(tmp_root / "job-1"),
    )
    runner = FakeProcedureRunner()
    messages: list[Any] = []
    lock = threading.Lock()

    def capture(message: Any) -> None:
        with lock:
            messages.append(message)

    monkeypatch.setattr(triz_gui_worker, "emit_model", capture)
    session = triz_gui_worker.WorkerSession(
        request,
        runner_factory=lambda _tmp: runner,
        cards=cards,
        cache_dir=tmp_path / "cache",
        tmp_root=tmp_root,
        check_local_resources=False,
    )
    thread = threading.Thread(target=session.run, daemon=True)
    thread.start()
    deadline = time.monotonic() + 10
    clarification: ClarificationMessage | None = None
    while time.monotonic() < deadline:
        with lock:
            for message in messages:
                if isinstance(message, ClarificationMessage):
                    clarification = message
        if clarification is not None:
            break
        time.sleep(0.02)
    assert clarification is not None
    assert clarification.goal
    assert clarification.methods[0].name == cards_by_id[clarification.methods[0].id]["name"]
    assert clarification.methods[0].source.startswith("tools/data/triz_supplement.json#")
    assert len(clarification.methods[0].questions) == 1
    first_question = clarification.methods[0].questions[0]

    # Нельзя ответить на неизвестный вопрос или чужой ID.
    assert not session.provide_answers(
        [AnswerGroup(id="PH-001", answers=[AnswerItem(question="чужой вопрос", answer="x")])]
    )
    assert not session.provide_answers(
        [AnswerGroup(id="NOPE", answers=[AnswerItem(question="вопрос?", answer="x")])]
    )
    answer_text = "труба стальная, доступ снаружи есть"
    ok = session.provide_answers(
        [
            AnswerGroup(
                id=clarification.methods[0].id,
                answers=[AnswerItem(question=first_question, answer=answer_text)],
            )
        ]
    )
    assert ok
    # Второй уникальный вопрос приходит отдельным раундом с тем же ID метода.
    second_clarification: ClarificationMessage | None = None
    deadline = time.monotonic() + 10
    while time.monotonic() < deadline:
        with lock:
            clarifications = [
                message for message in messages if isinstance(message, ClarificationMessage)
            ]
        if len(clarifications) >= 2:
            second_clarification = clarifications[1]
            break
        time.sleep(0.02)
    assert second_clarification is not None
    assert second_clarification.round == 2
    assert second_clarification.methods[0].id == clarification.methods[0].id
    assert second_clarification.methods[0].questions == ["Материал стенки известен?"]
    assert session.provide_answers(
        [
            AnswerGroup(
                id=second_clarification.methods[0].id,
                answers=[
                    AnswerItem(
                        question=second_clarification.methods[0].questions[0],
                        answer="",
                    )
                ],
            )
        ],
        round_no=2,
    )
    thread.join(timeout=15)
    assert not thread.is_alive()
    assert session.finished.is_set()
    # Повторные ответы после продолжения не принимаются.
    assert not session.provide_answers(
        [AnswerGroup(id=clarification.methods[0].id, answers=[AnswerItem(question="x", answer="y")])]
    )

    result_messages = [m for m in messages if isinstance(m, ResultMessage)]
    assert len(result_messages) == 1
    result = result_messages[0].result
    assert result.offline is True
    assert result.answers_used is True
    assert result.task_sha256 == task_digest(TASK)
    assert result.analysis.facts[-1].startswith("пользователь сообщил")
    method = result.methods[0]
    card = cards_by_id[method.id]
    assert method.name == card["name"] and method.source == card["source"]
    assert method.kind == card["kind"] and method.status == card["status"]
    assert method.verdict == "conditional"
    assert method.confirmed == ["Труба не вскрывается."]
    assert method.card_conditions and method.card_contraindications and method.card_checks
    validate_catalog_references(result, {c["id"]: c for c in cards})
    assert "Уточнения пользователя" in runner.prompts[0][1] or any(
        answer_text in prompt for _stage, prompt in runner.prompts
    )
    assert runner.stages.count("analysis") == 2
    assert any(isinstance(m, ProgressMessage) and m.stage.value == "clarification" for m in messages)
    assert not any(isinstance(m, ErrorMessage) for m in messages)
    # Временный каталог удалён worker-ом.
    assert not (tmp_root / "job-1").exists()


def test_worker_session_cancel_while_waiting_answers_cleans_tmp(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    import triz_gui_worker

    cards = triz_catalog.build_cards()
    tmp_root = tmp_path / "tmp"
    request = AnalyzeRequest(
        id="req-cancel",
        task=TASK,
        retrieval_mode="lexical",
        tmp_dir=str(tmp_root / "job-cancel"),
    )
    messages: list[Any] = []

    def capture(message: Any) -> None:
        messages.append(message)

    monkeypatch.setattr(triz_gui_worker, "emit_model", capture)
    session = triz_gui_worker.WorkerSession(
        request,
        runner_factory=lambda _tmp: FakeProcedureRunner(),
        cards=cards,
        cache_dir=tmp_path / "cache",
        tmp_root=tmp_root,
        check_local_resources=False,
    )
    thread = threading.Thread(target=session.run, daemon=True)
    thread.start()
    deadline = time.monotonic() + 10
    while time.monotonic() < deadline:
        if any(isinstance(m, ClarificationMessage) for m in messages):
            break
        time.sleep(0.02)
    assert any(isinstance(m, ClarificationMessage) for m in messages)
    session.cancel()
    thread.join(timeout=10)
    assert not thread.is_alive()
    assert any(isinstance(m, CancelledMessage) for m in messages)
    assert not any(isinstance(m, ResultMessage) for m in messages)
    assert not (tmp_root / "job-cancel").exists()


def test_worker_default_runner_writes_only_to_unique_tmp(tmp_path: Path) -> None:
    import triz_gui_worker

    job_tmp = tmp_path / "tmp" / "job"
    request = AnalyzeRequest(id="req-w", task=TASK, tmp_dir=str(job_tmp))
    session = triz_gui_worker.WorkerSession(request)
    runner = session._default_runner(job_tmp)
    assert runner.work_root == job_tmp
    assert runner.llama_cli == triz_gui_worker.LLAMA_CLI
    assert runner.model_path == triz_gui_worker.MODEL_PATH
    assert runner.cancel_event is session.cancel_event


def test_worker_rejects_tmp_outside_root(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    import triz_gui_worker

    tmp_root = tmp_path / "tmp"
    outside = tmp_path / "outside"
    request = AnalyzeRequest(id="req-bad", task=TASK, tmp_dir=str(outside))
    messages: list[Any] = []
    monkeypatch.setattr(triz_gui_worker, "emit_model", messages.append)
    session = triz_gui_worker.WorkerSession(
        request,
        cards=[{"id": "PH-001"}],
        tmp_root=tmp_root,
        check_local_resources=False,
    )
    session.run()
    errors = [m for m in messages if isinstance(m, ErrorMessage)]
    assert errors and errors[0].code == "pipeline"
    assert "tmp" in errors[0].message
    assert not outside.exists()

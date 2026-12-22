"""Бюджет контекста llama.cpp, preflight, компактная локальная критика и деление пакетов."""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path
from typing import Any

import pytest

ROOT = Path(__file__).resolve().parent.parent
TESTS = Path(__file__).resolve().parent
for _path in (TESTS, ROOT / "tools", ROOT / "src", ROOT / ".deps"):
    if str(_path) not in sys.path:
        sys.path.insert(0, str(_path))

import triz_catalog
import triz_context_budget
import triz_pipeline


def _cards() -> dict[str, dict[str, Any]]:
    return triz_catalog.cards_by_id(triz_catalog.build_cards())


def _selection_item(card: dict[str, Any]) -> dict[str, Any]:
    return {
        "id": card["id"],
        "origin": "catalog",
        "name": card["name"],
        "kind": card["kind"],
        "source": card["source"],
        "status": card["status"],
        "reason": "Подходит по ограничениям.",
        "questions": [],
    }


def _app_item(card: dict[str, Any]) -> dict[str, Any]:
    return {
        "id": card["id"],
        "essence": "Суть применения.",
        "steps": list(card["record"]["steps"]),
        "confirmed": [],
        "hypotheses": ["Требуется проверка условий."],
        "data_gaps": ["Не хватает данных."],
        "resources": [],
        "calculations": [],
        "pros": [],
        "cons": [],
        "risks": [],
        "limitations": [],
        "preliminary_estimates": {},
    }


def _prompt_ids(prompt: str, stage: str) -> list[str]:
    pattern = (
        r"Для каждой карточки из списка \(([^)]+)\)"
        if stage == "application"
        else r"Для каждого ID из списка \(([^)]+)\)"
    )
    match = re.search(pattern, prompt)
    assert match is not None, prompt[:500]
    return [part.strip() for part in match.group(1).split(",") if part.strip()]


def _fake_llama_paths(tmp_path: Path, *, tokenizer: bool = True) -> tuple[Path, Path]:
    llama = tmp_path / "llama-cli.exe"
    model = tmp_path / "model.gguf"
    llama.write_bytes(b"fake")
    model.write_bytes(b"fake")
    if tokenizer:
        llama.with_name("llama-tokenize.exe").write_bytes(b"fake")
    return llama, model


def test_budget_pure_helpers_and_template_reserve_boundary() -> None:
    assert triz_context_budget.parse_token_count(
        "…\nTotal number of tokens: 8421\n"
    ) == 8421
    assert triz_context_budget.parse_token_count("нет числа") is None
    assert triz_context_budget.detect_context_overflow_output(
        "", "request (8421 tokens) exceeds the available context size (8192 tokens), try increasing it"
    ) == (8421, 8192)
    assert triz_context_budget.detect_context_overflow_output("ok", "") is None
    # Влезает без запаса шаблона, но не с ним.
    without_reserve = triz_context_budget.build_budget_decision(
        stage="critique",
        prompt_tokens=5500,
        output_tokens=2600,
        context_size=8192,
        template_reserve=0,
        tokenizer_used=True,
    )
    assert without_reserve.fits is True
    with_reserve = triz_context_budget.build_budget_decision(
        stage="critique",
        prompt_tokens=5500,
        output_tokens=2600,
        context_size=8192,
        template_reserve=256,
        tokenizer_used=True,
    )
    assert with_reserve.fits is False
    assert with_reserve.total_tokens == 5500 + 2600 + 256
    exact = triz_context_budget.build_budget_decision(
        stage="critique",
        prompt_tokens=5336,
        output_tokens=2600,
        context_size=8192,
        template_reserve=256,
        tokenizer_used=True,
    )
    assert exact.fits is True
    over = triz_context_budget.build_budget_decision(
        stage="critique",
        prompt_tokens=5337,
        output_tokens=2600,
        context_size=8192,
        template_reserve=256,
        tokenizer_used=True,
    )
    assert over.fits is False
    msg = triz_context_budget.format_overflow_message(over)
    assert "не помещается" in msg
    assert "5337" in msg and "8192" in msg


def test_llama_preflight_8421_overflow_blocks_launch_and_hides_paths_text(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    llama, model = _fake_llama_paths(tmp_path)
    calls: list[list[str]] = []

    def fake_run_process(
        command: list[str],
        *,
        cwd: Path,
        timeout: float,
        env: dict[str, str],
        cancel_event: Any = None,
    ) -> dict[str, Any]:
        calls.append(command)
        if Path(command[0]).name == "llama-tokenize.exe":
            assert "-f" in command and "-p" not in command
            assert timeout == 12.5
            return {
                "returncode": 0,
                "stdout": "[1, 2]\nTotal number of tokens: 8421\n",
                "stderr": "",
                "elapsed_seconds": 0.01,
            }
        raise AssertionError("llama-cli не должен запускаться при переполнении")

    monkeypatch.setattr(triz_pipeline, "run_process", fake_run_process)
    runner = triz_pipeline.LlamaCliRunner(
        llama_cli=llama,
        model_path=model,
        context_size=8192,
        work_root=tmp_path / "work",
        tokenizer_timeout=12.5,
    )
    secret_task = "СЕКРЕТНЫЙ ТЕКСТ ЗАДАЧИ ПРО ТРУБУ"
    with pytest.raises(triz_pipeline.ContextOverflowError) as exc_info:
        runner(prompt=f"{secret_task} /no_think", stage="critique", attempt=1)
    exc = exc_info.value
    assert exc.prompt_tokens == 8421
    assert exc.output_tokens == 2600
    assert exc.template_reserve == 256
    assert exc.context_size == 8192
    assert exc.total_tokens == 8421 + 2600 + 256
    assert exc.stage == "critique"
    message = str(exc)
    assert "не помещается" in message
    assert str(tmp_path) not in message
    assert secret_task not in message
    assert "exceeds the available" not in message
    assert len(calls) == 1
    assert Path(calls[0][0]).name == "llama-tokenize.exe"
    assert all(secret_task not in arg for arg in calls[0])
    # бюджет сохранён рядом с приватным prompt, но не в UI-сообщении
    budget = json.loads(
        (tmp_path / "work" / "llm" / "critique" / "attempt-1" / "budget.json").read_text(
            encoding="utf-8"
        )
    )
    assert budget["fits"] is False and budget["prompt_tokens"] == 8421


def test_llama_preflight_uses_conservative_fallback_without_tokenizer(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    llama, model = _fake_llama_paths(tmp_path, tokenizer=False)
    calls: list[list[str]] = []

    def fake_run_process(
        command: list[str], *, cwd: Path, timeout: float, env: dict[str, str]
    ) -> dict[str, Any]:
        calls.append(command)
        transcript = Path(command[command.index("-o") + 1])
        transcript.write_text('Assistant:\n{"ok": true}\n', encoding="utf-8")
        return {"returncode": 0, "stdout": "", "stderr": "", "elapsed_seconds": 0.01}

    monkeypatch.setattr(triz_pipeline, "run_process", fake_run_process)
    runner = triz_pipeline.LlamaCliRunner(
        llama_cli=llama,
        model_path=model,
        work_root=tmp_path / "work",
    )
    # Маленький промпт влезает по консервативной оценке.
    assert runner(prompt="маленький промпт", stage="analysis", attempt=1) == '{"ok": true}'
    assert len(calls) == 1
    assert runner.calls[0]["tokenizer_used"] is False
    assert runner.calls[0]["tokenizer_status"] == "missing"
    # Длинный русский текст не проходит консервативную границу без запуска llama-cli.
    long_task = "Очень длинное уточнение пользователя. " * 600
    calls.clear()
    with pytest.raises(triz_pipeline.ContextOverflowError) as exc_info:
        runner(prompt=long_task, stage="critique", attempt=1)
    assert calls == []
    assert exc_info.value.tokenizer_used is False
    assert exc_info.value.tokenizer_status == "missing"
    assert "консервативная оценка" in str(exc_info.value)
    assert "Очень длинное уточнение" not in str(exc_info.value)


def test_llama_tokenizer_timeout_error_cancel_and_parse_fallback(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    llama, model = _fake_llama_paths(tmp_path)
    mode = {"tokenizer": "timeout"}
    captured_timeouts: list[float] = []

    def fake_run_process(
        command: list[str],
        *,
        cwd: Path,
        timeout: float,
        env: dict[str, str],
        cancel_event: Any = None,
    ) -> dict[str, Any]:
        if Path(command[0]).name == "llama-tokenize.exe":
            captured_timeouts.append(timeout)
            if mode["tokenizer"] == "cancel":
                raise triz_pipeline.PipelineCancelled("Отмена токенизатора")
            if mode["tokenizer"] == "timeout":
                raise triz_pipeline.LLMError(
                    "Процесс превысил тайм-аут 0.5 с: C:\\secret\\llama-tokenize.exe"
                )
            if mode["tokenizer"] == "parse":
                return {
                    "returncode": 0,
                    "stdout": "no count here",
                    "stderr": "",
                    "elapsed_seconds": 0.01,
                }
        transcript = Path(command[command.index("-o") + 1])
        transcript.write_text('Assistant:\n{"ok": true}\n', encoding="utf-8")
        return {"returncode": 0, "stdout": "", "stderr": "", "elapsed_seconds": 0.01}

    monkeypatch.setattr(triz_pipeline, "run_process", fake_run_process)
    runner = triz_pipeline.LlamaCliRunner(
        llama_cli=llama,
        model_path=model,
        work_root=tmp_path / "work",
        tokenizer_timeout=0.5,
    )
    assert runner(prompt="маленький промпт", stage="analysis", attempt=1) == '{"ok": true}'
    assert captured_timeouts == [0.5]
    assert runner.calls[-1]["tokenizer_used"] is False
    assert runner.calls[-1]["tokenizer_status"] == "timeout"

    mode["tokenizer"] = "parse"
    assert runner(prompt="другой маленький промпт", stage="analysis", attempt=2) == '{"ok": true}'
    assert runner.calls[-1]["tokenizer_status"] == "parse_error"

    mode["tokenizer"] = "cancel"
    with pytest.raises(triz_pipeline.PipelineCancelled):
        runner(prompt="третий промпт", stage="analysis", attempt=3)

    # Отмена через cancel_event до preflight тоже не запускает процессы.
    import threading

    event = threading.Event()
    event.set()
    canceled = triz_pipeline.LlamaCliRunner(
        llama_cli=llama,
        model_path=model,
        work_root=tmp_path / "work2",
        cancel_event=event,
    )
    with pytest.raises(triz_pipeline.PipelineCancelled):
        canceled(prompt="маленький", stage="analysis", attempt=1)


def test_llama_recognizes_stdout_stderr_overflow_before_transcript_and_exit(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    llama, model = _fake_llama_paths(tmp_path, tokenizer=False)
    mode = {"kind": "stdout"}

    def fake_run_process(
        command: list[str], *, cwd: Path, timeout: float, env: dict[str, str]
    ) -> dict[str, Any]:
        if mode["kind"] == "stdout":
            return {
                "returncode": 0,
                "stdout": "llama-cli: context full",
                "stderr": "request (8421 tokens) exceeds the available context size (8192 tokens), try increasing it",
                "elapsed_seconds": 0.02,
            }
        if mode["kind"] == "nonzero-overflow":
            raise triz_pipeline.LLMError(
                "Процесс llama-cli.exe завершился с кодом 1: raw secret output",
                stdout="",
                stderr="request (8421 tokens) exceeds the available context size (8192 tokens)",
                returncode=1,
            )
        raise triz_pipeline.LLMError(
            f"Процесс {llama} завершился с кодом 2: сырой вывод с путём и задачей",
            stdout="сырой stdout",
            stderr="сырой stderr",
            returncode=2,
        )

    monkeypatch.setattr(triz_pipeline, "run_process", fake_run_process)
    runner = triz_pipeline.LlamaCliRunner(
        llama_cli=llama,
        model_path=model,
        work_root=tmp_path / "work",
    )
    with pytest.raises(triz_pipeline.ContextOverflowError) as exc1:
        runner(prompt="задача", stage="application", attempt=1)
    assert exc1.value.prompt_tokens == 8421
    assert exc1.value.context_size == 8192
    message1 = str(exc1.value)
    assert "переполнении контекста" in message1
    assert str(tmp_path) not in message1 and "задача" not in message1
    assert "raw" not in message1

    mode["kind"] = "nonzero-overflow"
    with pytest.raises(triz_pipeline.ContextOverflowError) as exc2:
        runner(prompt="задача", stage="application", attempt=1)
    assert exc2.value.prompt_tokens == 8421
    assert "сырой" not in str(exc2.value) and str(tmp_path) not in str(exc2.value)

    mode["kind"] = "nonzero"
    with pytest.raises(triz_pipeline.LLMError) as exc3:
        runner(prompt="задача", stage="application", attempt=1)
    message3 = str(exc3.value)
    assert "завершился с ошибкой" in message3
    assert "код 2" in message3
    assert str(tmp_path) not in message3
    assert "сырой" not in message3 and "задача" not in message3


def _critique_payload(card_ids: list[str], prompt: str) -> str:
    contexts_match = re.search(
        r"Проверка жёстких ограничений \(JSON\):[^\n]*\n(\[[^\n]+\]|\{[^\n]+\})\n",
        prompt,
    )
    contexts: dict[str, Any] = {}
    if contexts_match:
        try:
            payload = json.loads(contexts_match.group(1))
            raw_list = payload if isinstance(payload, list) else [payload]
            for raw in raw_list:
                if isinstance(raw, dict) and raw.get("method_id"):
                    contexts[str(raw["method_id"])] = raw
        except json.JSONDecodeError:
            contexts = {}
    critiques = []
    for card_id in card_ids:
        critiques.append(
            {
                "id": card_id,
                "verdict": "conditional",
                "conditions_met": [],
                "conditions_unclear": ["нужна проверка"],
                "contraindications_triggered": [],
                "critique": "Нужна проверка условий.",
                "verification": ["Проверить на стенде."],
            }
        )
    if len(card_ids) == 1:
        return json.dumps(critiques[0], ensure_ascii=False)
    return json.dumps({"critiques": critiques}, ensure_ascii=False)


def test_local_critique_uses_one_id_compact_prompt_and_compact_retry(
    tmp_path: Path,
) -> None:
    cards = _cards()
    selected_cards = [cards["PH-007"], cards["PH-003"]]
    selection = {"selected": [_selection_item(card) for card in selected_cards]}
    applications = {"applications": [_app_item(card) for card in selected_cards]}
    task = (
        "Как определить направление потока воды внутри трубы, не вскрывая её?\n\n"
        "Уточнения пользователя: Труба стальная?: Да — пользователь подтвердил это условие\n\n"
        "Правки пользователя: Не вводить трассер"
    )

    class LocalCritiqueRunner:
        local_context_limited = True

        def __init__(self) -> None:
            self.prompts: list[tuple[str, int, str]] = []
            self.first_ph007 = True

        def cancel(self) -> None:
            pass

        def __call__(self, prompt: str, stage: str, attempt: int) -> str:
            self.prompts.append((stage, attempt, prompt))
            ids = _prompt_ids(prompt, stage)
            assert ids and len(ids) <= 1
            card_id = ids[0]
            if card_id == "PH-007" and self.first_ph007:
                self.first_ph007 = False
                return "не json"
            return _critique_payload(ids, prompt)

    runner = LocalCritiqueRunner()
    critiques, meta = triz_pipeline.run_critique_stage(
        task,
        {"facts": [], "unknowns": [], "goal": "цель", "search_queries": []},
        selected_cards,
        selection,
        applications,
        {**cards, "PH-007": cards["PH-007"], "PH-003": cards["PH-003"]},
        runner,
        tmp_path,
        allow_partial=True,
        original_task=task,
        task_card={"constraints": ["Не вскрывать трубу"]},
        answers=[("Труба стальная?", "Да")],
    )
    assert meta["items_passed"] == 2
    assert [item["id"] for item in critiques["critiques"]] == ["PH-007", "PH-003"]
    # Первый ID: невалидный ответ + компактный повтор; второй ID: один запрос.
    assert [(stage, attempt) for stage, attempt, _ in runner.prompts] == [
        ("critique", 1),
        ("critique", 2),
        ("critique", 1),
    ]
    contexts = triz_pipeline._build_feasibility_contexts(
        effective_task=task,
        analysis={"facts": [], "unknowns": [], "goal": "цель", "search_queries": []},
        selection=selection,
        applications=applications,
        cards_by_id=cards,
        original_task=task,
        task_card={"constraints": ["Не вскрывать трубу"]},
        edits={},
        answers=[("Труба стальная?", "Да")],
        answers_text="",
    )
    full_card_texts = [cards["PH-007"]["text"], cards["PH-003"]["text"]]
    for (stage, _attempt, prompt), expected_id in zip(
        runner.prompts, ["PH-007", "PH-007", "PH-003"], strict=True
    ):
        assert stage == "critique"
        assert f"({expected_id})" in prompt
        other_id = "PH-003" if expected_id == "PH-007" else "PH-007"
        assert f'"id": "{other_id}"' not in prompt
        # Задача/уточнения/правки присутствуют, но не дублируются полным текстом карточки.
        assert task in prompt
        for card_text in full_card_texts:
            assert card_text not in prompt
        context = contexts[expected_id]
        for req in context.requirements:
            assert req.text in prompt
        for step in context.steps:
            assert step.text in prompt
        for ev in context.evidence:
            assert ev.id in prompt
        # В компактном повторном промпте — та же полнота обязательных данных.
        if _attempt == 2:
            assert "компактный повтор" in prompt.lower()
            for req in context.requirements:
                assert req.text in prompt
            for step in context.steps:
                assert step.text in prompt
    # В промпте PH-003 нет данных PH-007 и наоборот (кроме общих требований задачи).
    assert "Трассерный метод" not in runner.prompts[2][2]

    # API/нелокальный путь сохраняет прежнюю пакетность по 2 ID.
    api_prompts: list[str] = []

    class ApiCritiqueRunner:
        def cancel(self) -> None:
            pass

        def __call__(self, prompt: str, stage: str, attempt: int) -> str:
            api_prompts.append(prompt)
            return _critique_payload(_prompt_ids(prompt, stage), prompt)

    api_runner = ApiCritiqueRunner()
    triz_pipeline.run_critique_stage(
        task,
        {"facts": [], "unknowns": [], "goal": "цель", "search_queries": []},
        selected_cards,
        selection,
        applications,
        cards,
        api_runner,
        tmp_path / "api",
        allow_partial=True,
    )
    assert len(api_prompts) == 1
    assert _prompt_ids(api_prompts[0], "critique") == ["PH-007", "PH-003"]


def test_application_batch_split_and_single_compact_fallback_on_overflow(
    tmp_path: Path,
) -> None:
    cards = _cards()
    selected_cards = [cards["PH-007"], cards["PH-003"]]
    selection = {"selected": [_selection_item(card) for card in selected_cards]}
    payloads = {card["id"]: _app_item(card) for card in selected_cards}
    prompts: list[tuple[int, str]] = []

    class OverflowSplitRunner:
        def cancel(self) -> None:
            pass

        def __call__(self, prompt: str, stage: str, attempt: int) -> str:
            ids = _prompt_ids(prompt, stage)
            prompts.append((attempt, prompt))
            if len(ids) > 1:
                raise triz_pipeline.ContextOverflowError(
                    "Запрос стадии application не помещается в контекст локальной модели.",
                    stage="application",
                    prompt_tokens=9000,
                    output_tokens=1800,
                    template_reserve=256,
                    context_size=8192,
                )
            return json.dumps(
                {"applications": [payloads[ids[0]]]}, ensure_ascii=False
            )

    runner = OverflowSplitRunner()
    applications, meta = triz_pipeline.run_application_stage(
        "Очень длинная задача с уточнениями",
        {"facts": [], "unknowns": [], "goal": "цель", "search_queries": []},
        selected_cards,
        selection,
        cards,
        runner,
        tmp_path,
        allow_partial=True,
    )
    assert [item["id"] for item in applications["applications"]] == ["PH-007", "PH-003"]
    assert [len(_prompt_ids(prompt, "application")) for _attempt, prompt in prompts] == [2, 1, 1]
    assert all(attempt == 1 for attempt, _prompt in prompts)
    assert meta["batches"] == 2
    assert meta["total_attempts"] == 2
    assert meta["items_passed"] == 2

    # Если не помещается даже одиночный обычный промпт, берётся компактная схема.
    compact_prompts: list[str] = []

    class CompactFallbackRunner:
        def cancel(self) -> None:
            pass

        def __call__(self, prompt: str, stage: str, attempt: int) -> str:
            compact_prompts.append(prompt)
            ids = _prompt_ids(prompt, stage)
            assert len(ids) == 1
            if "Компактная схема" not in prompt:
                raise triz_pipeline.ContextOverflowError(
                    "Запрос стадии application не помещается в контекст локальной модели.",
                    stage="application",
                    prompt_tokens=7000,
                    output_tokens=1800,
                    template_reserve=256,
                    context_size=8192,
                )
            return json.dumps(
                {"id": ids[0], "steps": ["Шаг"], "confirmed": [], "hypotheses": ["Проверка"], "data_gaps": []},
                ensure_ascii=False,
            )

    fallback_runner = CompactFallbackRunner()
    applications2, meta2 = triz_pipeline.run_application_stage(
        "Задача",
        {"facts": [], "unknowns": [], "goal": "цель", "search_queries": []},
        [cards["PH-007"]],
        {"selected": [_selection_item(cards["PH-007"])]},
        cards,
        fallback_runner,
        tmp_path / "single",
        allow_partial=True,
    )
    assert [item["id"] for item in applications2["applications"]] == ["PH-007"]
    assert len(compact_prompts) == 2
    assert "Компактная схема" not in compact_prompts[0]
    assert "Компактная схема" in compact_prompts[1]
    assert meta2["total_attempts"] == 1


def test_local_critique_budget_overflow_is_clear_and_preserves_long_answers(
    tmp_path: Path,
) -> None:
    cards = _cards()
    card = cards["PH-007"]
    long_answer = "Очень подробное русское уточнение пользователя. " * 500
    effective_task = (
        "Как определить направление потока воды внутри трубы, не вскрывая её?\n\n"
        f"Уточнения пользователя: {long_answer}"
    )
    selection = {"selected": [_selection_item(card)]}
    applications = {"applications": [_app_item(card)]}
    contexts = triz_pipeline._build_feasibility_contexts(
        effective_task=effective_task,
        analysis={"facts": [], "unknowns": [], "goal": "цель", "search_queries": []},
        selection=selection,
        applications=applications,
        cards_by_id=cards,
        original_task="Как определить направление потока воды внутри трубы, не вскрывая её?",
        task_card={},
        edits={},
        answers=[("Есть ли доступ к внутренним частям?", long_answer[:1800])],
        answers_text="",
    )
    prompt = triz_pipeline.build_local_critique_prompt(
        effective_task,
        {"facts": [], "unknowns": [], "goal": "цель", "search_queries": []},
        card,
        selection,
        applications,
        "PH-007",
        feasibility_context=contexts["PH-007"],
        level=1,
        retry=True,
    )
    # Длинные уточнения сохраняются целиком (без механического обрезания JSON).
    assert long_answer in prompt
    assert long_answer[:200] in prompt

    class AlwaysOverflowRunner:
        local_context_limited = True

        def __init__(self) -> None:
            self.calls = 0
            self.prompt_values: list[str] = []

        def cancel(self) -> None:
            pass

        def preflight_prompt(self, prompt: str, stage: str, **_: Any) -> Any:
            self.calls += 1
            self.prompt_values.append(prompt)
            return triz_context_budget.build_budget_decision(
                stage=stage,
                prompt_tokens=7000,
                output_tokens=2600,
                context_size=8192,
                template_reserve=256,
                tokenizer_used=True,
            )

        def __call__(self, prompt: str, stage: str, attempt: int) -> str:
            raise AssertionError("LLM не должен вызываться при превышении бюджета")

    runner = AlwaysOverflowRunner()
    with pytest.raises(triz_pipeline.ContextOverflowError) as exc_info:
        triz_pipeline.run_critique_stage(
            effective_task,
            {"facts": [], "unknowns": [], "goal": "цель", "search_queries": []},
            [card],
            selection,
            applications,
            cards,
            runner,
            tmp_path,
            allow_partial=True,
            original_task=effective_task,
            answers=[("Есть ли доступ к внутренним частям?", long_answer[:1800])],
        )
    exc = exc_info.value
    assert exc.stage == "critique"
    assert "не помещается" in str(exc)
    assert long_answer[:100] not in str(exc)
    assert str(tmp_path) not in str(exc)
    # Проверялись два уровня компактности, затем — понятная диагностика.
    assert runner.calls >= 2


def test_live_local_runner_context_overflow_safe_via_worker_error_helper() -> None:
    # Проверяем, что типизированная ошибка остаётся PipelineError и не содержит путей.
    error = triz_pipeline.ContextOverflowError(
        triz_context_budget.format_overflow_message(
            triz_context_budget.build_budget_decision(
                stage="critique",
                prompt_tokens=8421,
                output_tokens=2600,
                context_size=8192,
                template_reserve=256,
                tokenizer_used=True,
            )
        ),
        stage="critique",
        prompt_tokens=8421,
        output_tokens=2600,
        template_reserve=256,
        context_size=8192,
        tokenizer_used=True,
    )
    assert isinstance(error, triz_pipeline.PipelineError)
    assert error.stage == "critique"
    assert "8421" in str(error) and "8192" in str(error)
    assert "C:\\" not in str(error)
    assert str(ROOT) not in str(error)


def test_resource_reference_requires_exact_text_in_current_prompt() -> None:
    from triz_dss.application.feasibility import EvidenceRecord, EvidenceSource, FeasibilityContext

    context = FeasibilityContext(
        method_id="PH-001",
        resources=["Внешний расходомер"],
        evidence=[
            EvidenceRecord(id="EV-001", source=EvidenceSource.resource, text="Внешний расходомер"),
            EvidenceRecord(id="EV-002", source=EvidenceSource.resource, text="Другой датчик"),
        ],
    )
    for level in (0, 1):
        payload = triz_pipeline._compact_feasibility_context_prompt(context, level=level)
        assert payload["resources"] == context.resources
        duplicate, unique = payload["evidence"]
        assert duplicate["ref"] == "resources[0]" and "text" not in duplicate
        assert unique["text"] == "Другой датчик"


def test_missing_outer_brace_only_after_complete_critique_audit() -> None:
    data = {
        "id": "PH-001",
        "verdict": "conditional",
        "feasibility": {"requirement_checks": [], "step_checks": [], "rationale": {}},
    }
    raw = json.dumps(data)
    assert triz_pipeline._stage_object(raw, "critique") == data
    assert triz_pipeline._stage_object(raw[:-1], "critique") == data
    assert triz_pipeline._stage_object(raw[:-2], "critique") != data
    assert triz_pipeline._stage_object(raw[:-1], "application") != data
    with pytest.raises(triz_pipeline.ValidationError):
        triz_pipeline.validate_critiques(
            triz_pipeline._stage_object(raw[:-1], "critique"), ["PH-002"]
        )

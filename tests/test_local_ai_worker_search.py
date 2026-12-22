"""Регрессия retrieval: подготовка e5/импортов в главном потоке worker.

Реальный subprocess с открытым stdin-pipe, реальным каталогом и e5-small ONNX;
подменяется только LLM фиксированными JSON-ответами через tests/local_ai_worker_harness.py.
Сеть и ключи не используются.
"""

from __future__ import annotations

import json
import os
import queue
import shutil
import subprocess
import sys
import threading
import time
import uuid
from pathlib import Path
from typing import Any

import pytest

ROOT = Path(__file__).resolve().parent.parent
TESTS = Path(__file__).resolve().parent
for _path in (TESTS, ROOT / "tools", ROOT / "src", ROOT / ".deps"):
    if str(_path) not in sys.path:
        sys.path.insert(0, str(_path))

import triz_gui_worker
import triz_search
from local_ai_helpers import TASK, FakeProcedureRunner

from triz_dss.application.local_ai import (
    AnalyzeRequest,
    CancelledMessage,
    ClarificationMessage,
    ErrorMessage,
    ProgressMessage,
    ResultMessage,
    parse_worker_message,
)

HARNESS = TESTS / "local_ai_worker_harness.py"
RAG_TMP_ROOT = ROOT / ".local-ai" / "rag" / "tmp"
E5_DIR = ROOT / ".local-ai" / "rag" / "models" / "multilingual-e5-small"
LLAMA_CLI = ROOT / ".local-ai" / "llama.cpp" / "b13580-cuda-12.4" / "llama-cli.exe"
GGUF_MODEL = ROOT / ".local-ai" / "models" / "Qwen3-8B-GGUF" / "Qwen3-8B-Q4_K_M.gguf"


def _rag_python() -> Path | None:
    candidates = [
        ROOT / ".local-ai" / "rag" / "venv" / "Scripts" / "python.exe",
        ROOT / ".local-ai" / "rag" / "venv" / "bin" / "python",
    ]
    for candidate in candidates:
        if candidate.is_file():
            return candidate
    return None


def _require_real_search_env() -> Path:
    python = _rag_python()
    required = [
        HARNESS,
        E5_DIR / "model_qint8_avx512_vnni.onnx",
        E5_DIR / "tokenizer.json",
        LLAMA_CLI,
        GGUF_MODEL,
    ]
    missing = [str(path) for path in required if not path.exists()]
    if python is None:
        missing.append("python из .local-ai/rag/venv")
    if missing:
        pytest.skip("Нет подготовленного локального окружения e5/worker: " + "; ".join(missing))
    return python


def test_prepare_search_dependencies_reuses_embedder_for_hybrid_and_semantic(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    calls: list[Path] = []
    sentinel = object()

    def fake_build(model_dir: Path) -> object:
        calls.append(model_dir)
        return sentinel

    monkeypatch.setattr(triz_gui_worker.triz_search, "build_default_embedder", fake_build)
    for mode in ("hybrid", "semantic"):
        calls.clear()
        request = AnalyzeRequest(
            id=f"req-{mode}",
            task=TASK,
            retrieval_mode=mode,
            tmp_dir=str(tmp_path / "tmp" / f"job-{mode}"),
        )
        session = triz_gui_worker.WorkerSession(request, check_local_resources=False)
        session.prepare_search_dependencies()
        assert session.prepare_error is None
        assert session.embedder is sentinel
        assert calls == [triz_gui_worker.EMBED_MODEL_DIR]
        # Повторный вызов (и последующий retrieval после уточнений) использует
        # уже созданный embedder и не пересоздаёт модель.
        session.prepare_search_dependencies()
        assert calls == [triz_gui_worker.EMBED_MODEL_DIR]

    # Явно переданный embedder не подменяется.
    calls.clear()
    request = AnalyzeRequest(
        id="req-provided",
        task=TASK,
        retrieval_mode="hybrid",
        tmp_dir=str(tmp_path / "tmp" / "job-provided"),
    )
    existing = object()
    session = triz_gui_worker.WorkerSession(
        request, embedder=existing, check_local_resources=False
    )
    session.prepare_search_dependencies()
    assert session.embedder is existing
    assert calls == []


def test_prepare_search_dependencies_skips_lexical(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    def fail_build(_model_dir: Path) -> object:
        raise AssertionError("lexical не должен готовить e5-эмбеддер")

    monkeypatch.setattr(triz_gui_worker.triz_search, "build_default_embedder", fail_build)
    request = AnalyzeRequest(
        id="req-lexical",
        task=TASK,
        retrieval_mode="lexical",
        tmp_dir=str(tmp_path / "tmp" / "job-lexical"),
    )
    session = triz_gui_worker.WorkerSession(request, check_local_resources=False)
    session.prepare_search_dependencies()
    assert session.embedder is None
    assert session.prepare_error is None


def test_prepare_error_is_reported_via_pipeline_and_cancel(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    messages: list[Any] = []
    monkeypatch.setattr(triz_gui_worker, "emit_model", messages.append)

    def broken_build(_model_dir: Path) -> object:
        raise triz_search.SearchError("e5 временно недоступен")

    monkeypatch.setattr(triz_gui_worker.triz_search, "build_default_embedder", broken_build)
    tmp_root = tmp_path / "tmp"
    request = AnalyzeRequest(
        id="req-prepare-error",
        task=TASK,
        retrieval_mode="hybrid",
        tmp_dir=str(tmp_root / "job-error"),
    )
    session = triz_gui_worker.WorkerSession(
        request,
        runner_factory=lambda _tmp: FakeProcedureRunner(),
        cards=triz_gui_worker.triz_catalog.build_cards(),
        cache_dir=tmp_path / "cache",
        tmp_root=tmp_root,
        check_local_resources=False,
    )
    session.prepare_search_dependencies()
    assert isinstance(session.prepare_error, triz_search.SearchError)
    thread = threading.Thread(target=session.run, daemon=True)
    thread.start()
    deadline = time.monotonic() + 10
    clarification: ClarificationMessage | None = None
    while time.monotonic() < deadline:
        clarification = next(
            (m for m in messages if isinstance(m, ClarificationMessage)), None
        )
        if clarification is not None:
            break
        time.sleep(0.02)
    assert clarification is not None
    assert session.provide_continue(finish=True, round_no=clarification.round)
    thread.join(timeout=15)
    assert not thread.is_alive()
    # Отсутствие e5 не блокирует: выполняется лексический поиск, статус виден в результате.
    assert not any(isinstance(message, ErrorMessage) for message in messages)
    result = next(m for m in messages if isinstance(m, ResultMessage)).result
    assert result.retrieval.mode == "lexical"
    assert "Семантический поиск недоступен" in result.retrieval_status
    retrieval_done = [
        m
        for m in messages
        if isinstance(m, ProgressMessage)
        and m.stage.value == "retrieval"
        and m.state.value == "done"
    ]
    assert retrieval_done and "Карточек выдано" in retrieval_done[0].message
    assert not (tmp_root / "job-error").exists()

    # Отмена имеет приоритет над сохранённой ошибкой подготовки.
    messages.clear()
    cancel_session = triz_gui_worker.WorkerSession(
        request,
        runner_factory=lambda _tmp: FakeProcedureRunner(),
        cards=triz_gui_worker.triz_catalog.build_cards(),
        cache_dir=tmp_path / "cache",
        tmp_root=tmp_root,
        check_local_resources=False,
    )
    cancel_session.prepare_search_dependencies()
    cancel_session.cancel()
    cancel_session.run()
    assert any(isinstance(message, CancelledMessage) for message in messages)
    assert not any(isinstance(message, ErrorMessage) for message in messages)


def test_real_subprocess_hybrid_reaches_selection_with_open_stdin() -> None:
    python = _require_real_search_env()
    RAG_TMP_ROOT.mkdir(parents=True, exist_ok=True)
    job_dir = RAG_TMP_ROOT / f"job-{uuid.uuid4().hex}"
    request_id = f"req-{uuid.uuid4().hex[:12]}"
    request = {
        "type": "analyze",
        "id": request_id,
        "task": TASK,
        "retrieval_mode": "hybrid",
        "max_cards": 5,
        "max_methods": 2,
        "tmp_dir": str(job_dir),
        "provider": "local",
    }
    env = dict(os.environ)
    env["PYTHONUTF8"] = "1"
    env["PYTHONIOENCODING"] = "utf-8"
    env["TRIZ_HARNESS_DUMP_AFTER"] = "12"
    env.pop("OPENCODE_GO_API_KEY", None)
    env.pop("DEEPSEEK_API_KEY", None)
    proc = subprocess.Popen(
        [str(python), "-X", "utf8", "-u", str(HARNESS)],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        cwd=str(ROOT),
        env=env,
    )
    events: queue.Queue[tuple[str, bytes | None]] = queue.Queue()

    def reader(stream: Any, label: str) -> None:
        try:
            for line in iter(stream.readline, b""):
                events.put((label, line))
        finally:
            events.put((label, None))

    assert proc.stdout is not None and proc.stderr is not None and proc.stdin is not None
    threading.Thread(target=reader, args=(proc.stdout, "out"), daemon=True).start()
    threading.Thread(target=reader, args=(proc.stderr, "err"), daemon=True).start()

    messages: list[Any] = []
    stderr_lines: list[str] = []
    reached_selection = False
    timeout_seconds = 20.0
    started = time.monotonic()
    deadline = started + timeout_seconds
    try:
        proc.stdin.write((json.dumps(request, ensure_ascii=False) + "\n").encode("utf-8"))
        proc.stdin.flush()
        while time.monotonic() < deadline:
            remaining = deadline - time.monotonic()
            try:
                label, raw = events.get(timeout=min(0.2, max(0.01, remaining)))
            except queue.Empty:
                if proc.poll() is not None and events.empty():
                    break
                continue
            if raw is None:
                continue
            text = raw.decode("utf-8", errors="replace").rstrip()
            if label == "err":
                stderr_lines.append(text)
                continue
            try:
                message = parse_worker_message(text)
            except Exception as exc:  # noqa: BLE001 — протокол должен быть валидным
                pytest.fail(
                    f"Некорректное сообщение worker: {exc}; "
                    f"stderr={stderr_lines[-10:]}"
                )
            messages.append(message)
            if isinstance(message, ErrorMessage):
                pytest.fail(f"Worker вернул ошибку: {message.message}; stderr={stderr_lines[-10:]}")
            if (
                isinstance(message, ProgressMessage)
                and message.stage.value == "selection"
                and message.state.value == "running"
            ):
                reached_selection = True
                break
            if isinstance(message, ClarificationMessage):
                reached_selection = True
                break
            # Пока идёт ожидание selection, stdin остаётся открытым.
            assert not proc.stdin.closed
        elapsed = time.monotonic() - started
        assert reached_selection, (
            f"Переход к selection не получен за {timeout_seconds:g} с; "
            f"сообщения={[m.type + ':' + getattr(m, 'stage', '') + ':' + getattr(m, 'state', '') for m in messages]}; "
            f"stderr={stderr_lines[-20:]}"
        )
        assert elapsed < timeout_seconds
        assert not any(isinstance(message, ErrorMessage) for message in messages)
        assert any(
            isinstance(message, ProgressMessage)
            and message.stage.value == "retrieval"
            and message.state.value == "done"
            for message in messages
        )
        assert any(
            isinstance(message, ProgressMessage)
            and message.stage.value == "selection"
            and message.state.value == "running"
            for message in messages
        ) or any(isinstance(message, ClarificationMessage) for message in messages)
    finally:
        if proc.poll() is None:
            try:
                if not proc.stdin.closed:
                    proc.stdin.write(
                        (json.dumps({"type": "cancel", "id": request_id}) + "\n").encode(
                            "utf-8"
                        )
                    )
                    proc.stdin.flush()
                    proc.stdin.close()
            except OSError:
                pass
            try:
                proc.wait(timeout=8)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait(timeout=5)
        else:
            if not proc.stdin.closed:
                proc.stdin.close()
        shutil.rmtree(job_dir, ignore_errors=True)
    assert proc.returncode == 0
    assert not job_dir.exists()

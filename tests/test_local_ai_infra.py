"""Тесты QProcess-контроллера: протокол, ошибки, отмена, очистка tmp."""

from __future__ import annotations

import os
import subprocess
import sys
import textwrap
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
TESTS = Path(__file__).resolve().parent
for _path in (TESTS, ROOT / "src", ROOT / ".deps"):
    if str(_path) not in sys.path:
        sys.path.insert(0, str(_path))

from local_ai_helpers import (
    TASK,
    make_clarification,
    make_result,
    make_result_message,
)

from triz_dss.application.local_ai import (
    AnswerGroup,
    AnswerItem,
    CancelledMessage,
    ClarificationMessage,
    ErrorMessage,
    LocalAIStartError,
    ResultMessage,
)
from triz_dss.infrastructure.local_ai import (
    LocalAIRuntime,
    LocalAIWorkerProcess,
)

FAKE_WORKER = textwrap.dedent(
    """
    import json
    import subprocess
    import sys
    from pathlib import Path

    HERE = Path(__file__).resolve().parent
    child = None


    def emit(obj):
        sys.stdout.write(json.dumps(obj, ensure_ascii=False) + "\\n")
        sys.stdout.flush()


    def stop_child():
        global child
        if child is not None and child.poll() is None:
            child.terminate()
            try:
                child.wait(timeout=3)
            except Exception:
                child.kill()


    for raw in sys.stdin:
        line = raw.strip()
        if not line:
            continue
        msg = json.loads(line)
        kind = msg.get("type")
        if kind == "analyze":
            rid = msg["id"]
            task = msg["task"]
            tmp = Path(msg["tmp_dir"])
            tmp.mkdir(parents=True, exist_ok=True)
            (tmp / "prompt.txt").write_text(task, encoding="utf-8")
            emit({"type": "progress", "id": rid, "stage": "analysis", "state": "running",
                  "message": "Разбор задачи"})
            if "CRASH" in task:
                sys.stderr.write("fake worker crash\\n")
                sys.stderr.flush()
                raise SystemExit(3)
            if "ERROR" in task:
                emit({"type": "error", "id": rid, "stage": "analysis", "code": "pipeline",
                      "message": "Фейковая ошибка модели"})
                continue
            child = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(120)"],
                                     stdin=subprocess.DEVNULL)
            (tmp / "child.pid").write_text(str(child.pid), encoding="utf-8")
            clarification = json.loads((HERE / "clarification.json").read_text(encoding="utf-8"))
            clarification["id"] = rid
            emit({"type": "progress", "id": rid, "stage": "clarification", "state": "waiting",
                  "message": "Ожидание ответов"})
            emit(clarification)
        elif kind == "answers":
            rid = msg["id"]
            stop_child()
            result_message = json.loads((HERE / "result.json").read_text(encoding="utf-8"))
            result_message["id"] = rid
            emit({"type": "progress", "id": rid, "stage": "application", "state": "running",
                  "message": "Применение"})
            emit(result_message)
            break
        elif kind == "cancel":
            stop_child()
            emit({"type": "cancelled", "id": msg["id"]})
            break

    if child is not None and child.poll() is None:
        child.kill()
    """
).strip()


def _pid_alive(pid: int) -> bool:
    if os.name == "nt":
        result = subprocess.run(
            ["tasklist", "/FI", f"PID eq {pid}", "/NH"],
            capture_output=True,
            timeout=10,
            check=False,
        )
        # Вывод tasklist в OEM-кодировке; ищем только ASCII-цифры PID.
        return str(pid).encode("ascii") in (result.stdout or b"")
    try:
        os.kill(pid, 0)
    except OSError:
        return False
    return True


def make_runtime(tmp_path: Path) -> LocalAIRuntime:
    worker = tmp_path / "fake_worker.py"
    worker.write_text(FAKE_WORKER, encoding="utf-8")
    (tmp_path / "clarification.json").write_text(
        make_clarification("placeholder").model_dump_json(), encoding="utf-8"
    )
    (tmp_path / "result.json").write_text(
        make_result_message("placeholder").model_dump_json(), encoding="utf-8"
    )
    llama = tmp_path / "llama-cli.exe"
    model = tmp_path / "model.gguf"
    llama.write_bytes(b"fake")
    model.write_bytes(b"fake")
    embedder = tmp_path / "e5"
    embedder.mkdir()
    (embedder / "model_qint8_avx512_vnni.onnx").write_bytes(b"fake")
    (embedder / "tokenizer.json").write_bytes(b"fake")
    return LocalAIRuntime(
        project_root=ROOT,
        python=Path(sys.executable),
        worker=worker,
        llama_cli=llama,
        model=model,
        embedder_dir=embedder,
        tmp_root=tmp_path / "rag" / "tmp",
        cache_dir=tmp_path / "rag" / "cache",
        deps_dir=ROOT / ".deps",
    )


def test_availability_missing_components_is_explicit(tmp_path: Path) -> None:
    runtime = LocalAIRuntime.discover(tmp_path / "missing-project")
    status = runtime.availability()
    assert status.available is False
    assert status.missing
    assert "Локальный ИИ недоступен" in status.message
    assert "Штатный режим приложения доступен" in status.message


def test_qprocess_worker_success_answers_and_cleanup(qtbot, tmp_path: Path) -> None:
    runtime = make_runtime(tmp_path)
    assert runtime.availability().available
    backend = LocalAIWorkerProcess(runtime)
    clarifications: list[ClarificationMessage] = []
    results: list[ResultMessage] = []
    errors: list[ErrorMessage] = []
    finished: list[int] = []
    backend.clarification.connect(clarifications.append)
    backend.result.connect(results.append)
    backend.error.connect(errors.append)
    backend.finished.connect(lambda: finished.append(1))

    with qtbot.waitSignal(backend.clarification, timeout=15000):
        backend.start_analysis("req-1", TASK)
    assert backend.busy
    assert clarifications and clarifications[0].id == "req-1"
    assert clarifications[0].methods[0].name == make_clarification().methods[0].name

    temp_dirs = list(runtime.tmp_root.iterdir())
    assert len(temp_dirs) == 1
    tmp_dir = temp_dirs[0]
    assert (tmp_dir / "prompt.txt").read_text(encoding="utf-8") == TASK
    pid = int((tmp_dir / "child.pid").read_text(encoding="utf-8"))
    assert _pid_alive(pid)

    # Параллельный запуск запрещён и на уровне backend.
    with pytest.raises(LocalAIStartError, match="уже выполняется"):
        backend.start_analysis("req-2", TASK)
    assert len(list(runtime.tmp_root.iterdir())) == 1

    # Ответы передаются только через stdin и только к активному запросу.
    method = clarifications[0].methods[0]
    assert not backend.send_answers("other-id", [])
    assert backend.send_answers(
        "req-1",
        [
            AnswerGroup(
                id=method.id,
                answers=[
                    AnswerItem(question=method.questions[0], answer="труба стальная"),
                    AnswerItem(question=method.questions[1], answer=""),
                ],
            )
        ],
    )
    qtbot.waitUntil(lambda: bool(results), timeout=15000)
    qtbot.waitUntil(lambda: not backend.busy, timeout=10000)
    assert not errors
    assert results[0].id == "req-1"
    assert results[0].result.methods[0].name == make_result().methods[0].name
    assert results[0].result.offline is True
    # Временный каталог удалён родителем после успеха.
    assert not tmp_dir.exists()
    assert list(runtime.tmp_root.iterdir()) == []
    qtbot.waitUntil(lambda: not _pid_alive(pid), timeout=8000)
    assert finished


def test_qprocess_worker_error_crash_and_restart(qtbot, tmp_path: Path) -> None:
    runtime = make_runtime(tmp_path)
    backend = LocalAIWorkerProcess(runtime)
    errors: list[ErrorMessage] = []
    backend.error.connect(errors.append)

    with qtbot.waitSignal(backend.error, timeout=15000):
        backend.start_analysis("req-err", "ERROR задача")
    qtbot.waitUntil(lambda: not backend.busy, timeout=10000)
    assert errors and errors[0].code == "pipeline" and errors[0].id == "req-err"
    assert "Фейковая ошибка" in errors[0].message
    assert list(runtime.tmp_root.iterdir()) == []

    with qtbot.waitSignal(backend.error, timeout=15000):
        backend.start_analysis("req-crash", "CRASH задача")
    qtbot.waitUntil(lambda: not backend.busy, timeout=10000)
    assert len(errors) == 2 and errors[1].id == "req-crash"
    assert "завершился" in errors[1].message.lower()
    assert list(runtime.tmp_root.iterdir()) == []

    # После ошибки и аварийного завершения backend снова готов к запуску.
    clarifications: list[ClarificationMessage] = []
    backend.clarification.connect(clarifications.append)
    with qtbot.waitSignal(backend.clarification, timeout=15000):
        backend.start_analysis("req-ok", TASK)
    assert backend.busy
    backend.cancel()
    qtbot.waitUntil(lambda: not backend.busy, timeout=10000)
    assert list(runtime.tmp_root.iterdir()) == []


def test_qprocess_worker_cancel_stops_child_and_cleans(qtbot, tmp_path: Path) -> None:
    runtime = make_runtime(tmp_path)
    backend = LocalAIWorkerProcess(runtime)
    clarifications: list[ClarificationMessage] = []
    cancelled: list[CancelledMessage] = []
    finished: list[int] = []
    backend.clarification.connect(clarifications.append)
    backend.cancelled.connect(cancelled.append)
    backend.finished.connect(lambda: finished.append(1))

    with qtbot.waitSignal(backend.clarification, timeout=15000):
        backend.start_analysis("req-cancel", TASK)
    temp_dirs = list(runtime.tmp_root.iterdir())
    assert len(temp_dirs) == 1
    tmp_dir = temp_dirs[0]
    pid = int((tmp_dir / "child.pid").read_text(encoding="utf-8"))
    assert _pid_alive(pid)

    backend.cancel()
    qtbot.waitUntil(lambda: bool(cancelled), timeout=10000)
    qtbot.waitUntil(lambda: not backend.busy, timeout=10000)
    assert cancelled[0].id == "req-cancel"
    assert not tmp_dir.exists()
    assert list(runtime.tmp_root.iterdir()) == []
    qtbot.waitUntil(lambda: not _pid_alive(pid), timeout=8000)
    assert len(finished) == 1

    # Повторная отмена после завершения безопасна.
    backend.cancel()
    assert not backend.busy


def test_qprocess_worker_shutdown_cleans_tmp_and_child(qtbot, tmp_path: Path) -> None:
    runtime = make_runtime(tmp_path)
    backend = LocalAIWorkerProcess(runtime)
    clarifications: list[ClarificationMessage] = []
    backend.clarification.connect(clarifications.append)

    with qtbot.waitSignal(backend.clarification, timeout=15000):
        backend.start_analysis("req-close", TASK)
    temp_dirs = list(runtime.tmp_root.iterdir())
    assert len(temp_dirs) == 1
    tmp_dir = temp_dirs[0]
    pid = int((tmp_dir / "child.pid").read_text(encoding="utf-8"))
    backend.shutdown()
    assert not backend.busy
    assert not tmp_dir.exists()
    assert list(runtime.tmp_root.iterdir()) == []
    qtbot.waitUntil(lambda: not _pid_alive(pid), timeout=8000)


def test_request_is_not_passed_via_command_line(qtbot, tmp_path: Path) -> None:
    """Пользовательский текст не попадает в аргументы процесса."""
    runtime = make_runtime(tmp_path)
    backend = LocalAIWorkerProcess(runtime)
    clarifications: list[ClarificationMessage] = []
    backend.clarification.connect(clarifications.append)
    secret = "СЕКРЕТНЫЙ_ТЕКСТ_ЗАДАЧИ " + TASK
    with qtbot.waitSignal(backend.clarification, timeout=15000):
        backend.start_analysis("req-args", secret)
    process = backend._process
    assert process is not None
    program = process.program()
    arguments = process.arguments()
    assert str(runtime.python) == program
    assert all(secret not in part for part in arguments)
    assert process.workingDirectory() == str(runtime.project_root)
    backend.shutdown()
    assert list(runtime.tmp_root.iterdir()) == []

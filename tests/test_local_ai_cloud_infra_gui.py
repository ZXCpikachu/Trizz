"""Мок-тесты облачных режимов: QProcess/worker и вкладка GUI (offscreen)."""

from __future__ import annotations

import json
import shutil
import sys
import textwrap
from pathlib import Path
from typing import Any

import pytest
from pydantic import SecretStr
from PySide6.QtCore import QObject, QTimer, Signal
from PySide6.QtWidgets import QLabel, QLineEdit

ROOT = Path(__file__).resolve().parent.parent
TESTS = Path(__file__).resolve().parent
for _path in (TESTS, ROOT / "tools", ROOT / "src", ROOT / ".deps"):
    if str(_path) not in sys.path:
        sys.path.insert(0, str(_path))

from local_ai_helpers import TASK, make_result

from triz_dss.application.local_ai import (
    PROVIDER_LABELS,
    AnswerGroup,
    CancelledMessage,
    LLMProvider,
    LocalAIStartError,
    ModelInfo,
    ModelsMessage,
    ProviderCheckMessage,
    ResultMessage,
    RuntimeStatus,
)
from triz_dss.infrastructure.local_ai import (
    LocalAIRuntime,
    LocalAIWorkerProcess,
    resolve_api_key,
)
from triz_dss.ui.local_ai import LocalAITab

SECRET = "SECRET_STDIN_KEY_42"

FAKE_CLOUD_WORKER = textwrap.dedent(
    f"""
    import json
    import os
    import sys

    SECRET = {SECRET!r}
    ENV_NAMES = ("OPENCODE_GO_API_KEY", "DEEPSEEK_API_KEY", "OPENCODE_API_KEY")


    def emit(obj):
        sys.stdout.write(json.dumps(obj, ensure_ascii=False) + "\\n")
        sys.stdout.flush()


    def leaked_env():
        return [name for name in ENV_NAMES if os.environ.get(name)]


    for raw in sys.stdin:
        line = raw.strip()
        if not line:
            continue
        msg = json.loads(line)
        kind = msg.get("type")
        if kind == "analyze":
            rid = msg["id"]
            leaked = leaked_env()
            if leaked:
                emit({{"type": "error", "id": rid, "code": "validation",
                       "message": "ENV_LEAK:" + ",".join(leaked)}})
                break
            if msg.get("api_key") != SECRET:
                emit({{"type": "error", "id": rid, "code": "validation",
                       "message": "NO_STDIN_KEY"}})
                break
            emit({{"type": "error", "id": rid, "code": "validation",
                   "message": "STDIN_KEY_OK provider=" + str(msg.get("provider"))}})
            break
        if kind == "check":
            rid = msg["id"]
            leaked = leaked_env()
            if leaked:
                emit({{"type": "provider_check", "id": rid, "provider": msg.get("provider"),
                       "ok": False, "message": "ENV_LEAK:" + ",".join(leaked)}})
                break
            ok = msg.get("api_key") == SECRET
            emit({{"type": "provider_check", "id": rid, "provider": msg.get("provider"),
                   "ok": ok, "message": "CHECK_OK provider=" + str(msg.get("provider"))
                   if ok else "NO_STDIN_KEY"}})
            break
    """
).strip()


def make_cloud_runtime(tmp_path: Path) -> LocalAIRuntime:
    worker = tmp_path / "fake_cloud_worker.py"
    worker.write_text(FAKE_CLOUD_WORKER, encoding="utf-8")
    embedder = tmp_path / "e5"
    embedder.mkdir()
    (embedder / "model_qint8_avx512_vnni.onnx").write_bytes(b"fake")
    (embedder / "tokenizer.json").write_bytes(b"fake")
    return LocalAIRuntime(
        project_root=ROOT,
        python=Path(sys.executable),
        worker=worker,
        llama_cli=tmp_path / "missing-llama-cli.exe",
        model=tmp_path / "missing-model.gguf",
        embedder_dir=embedder,
        tmp_root=tmp_path / "rag" / "tmp",
        cache_dir=tmp_path / "rag" / "cache",
        deps_dir=ROOT / ".deps",
    )


def test_resolve_api_key_uses_only_own_variable(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("OPENCODE_GO_API_KEY", "go-env-key")
    monkeypatch.setenv("DEEPSEEK_API_KEY", "ds-env-key")
    assert resolve_api_key(LLMProvider.opencode_go) == "go-env-key"
    assert resolve_api_key(LLMProvider.deepseek) == "ds-env-key"
    assert resolve_api_key(LLMProvider.deepseek, " explicit-key ") == "explicit-key"
    assert resolve_api_key(LLMProvider.deepseek, SecretStr("secret-key")) == "secret-key"
    assert resolve_api_key(LLMProvider.local, "ignored") is None
    monkeypatch.delenv("OPENCODE_GO_API_KEY")
    monkeypatch.delenv("DEEPSEEK_API_KEY")
    assert resolve_api_key(LLMProvider.opencode_go) is None
    assert resolve_api_key(LLMProvider.deepseek) is None


def test_cloud_availability_does_not_require_llama_gguf_or_cuda(tmp_path: Path) -> None:
    runtime = make_cloud_runtime(tmp_path)
    local = runtime.availability()
    assert local.available is False
    assert any("llama-cli" in item for item in local.missing)
    assert any("Qwen3-8B" in item for item in local.missing)
    assert any("missing-model.gguf" in item for item in local.missing)
    assert "Локальный ИИ недоступен" in local.message
    assert "Облако не используется" not in local.message

    cloud = runtime.availability(LLMProvider.deepseek, "lexical")
    assert cloud.available is True
    assert cloud.missing == []
    assert cloud.llama_cli is None and cloud.model is None
    assert "DeepSeek API" in cloud.message
    assert "HTTPS" in cloud.message
    assert "DEEPSEEK_API_KEY" in cloud.message
    hybrid = runtime.availability(LLMProvider.opencode_go, "hybrid")
    assert hybrid.available is True
    assert "OpenCode Go" in hybrid.message
    assert "OPENCODE_GO_API_KEY" in hybrid.message


def test_qprocess_cloud_requires_key_without_leftovers(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.delenv("OPENCODE_GO_API_KEY", raising=False)
    monkeypatch.delenv("DEEPSEEK_API_KEY", raising=False)
    runtime = make_cloud_runtime(tmp_path)
    backend = LocalAIWorkerProcess(runtime)
    with pytest.raises(LocalAIStartError, match="DEEPSEEK_API_KEY"):
        backend.start_analysis(
            "req-nokey", TASK, retrieval_mode="lexical", provider=LLMProvider.deepseek
        )
    assert not backend.busy
    assert not runtime.tmp_root.exists() or list(runtime.tmp_root.iterdir()) == []


def test_qprocess_cloud_passes_secret_only_via_stdin(
    qtbot: Any, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("DEEPSEEK_API_KEY", "ENV_SECRET_MUST_NOT_LEAK")
    monkeypatch.setenv("OPENCODE_GO_API_KEY", "ENV_GO_SECRET_MUST_NOT_LEAK")
    runtime = make_cloud_runtime(tmp_path)
    backend = LocalAIWorkerProcess(runtime)
    errors: list[Any] = []
    backend.error.connect(errors.append)
    with qtbot.waitSignal(backend.error, timeout=15000):
        backend.start_analysis(
            "req-stdin",
            TASK,
            retrieval_mode="lexical",
            provider=LLMProvider.deepseek,
            api_key=SECRET,
        )
        process = backend._process
        assert process is not None
        assert all(SECRET not in part for part in process.arguments())
        assert SECRET not in process.program()
        env = process.processEnvironment()
        for name in ("OPENCODE_GO_API_KEY", "DEEPSEEK_API_KEY", "OPENCODE_API_KEY"):
            assert not env.contains(name)
            assert name not in process.arguments()
        assert str(runtime.worker) in process.arguments()
    qtbot.waitUntil(lambda: not backend.busy, timeout=10000)
    assert errors and "STDIN_KEY_OK provider=deepseek" in errors[0].message
    assert "ENV_LEAK" not in errors[0].message
    assert SECRET not in errors[0].message
    assert list(runtime.tmp_root.iterdir()) == []


def test_qprocess_cloud_check_connection_through_worker(
    qtbot: Any, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.delenv("OPENCODE_GO_API_KEY", raising=False)
    monkeypatch.delenv("DEEPSEEK_API_KEY", raising=False)
    runtime = make_cloud_runtime(tmp_path)
    backend = LocalAIWorkerProcess(runtime)
    checks: list[ProviderCheckMessage] = []
    backend.provider_check.connect(checks.append)
    with qtbot.waitSignal(backend.provider_check, timeout=15000):
        backend.start_check(
            "chk-1", provider=LLMProvider.opencode_go, api_key=SECRET
        )
        process = backend._process
        assert process is not None
        assert all(SECRET not in part for part in process.arguments())
    qtbot.waitUntil(lambda: not backend.busy, timeout=10000)
    assert len(checks) == 1
    assert checks[0].ok is True
    assert checks[0].provider is LLMProvider.opencode_go
    assert "CHECK_OK provider=opencode_go" in checks[0].message
    assert SECRET not in checks[0].model_dump_json()
    assert list(runtime.tmp_root.iterdir()) == []


class CloudFakeBackend(QObject):
    progress = Signal(object)
    clarification = Signal(object)
    result = Signal(object)
    error = Signal(object)
    cancelled = Signal(object)
    provider_check = Signal(object)
    models_listed = Signal(object)
    finished = Signal()

    def __init__(self) -> None:
        super().__init__()
        self.busy = False
        self.starts: list[tuple[str, str, dict[str, Any]]] = []
        self.checks: list[tuple[str, dict[str, Any]]] = []
        self.model_requests: list[tuple[str, dict[str, Any]]] = []
        self.cancel_calls = 0
        self.shutdown_calls = 0
        self.active_id = ""

    def availability(
        self,
        provider: LLMProvider = LLMProvider.local,
        retrieval_mode: str = "hybrid",
    ) -> RuntimeStatus:
        return RuntimeStatus(
            available=True,
            message=f"{PROVIDER_LABELS[provider]}: фейковый backend доступен ({retrieval_mode}).",
        )

    def refresh_availability(
        self,
        provider: LLMProvider = LLMProvider.local,
        retrieval_mode: str = "hybrid",
    ) -> RuntimeStatus:
        return self.availability(provider, retrieval_mode)

    def start_analysis(
        self,
        request_id: str,
        task: str,
        **kwargs: Any,
    ) -> None:
        if self.busy:
            raise LocalAIStartError("уже выполняется")
        self.busy = True
        self.active_id = request_id
        self.starts.append((request_id, task, kwargs))

    def start_check(self, request_id: str, **kwargs: Any) -> None:
        if self.busy:
            raise LocalAIStartError("уже выполняется")
        self.busy = True
        self.active_id = request_id
        self.checks.append((request_id, kwargs))

    def start_models(self, request_id: str, **kwargs: Any) -> None:
        if self.busy:
            raise LocalAIStartError("уже выполняется")
        self.busy = True
        self.active_id = request_id
        self.model_requests.append((request_id, kwargs))

    def emit_models(
        self,
        request_id: str,
        *,
        ok: bool,
        message: str,
        models: list[ModelInfo] | None = None,
        finish: bool = True,
    ) -> None:
        # finish=False воспроизводит реальный QProcess: ModelsMessage уже пришла,
        # а worker ещё завершается и backend остаётся busy.
        if finish:
            self.busy = False
        provider = self.model_requests[-1][1]["provider"]
        self.models_listed.emit(
            ModelsMessage(
                id=request_id,
                provider=provider,
                ok=ok,
                message=message,
                models=models or [],
            )
        )
        if finish:
            self.finished.emit()

    def emit_check(self, request_id: str, *, ok: bool, message: str) -> None:
        self.busy = False
        self.provider_check.emit(
            ProviderCheckMessage(
                id=request_id, provider=self.checks[-1][1]["provider"], ok=ok, message=message
            )
        )
        self.finished.emit()

    def emit_result(self, request_id: str, result: Any) -> None:
        self.busy = False
        self.result.emit(ResultMessage(id=request_id, result=result))
        self.finished.emit()

    def send_answers(self, request_id: str, groups: list[AnswerGroup]) -> bool:
        return False

    def cancel(self) -> None:
        self.cancel_calls += 1
        if self.busy:
            self.busy = False
            request_id = self.active_id or "unknown"
            self.cancelled.emit(CancelledMessage(id=request_id))
            self.finished.emit()

    def shutdown(self) -> None:
        self.shutdown_calls += 1
        self.busy = False


def _labels_text(widget: Any) -> str:
    return "\n".join(label.text() for label in widget.findChildren(QLabel))


def _select_provider(tab: LocalAITab, provider: LLMProvider) -> None:
    index = tab.provider_combo.findData(provider.value)
    assert index >= 0
    tab.provider_combo.setCurrentIndex(index)


def test_gui_check_click_real_worker_mocks_only_process_launch(
    qtbot: Any, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Регрессия: кнопка вызывает реальный LocalAIWorkerProcess.start_check.

    Мокается только запуск процесса (_start_process); сеть и реальный ключ не
    используются. Раньше GUI искал несуществующий backend.check_connection.
    """
    monkeypatch.delenv("OPENCODE_GO_API_KEY", raising=False)
    monkeypatch.delenv("DEEPSEEK_API_KEY", raising=False)
    runtime = make_cloud_runtime(tmp_path)
    backend = LocalAIWorkerProcess(runtime)
    assert not hasattr(backend, "check_connection")

    calls: list[dict[str, Any]] = []

    def fake_start_process(request_id: str, payload: bytes, tmp_dir: Path) -> None:
        data = json.loads(payload.decode("utf-8"))
        calls.append(
            {
                "request_id": request_id,
                "payload": data,
                "tmp_dir": tmp_dir,
                "tmp_existed": tmp_dir.is_dir(),
            }
        )
        shutil.rmtree(tmp_dir, ignore_errors=True)
        message = ProviderCheckMessage(
            id=request_id,
            provider=LLMProvider(data["provider"]),
            ok=True,
            message="Подключение к OpenCode Go подтверждено (мок процесса, без сети).",
        )
        QTimer.singleShot(0, lambda: backend.provider_check.emit(message))

    monkeypatch.setattr(backend, "_start_process", fake_start_process)
    secret = "SECRET_UI_CLICK_DUMMY_KEY"
    tab = LocalAITab(lambda: TASK, backend=backend)
    qtbot.addWidget(tab)
    tab.show()
    _select_provider(tab, LLMProvider.opencode_go)
    tab.api_key_edit.setText(secret)
    assert tab.check_connection_button.isEnabled()

    tab.check_connection_button.click()
    assert tab._checking
    assert "недоступна" not in tab.notice.text().lower()
    qtbot.waitUntil(lambda: "подтверждено" in tab.notice.text(), timeout=5000)
    assert not tab._checking
    assert len(calls) == 1
    call = calls[0]
    assert call["request_id"]
    assert call["payload"]["type"] == "check"
    assert call["payload"]["provider"] == "opencode_go"
    assert call["payload"]["api_key"] == secret
    assert call["tmp_existed"] is True
    assert not call["tmp_dir"].exists()
    assert "Проверка подключения: Подключение к OpenCode Go подтверждено" in tab.notice.text()
    assert secret not in tab.notice.text()
    assert not backend.busy
    assert list(runtime.tmp_root.iterdir()) == []
    tab.shutdown()


def test_cloud_gui_warning_masked_key_check_and_start(
    qtbot: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.delenv("OPENCODE_GO_API_KEY", raising=False)
    monkeypatch.delenv("DEEPSEEK_API_KEY", raising=False)
    holder = {"text": TASK}
    backend = CloudFakeBackend()
    tab = LocalAITab(lambda: holder["text"], backend=backend)
    qtbot.addWidget(tab)
    tab.show()

    # По умолчанию локальный офлайн-режим, облачные элементы скрыты.
    assert tab._provider() is LLMProvider.local
    assert tab.cloud_box.isHidden()
    assert tab.start_button.isEnabled()

    _select_provider(tab, LLMProvider.opencode_go)
    assert not tab.cloud_box.isHidden()
    assert not hasattr(tab, "cloud_warning")
    labels = _labels_text(tab)
    assert "Внимание: в режиме" not in labels
    assert "Локальный Qwen и режим «Без ИИ» не меняются" not in labels
    assert tab.api_key_edit.echoMode() == QLineEdit.EchoMode.Password
    assert "OPENCODE_GO_API_KEY" in tab.api_key_edit.placeholderText()
    assert not tab.start_button.isEnabled()
    assert not tab.check_connection_button.isEnabled()
    assert "OpenCode Go" in tab.status_label.text()

    secret = "SECRET_GUI_SESSION_KEY_1"
    tab.api_key_edit.setText(secret)
    assert tab.check_connection_button.isEnabled()
    assert tab.start_button.isEnabled()  # отдельного чекбокса подтверждения больше нет
    assert secret not in _labels_text(tab)
    assert secret not in tab.status_label.text()

    tab.check_connection_button.click()
    qtbot.waitUntil(lambda: bool(backend.checks), timeout=5000)
    rid, kwargs = backend.checks[0]
    assert kwargs["provider"] is LLMProvider.opencode_go
    assert kwargs["api_key"] == secret
    assert kwargs["model"] == "deepseek-v4.1-flash"
    assert set(kwargs) == {"provider", "api_key", "model"}
    backend.emit_check(
        rid, ok=True, message="Подключение к OpenCode Go подтверждено (модель deepseek-v4.1-flash)."
    )
    qtbot.waitUntil(lambda: "подтверждено" in tab.notice.text(), timeout=5000)
    assert secret not in tab.notice.text()
    assert not tab._checking

    # Ошибка проверки показывается безопасно и не раскрывает ключ.
    tab.check_connection_button.click()
    qtbot.waitUntil(lambda: len(backend.checks) == 2, timeout=5000)
    rid2, _kwargs2 = backend.checks[1]
    backend.emit_check(
        rid2,
        ok=False,
        message="OpenCode Go: ошибка авторизации (HTTP 401). Проверьте ключ API.",
    )
    qtbot.waitUntil(lambda: "401" in tab.notice.text(), timeout=5000)
    assert "Подключение не подтверждено" in tab.stage_label.text()
    assert secret not in tab.notice.text()

    assert tab.start_button.isEnabled()
    tab.start_analysis()
    assert len(backend.starts) == 1
    started_id, started_task, start_kwargs = backend.starts[0]
    assert started_id != rid and started_task == TASK
    assert start_kwargs["provider"] is LLMProvider.opencode_go
    assert start_kwargs["api_key"] == secret
    assert start_kwargs["model"] == "deepseek-v4.1-flash"
    assert tab._running
    assert secret not in _labels_text(tab)
    assert secret not in tab.user_text.text()
    assert secret not in tab.stage_label.text()
    assert secret not in tab.notice.text()

    tab.cancel_button.click()
    qtbot.waitUntil(lambda: not tab._running, timeout=5000)
    assert "отменён" in tab.notice.text().lower()
    assert secret not in tab.notice.text()


def test_cloud_gui_env_fallback_provider_switch_and_offline_result(
    qtbot: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("DEEPSEEK_API_KEY", "DS_ENV_KEY_999")
    monkeypatch.delenv("OPENCODE_GO_API_KEY", raising=False)
    holder = {"text": TASK}
    backend = CloudFakeBackend()
    tab = LocalAITab(lambda: holder["text"], backend=backend)
    qtbot.addWidget(tab)
    tab.show()

    _select_provider(tab, LLMProvider.opencode_go)
    assert not tab.check_connection_button.isEnabled()  # нет ключа Go и поле пустое
    tab.api_key_edit.setText("GO_SESSION_KEY")
    assert tab.api_key_edit.text() == "GO_SESSION_KEY"

    _select_provider(tab, LLMProvider.deepseek)
    # Ключ другого провайдера очищается; поле пустое, но найден DEEPSEEK_API_KEY.
    assert tab.api_key_edit.text() == ""
    assert "DEEPSEEK_API_KEY" in tab.api_key_edit.placeholderText()
    assert not hasattr(tab, "cloud_warning")
    assert "Внимание: в режиме" not in _labels_text(tab)
    assert tab.check_connection_button.isEnabled()

    tab.check_connection_button.click()
    qtbot.waitUntil(lambda: bool(backend.checks), timeout=5000)
    rid, kwargs = backend.checks[0]
    assert kwargs["provider"] is LLMProvider.deepseek
    assert kwargs["api_key"] == "DS_ENV_KEY_999"
    backend.emit_check(rid, ok=True, message="Подключение к DeepSeek API подтверждено.")
    qtbot.waitUntil(lambda: "подтверждено" in tab.notice.text(), timeout=5000)
    assert "DS_ENV_KEY_999" not in _labels_text(tab)
    assert "DS_ENV_KEY_999" not in tab.notice.text()

    tab.start_analysis()
    assert len(backend.starts) == 1
    request_id, _task, start_kwargs = backend.starts[0]
    assert start_kwargs["provider"] is LLMProvider.deepseek
    assert start_kwargs["api_key"] == "DS_ENV_KEY_999"
    assert start_kwargs["model"] == "deepseek-flash"
    assert "DS_ENV_KEY_999" not in _labels_text(tab)

    cloud_result = make_result(task=TASK).model_copy(
        update={"provider": LLMProvider.deepseek, "offline": False}
    )
    backend.emit_result(request_id, cloud_result)
    qtbot.waitUntil(lambda: tab._current_result is not None and not tab._running, timeout=5000)
    assert "DeepSeek API" in tab.analysis_label.text()
    assert "нет (облако)" in tab.analysis_label.text()
    assert "DS_ENV_KEY_999" not in _labels_text(tab)

    _select_provider(tab, LLMProvider.local)
    assert tab.cloud_box.isHidden()
    assert not hasattr(tab, "cloud_warning")
    assert "DeepSeek API" not in tab.analysis_label.text()
    assert tab.api_key_edit.text() == ""
    assert tab.start_button.isEnabled()

    # Закрытие очищает поле ключа в памяти сеанса.
    _select_provider(tab, LLMProvider.opencode_go)
    tab.api_key_edit.setText("TEMP_SECRET")
    tab.shutdown()
    assert tab.api_key_edit.text() == ""


def test_cloud_gui_check_cancelled_without_result(
    qtbot: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.delenv("OPENCODE_GO_API_KEY", raising=False)
    monkeypatch.delenv("DEEPSEEK_API_KEY", raising=False)
    backend = CloudFakeBackend()
    tab = LocalAITab(lambda: TASK, backend=backend)
    qtbot.addWidget(tab)
    _select_provider(tab, LLMProvider.opencode_go)
    tab.api_key_edit.setText("SECRET_CANCEL_KEY")
    tab.check_connection_button.click()
    assert tab._checking
    tab.cancel_button.click()
    qtbot.waitUntil(lambda: not tab._checking, timeout=5000)
    assert "отменен" in tab.notice.text().lower()
    assert "SECRET_CANCEL_KEY" not in tab.notice.text()
    assert len(backend.checks) == 1
    assert not backend.checks[0][1].get("task")


def test_gui_loads_models_selects_persists_and_passes_to_requests(
    qtbot: Any, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from triz_dss.infrastructure.credentials import CredentialStore

    monkeypatch.delenv("OPENCODE_GO_API_KEY", raising=False)
    monkeypatch.delenv("DEEPSEEK_API_KEY", raising=False)
    store = CredentialStore(tmp_path / "credentials.json")
    backend = CloudFakeBackend()
    tab = LocalAITab(lambda: TASK, backend=backend, key_store=store)
    qtbot.addWidget(tab)
    tab.show()
    _select_provider(tab, LLMProvider.opencode_go)
    assert not tab.load_models_button.isEnabled()
    secret = "SECRET_MODEL_LIST_KEY_1"
    tab.api_key_edit.setText(secret)

    tab.save_key_button.click()
    qtbot.waitUntil(lambda: len(backend.model_requests) == 1, timeout=5000)
    request_id, kwargs = backend.model_requests[0]
    assert kwargs["provider"] is LLMProvider.opencode_go
    assert kwargs["api_key"] == secret
    assert set(kwargs) == {"provider", "api_key"}
    assert tab._current_model() == "deepseek-v4.1-flash"
    assert "загрузк" in tab.model_hint.text().lower()

    backend.emit_models(
        request_id,
        ok=True,
        message="Доступно моделей: 2.",
        models=[
            ModelInfo(id="deepseek-v4.1-flash", name="DeepSeek V4.1 Flash 1214"),
            ModelInfo(id="glm-5.3", name="GLM 5.3"),
        ],
    )
    qtbot.waitUntil(lambda: tab.model_combo.findData("glm-5.3") >= 0, timeout=5000)
    assert tab.model_combo.findData("deepseek-v4.1-flash") >= 0
    assert "2" in tab.model_hint.text()
    assert secret not in tab.model_hint.text()

    tab.model_combo.setCurrentIndex(tab.model_combo.findData("glm-5.3"))
    assert tab._current_model() == "glm-5.3"
    assert store.load_model(LLMProvider.opencode_go) == "glm-5.3"

    assert tab.start_button.isEnabled()
    tab.check_connection_button.click()
    qtbot.waitUntil(lambda: len(backend.checks) == 1, timeout=5000)
    rid, check_kwargs = backend.checks[0]
    assert check_kwargs["model"] == "glm-5.3"
    assert check_kwargs["provider"] is LLMProvider.opencode_go
    assert check_kwargs["api_key"] == secret
    backend.emit_check(rid, ok=True, message="Подключение подтверждено.")
    qtbot.waitUntil(lambda: "подтверждено" in tab.notice.text(), timeout=5000)

    tab.start_analysis()
    assert len(backend.starts) == 1
    assert backend.starts[0][2]["model"] == "glm-5.3"
    tab.cancel_button.click()
    qtbot.waitUntil(lambda: not tab._running, timeout=5000)
    tab.shutdown()

    reopened_backend = CloudFakeBackend()
    reopened = LocalAITab(lambda: TASK, backend=reopened_backend, key_store=store)
    qtbot.addWidget(reopened)
    reopened.show()
    assert reopened._provider() is LLMProvider.opencode_go
    assert reopened.api_key_edit.text() == secret
    assert reopened._current_model() == "glm-5.3"
    # При восстановлении облачного режима с ключом список моделей обновляется.
    qtbot.waitUntil(lambda: len(reopened_backend.model_requests) == 1, timeout=5000)
    rid2, kwargs2 = reopened_backend.model_requests[0]
    assert kwargs2["provider"] is LLMProvider.opencode_go
    assert kwargs2["api_key"] == secret
    reopened_backend.emit_models(
        rid2,
        ok=True,
        message="Доступно моделей: 2.",
        models=[
            ModelInfo(id="deepseek-v4.1-flash", name="DeepSeek V4.1 Flash 1214"),
            ModelInfo(id="glm-5.3", name="GLM 5.3"),
        ],
    )
    qtbot.waitUntil(lambda: reopened.model_combo.findData("glm-5.3") >= 0, timeout=5000)
    assert reopened._current_model() == "glm-5.3"
    reopened.shutdown()


def test_analysis_click_while_model_list_finishes_starts_cloud_after(
    qtbot: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.delenv("OPENCODE_GO_API_KEY", raising=False)
    monkeypatch.delenv("DEEPSEEK_API_KEY", raising=False)
    backend = CloudFakeBackend()
    tab = LocalAITab(lambda: TASK, backend=backend)
    qtbot.addWidget(tab)
    tab.show()
    _select_provider(tab, LLMProvider.opencode_go)
    secret = "SECRET_PENDING_MODELS_KEY"
    tab.api_key_edit.setText(secret)
    tab.load_models_button.click()
    assert len(backend.model_requests) == 1
    request_id, _kwargs = backend.model_requests[0]
    backend.emit_models(
        request_id,
        ok=True,
        message="Доступно моделей: 1.",
        models=[ModelInfo(id="deepseek-v4.1-flash", name="DeepSeek V4.1 Flash 1214")],
        finish=False,
    )
    assert not tab._listing_models
    assert tab._models_in_progress and backend.busy

    tab.start_analysis()
    assert not backend.starts
    assert tab._pending_analysis
    assert "анализ запустится автоматически" in tab.notice.text().lower()
    assert backend.cancel_calls == 1

    backend.busy = False
    backend.finished.emit()
    qtbot.waitUntil(lambda: len(backend.starts) == 1, timeout=5000)
    assert tab._running and not tab._pending_analysis
    assert backend.starts[0][2]["provider"] is LLMProvider.opencode_go
    assert backend.starts[0][2]["api_key"] == secret
    assert backend.starts[0][2]["model"] == "deepseek-v4.1-flash"
    assert secret not in tab.notice.text()
    tab.shutdown()


def test_gui_models_error_does_not_leak_key_or_break_default(
    qtbot: Any, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from triz_dss.infrastructure.credentials import CredentialStore

    monkeypatch.delenv("OPENCODE_GO_API_KEY", raising=False)
    monkeypatch.delenv("DEEPSEEK_API_KEY", raising=False)
    store = CredentialStore(tmp_path / "credentials.json")
    backend = CloudFakeBackend()
    tab = LocalAITab(lambda: TASK, backend=backend, key_store=store)
    qtbot.addWidget(tab)
    tab.show()
    _select_provider(tab, LLMProvider.deepseek)
    secret = "SECRET_MODELS_ERROR_KEY"
    tab.api_key_edit.setText(secret)
    tab.load_models_button.click()
    qtbot.waitUntil(lambda: len(backend.model_requests) == 1, timeout=5000)
    rid, _kwargs = backend.model_requests[0]
    backend.emit_models(rid, ok=False, message="DeepSeek API: HTTP 401. Проверьте ключ API.")
    qtbot.waitUntil(lambda: "401" in tab.model_hint.text(), timeout=5000)
    assert secret not in tab.model_hint.text()
    assert tab._current_model() == "deepseek-flash"
    assert not backend.busy
    tab.shutdown()


def test_qprocess_start_models_passes_key_only_via_stdin(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("OPENCODE_GO_API_KEY", "ENV_GO_SECRET_MUST_NOT_LEAK")
    monkeypatch.setenv("DEEPSEEK_API_KEY", "ENV_DS_SECRET_MUST_NOT_LEAK")
    runtime = make_cloud_runtime(tmp_path)
    backend = LocalAIWorkerProcess(runtime)
    calls: list[dict[str, Any]] = []

    def fake_start_process(request_id: str, payload: bytes, tmp_dir: Path) -> None:
        calls.append(
            {
                "request_id": request_id,
                "payload": json.loads(payload.decode("utf-8")),
                "tmp_dir": tmp_dir,
            }
        )
        shutil.rmtree(tmp_dir, ignore_errors=True)

    monkeypatch.setattr(backend, "_start_process", fake_start_process)
    backend.start_models("models-1", provider=LLMProvider.opencode_go, api_key=SECRET)
    assert len(calls) == 1
    call = calls[0]
    assert call["request_id"] == "models-1"
    assert call["payload"]["type"] == "models"
    assert call["payload"]["provider"] == "opencode_go"
    assert call["payload"]["api_key"] == SECRET
    assert not call["tmp_dir"].exists()
    with pytest.raises(LocalAIStartError, match="локального"):
        backend.start_models("models-2", provider=LLMProvider.local, api_key=SECRET)
    monkeypatch.delenv("DEEPSEEK_API_KEY")
    with pytest.raises(LocalAIStartError, match="ключ"):
        backend.start_models("models-3", provider=LLMProvider.deepseek)

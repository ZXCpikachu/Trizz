"""Запуск локального worker-процесса через QProcess без shell и блокировки GUI.

Родитель создаёт уникальный временный каталог в ``.local-ai/rag/tmp`` и
обязательно удаляет его после успеха, ошибки или отмены (включая закрытие
окна). Пользовательский текст передаётся только через stdin JSON lines и не
попадает в аргументы командной строки или постоянные логи.
"""

from __future__ import annotations

import json
import os
import shutil
import uuid
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

from pydantic import SecretStr
from PySide6.QtCore import QObject, QProcess, QProcessEnvironment, QTimer, Signal

from triz_dss.application.local_ai import (
    MAX_TASK_CHARS,
    PROVIDER_ENV_KEYS,
    PROVIDER_LABELS,
    AnalyzeRequest,
    AnswerGroup,
    AnswersRequest,
    CancelledMessage,
    CancelRequest,
    ClarificationMessage,
    ContinueRequest,
    ErrorMessage,
    LLMProvider,
    LocalAIStartError,
    ModelsMessage,
    ModelsRequest,
    ProgressMessage,
    ProviderCheckMessage,
    ProviderCheckRequest,
    ResultMessage,
    RuntimeStatus,
    TaskCardMessage,
    TaskContextEdits,
    parse_worker_message,
)
from triz_dss.infrastructure.hardware import (
    CPU_ACCELERATION_WARNING,
    EMBEDDER_RELATIVE,
    LLAMA_TAG,
    MODEL_RELATIVE,
    HardwareReport,
    HardwareStatus,
    detect_hardware,
)

MAX_STDERR_BUFFER = 4000


@lru_cache(maxsize=16)
def _cached_hardware_report(
    project_root: str,
    llama_cli: str,
    model_path: str,
    embedder_dir: str,
    python_path: str,
) -> HardwareReport:
    return detect_hardware(
        Path(project_root),
        llama_cli=Path(llama_cli),
        model_path=Path(model_path),
        embedder_dir=Path(embedder_dir),
    )


def clear_hardware_cache() -> None:
    _cached_hardware_report.cache_clear()


def _short(text: str, limit: int) -> str:
    cleaned = " ".join(text.split())
    return cleaned if len(cleaned) <= limit else cleaned[: limit - 1] + "…"


def resolve_api_key(
    provider: LLMProvider, explicit_key: object | None = None
) -> str | None:
    """Ключ только из явного значения сеанса или переменной своего провайдера.

    Чужие переменные и хранилища секретов не читаются; пустой результат — None.
    """
    if provider is LLMProvider.local:
        return None
    if explicit_key is not None:
        raw = getattr(explicit_key, "get_secret_value", None)
        value = raw() if callable(raw) else explicit_key
        if isinstance(value, str) and value.strip():
            return value.strip()
    env_name = PROVIDER_ENV_KEYS.get(provider)
    if env_name is None:
        return None
    env_value = os.environ.get(env_name)
    return env_value.strip() if env_value and env_value.strip() else None


def _missing_key_message(provider: LLMProvider) -> str:
    env_name = PROVIDER_ENV_KEYS.get(provider, "")
    return (
        f"Не задан ключ API для режима {PROVIDER_LABELS[provider]}. "
        f"Введите ключ в поле (только память сеанса) или задайте {env_name}."
    )


@dataclass(frozen=True)
class LocalAIRuntime:
    """Пути локального окружения; discovery не запускает модель и не ходит в сеть."""

    project_root: Path
    python: Path
    worker: Path
    llama_cli: Path
    model: Path
    embedder_dir: Path
    tmp_root: Path
    cache_dir: Path
    deps_dir: Path

    @classmethod
    def discover(cls, project_root: Path | None = None) -> LocalAIRuntime:
        root = Path(project_root) if project_root is not None else Path(__file__).resolve().parents[3]
        rag = root / ".local-ai" / "rag"
        if os.name == "nt":
            python = rag / "venv" / "Scripts" / "python.exe"
            llama_cli = (
                root / ".local-ai" / "llama.cpp" / LLAMA_TAG / "llama-cli.exe"
            )
        else:
            python = rag / "venv" / "bin" / "python"
            llama_cli = root / ".local-ai" / "llama.cpp" / LLAMA_TAG / "llama-cli"
        return cls(
            project_root=root,
            python=python,
            worker=root / "tools" / "triz_gui_worker.py",
            llama_cli=llama_cli,
            model=root / ".local-ai" / MODEL_RELATIVE,
            embedder_dir=rag / EMBEDDER_RELATIVE,
            tmp_root=rag / "tmp",
            cache_dir=rag / "cache",
            deps_dir=root / ".deps",
        )

    def hardware_report(self, *, refresh: bool = False) -> HardwareReport:
        """Определить оборудование и локальный бэкенд (кэшируется, без сети)."""
        if refresh:
            clear_hardware_cache()
        return _cached_hardware_report(
            str(self.project_root),
            str(self.llama_cli),
            str(self.model),
            str(self.embedder_dir),
            str(self.python),
        )

    def availability(
        self,
        provider: LLMProvider = LLMProvider.local,
        retrieval_mode: str = "hybrid",
        *,
        hardware: HardwareReport | None = None,
        refresh_hardware: bool = False,
    ) -> RuntimeStatus:
        del retrieval_mode  # e5-small опционален и проверяется worker при поиске
        missing: list[str] = []
        report: HardwareReport | None = None
        if not self.python.is_file():
            missing.append(f"Python окружения .local-ai/rag/venv: {self.python}")
        if not self.worker.is_file():
            missing.append(f"worker: {self.worker}")
        need_local_llama = provider is LLMProvider.local
        if need_local_llama:
            if not self.llama_cli.is_file():
                missing.append(f"llama-cli CUDA: {self.llama_cli}")
            if not self.model.is_file():
                missing.append(f"модель Qwen3-8B Q4_K_M: {self.model}")
        if not self.deps_dir.is_dir():
            missing.append(f"каталог зависимостей: {self.deps_dir}")
        if provider is LLMProvider.local and not missing:
            report = hardware or self.hardware_report(refresh=refresh_hardware)
            if not report.backend_cpu_supported and not report.cuda_available:
                missing.append(
                    "бэкенд не поддерживает CPU inference, а CUDA недоступна"
                )
        if provider is LLMProvider.local:
            if missing:
                message = (
                    "Локальный ИИ недоступен: отсутствуют или не найдены компоненты ("
                    + "; ".join(missing)
                    + "). Штатный режим приложения доступен."
                )
                available = False
            else:
                available = True
                assert report is not None
                if report.cuda_available:
                    gpu = report.gpu_name or "NVIDIA GPU"
                    vram = f", {report.vram_mb} МБ VRAM" if report.vram_mb else ""
                    message = (
                        "Локальный ИИ доступен: офлайн Qwen3-8B Q4_K_M (CUDA, без LoRA): "
                        f"GPU-ускорение CUDA доступно ({gpu}{vram}). "
                        "Поиск e5-small опционален; при его отсутствии используется "
                        "лексический поиск или решения без контекста каталога. "
                        "Облако не используется."
                    )
                else:
                    warning = report.local_cpu_warning() or CPU_ACCELERATION_WARNING
                    if report.status is HardwareStatus.INSUFFICIENT_VRAM:
                        warning = (
                            "Недостаточно видеопамяти для GPU-ускорения. "
                            + warning
                        )
                    message = (
                        "Локальный ИИ доступен вручную: офлайн Qwen3-8B Q4_K_M "
                        "(без LoRA). "
                        + warning
                        + ". Штатный офлайн-режим не меняется; для облака выберите "
                        "провайдера явно."
                    )
            return RuntimeStatus(
                available=available,
                missing=missing,
                message=message,
                rag_python=str(self.python),
                worker=str(self.worker),
                llama_cli=str(self.llama_cli),
                model=str(self.model),
                hardware_status=report.status_text if report else "",
                hardware_warning=(report.local_cpu_warning() if report else ""),
                acceleration=(
                    "cuda" if report and report.cuda_available else
                    ("cpu" if report and report.local_available else "")
                ),
                local_cpu_only=bool(report and report.cpu_fallback_available),
            )
        label = PROVIDER_LABELS[provider]
        env_name = PROVIDER_ENV_KEYS.get(provider, "")
        if missing:
            message = (
                f"Режим {label} недоступен: отсутствуют или не найдены компоненты ("
                + "; ".join(missing)
                + "). Штатный режим приложения доступен."
            )
        else:
            message = (
                f"Режим {label} доступен: запросы к облачному сервису идут по HTTPS, "
                f"ключ берётся из поля сеанса или {env_name}; llama/GGUF/CUDA не требуются, "
                "локальный поиск работает. Штатный офлайн-режим не меняется."
            )
        return RuntimeStatus(
            available=not missing,
            missing=missing,
            message=message,
            rag_python=str(self.python),
            worker=str(self.worker),
            llama_cli=None,
            model=None,
        )


class LocalAIWorkerProcess(QObject):
    """Асинхронный контроллер одного worker-запроса (параллельные запуски запрещены)."""

    progress = Signal(object)
    task_card = Signal(object)
    clarification = Signal(object)
    result = Signal(object)
    error = Signal(object)
    cancelled = Signal(object)
    provider_check = Signal(object)
    models_listed = Signal(object)
    finished = Signal()

    def __init__(
        self,
        runtime: LocalAIRuntime | None = None,
        parent: QObject | None = None,
    ) -> None:
        super().__init__(parent)
        self.runtime = runtime or LocalAIRuntime.discover()
        self._process: QProcess | None = None
        self._request_id: str | None = None
        self._tmp_dir: Path | None = None
        self._stdout_buffer = b""
        self._stderr_buffer = b""
        self._terminal_received = False
        self._cancel_requested = False

    @property
    def busy(self) -> bool:
        return self._process is not None

    def availability(
        self,
        provider: LLMProvider = LLMProvider.local,
        retrieval_mode: str = "hybrid",
    ) -> RuntimeStatus:
        return self.runtime.availability(provider, retrieval_mode)

    def refresh_availability(
        self,
        provider: LLMProvider = LLMProvider.local,
        retrieval_mode: str = "hybrid",
    ) -> RuntimeStatus:
        return self.runtime.availability(provider, retrieval_mode, refresh_hardware=True)

    def hardware_report(self, *, refresh: bool = False) -> HardwareReport:
        return self.runtime.hardware_report(refresh=refresh)

    @staticmethod
    def _normalize_provider(provider: LLMProvider | str) -> LLMProvider:
        if isinstance(provider, LLMProvider):
            return provider
        try:
            return LLMProvider(provider)
        except ValueError as exc:
            raise LocalAIStartError("Неизвестный режим провайдера.") from exc

    def _payload_bytes(
        self,
        request: AnalyzeRequest | ProviderCheckRequest | ModelsRequest,
        secret: str | None,
    ) -> bytes:
        """JSON для stdin; ключ добавляется только в эфемерный payload, не в модель."""
        data = request.model_dump(mode="json")
        if secret:
            data["api_key"] = secret
        return json.dumps(data, ensure_ascii=False, separators=(",", ":")).encode("utf-8") + b"\n"

    def _make_tmp_dir(self) -> Path:
        try:
            self.runtime.tmp_root.mkdir(parents=True, exist_ok=True)
            tmp_dir = self.runtime.tmp_root / uuid.uuid4().hex
            tmp_dir.mkdir(parents=False, exist_ok=False)
            return tmp_dir
        except OSError as exc:
            raise LocalAIStartError(f"Не удалось создать временный каталог: {exc}") from exc

    def start_analysis(
        self,
        request_id: str,
        task: str,
        *,
        retrieval_mode: str = "hybrid",
        max_cards: int = 10,
        max_methods: int = 4,
        provider: LLMProvider | str = LLMProvider.local,
        api_key: object | None = None,
        model: str | None = None,
        user_edits: TaskContextEdits | None = None,
        cpu_only: bool = False,
        knowledge_db: str | None = None,
    ) -> None:
        """Запустить worker с задачей через stdin; при занятости или сбое — исключение."""
        if self._process is not None:
            raise LocalAIStartError(
                "Анализ или проверка подключения уже выполняется; "
                "дождитесь завершения или отмените его."
            )
        provider_enum = self._normalize_provider(provider)
        resolved_key: str | None = None
        if provider_enum is not LLMProvider.local:
            resolved_key = resolve_api_key(provider_enum, api_key)
            if not resolved_key:
                raise LocalAIStartError(_missing_key_message(provider_enum))
        status = self.runtime.availability(provider_enum, retrieval_mode)
        if not status.available:
            raise LocalAIStartError(status.message)
        cleaned = task.strip()
        if not cleaned:
            raise LocalAIStartError("Текст задачи пуст.")
        if len(cleaned) > MAX_TASK_CHARS:
            raise LocalAIStartError(f"Текст задачи длиннее {MAX_TASK_CHARS} символов.")
        tmp_dir = self._make_tmp_dir()
        try:
            request = AnalyzeRequest(
                id=request_id,
                task=cleaned,
                retrieval_mode=retrieval_mode,  # type: ignore[arg-type]
                max_cards=max_cards,
                max_methods=max_methods,
                tmp_dir=str(tmp_dir),
                provider=provider_enum,
                api_key=SecretStr(resolved_key) if resolved_key else None,
                model=model,
                user_edits=user_edits,
                cpu_only=bool(cpu_only) if provider_enum is LLMProvider.local else False,
                knowledge_db=knowledge_db,
            )
        except ValueError as exc:
            shutil.rmtree(tmp_dir, ignore_errors=True)
            raise LocalAIStartError(f"Некорректный запрос: {exc}") from exc
        payload = self._payload_bytes(request, resolved_key)
        self._start_process(request_id, payload, tmp_dir)

    def start_check(
        self,
        request_id: str,
        *,
        provider: LLMProvider | str = LLMProvider.opencode_go,
        api_key: object | None = None,
        model: str | None = None,
    ) -> None:
        """Проверить подключение минимальным запросом без данных пользователя."""
        if self._process is not None:
            raise LocalAIStartError(
                "Анализ или проверка подключения уже выполняется; "
                "дождитесь завершения или отмените его."
            )
        provider_enum = self._normalize_provider(provider)
        if provider_enum is LLMProvider.local:
            raise LocalAIStartError("Для локального режима проверка подключения не требуется.")
        resolved_key = resolve_api_key(provider_enum, api_key)
        if not resolved_key:
            raise LocalAIStartError(_missing_key_message(provider_enum))
        status = self.runtime.availability(provider_enum, retrieval_mode="lexical")
        if not status.available:
            raise LocalAIStartError(status.message)
        try:
            request = ProviderCheckRequest(
                id=request_id,
                provider=provider_enum,
                api_key=SecretStr(resolved_key),
                model=model,
            )
        except ValueError as exc:
            raise LocalAIStartError(f"Некорректный запрос проверки: {exc}") from exc
        tmp_dir = self._make_tmp_dir()
        payload = self._payload_bytes(request, resolved_key)
        self._start_process(request_id, payload, tmp_dir)

    def start_models(
        self,
        request_id: str,
        *,
        provider: LLMProvider | str = LLMProvider.opencode_go,
        api_key: object | None = None,
    ) -> None:
        """Запросить список доступных моделей облачного провайдера."""
        if self._process is not None:
            raise LocalAIStartError(
                "Запрос уже выполняется; дождитесь завершения или отмените его."
            )
        provider_enum = self._normalize_provider(provider)
        if provider_enum is LLMProvider.local:
            raise LocalAIStartError("Для локального режима список моделей не требуется.")
        resolved_key = resolve_api_key(provider_enum, api_key)
        if not resolved_key:
            raise LocalAIStartError(_missing_key_message(provider_enum))
        status = self.runtime.availability(provider_enum, retrieval_mode="lexical")
        if not status.available:
            raise LocalAIStartError(status.message)
        try:
            request = ModelsRequest(
                id=request_id,
                provider=provider_enum,
                api_key=SecretStr(resolved_key),
            )
        except ValueError as exc:
            raise LocalAIStartError(f"Некорректный запрос списка моделей: {exc}") from exc
        tmp_dir = self._make_tmp_dir()
        payload = self._payload_bytes(request, resolved_key)
        self._start_process(request_id, payload, tmp_dir)

    def _start_process(self, request_id: str, payload: bytes, tmp_dir: Path) -> None:
        process = QProcess(self)
        process.setProgram(str(self.runtime.python))
        process.setArguments(["-X", "utf8", "-u", str(self.runtime.worker)])
        process.setWorkingDirectory(str(self.runtime.project_root))
        process.setProcessChannelMode(QProcess.ProcessChannelMode.SeparateChannels)
        env = QProcessEnvironment.systemEnvironment()
        # Секрет передаётся только через stdin; переменные провайдеров в дочерний
        # процесс не наследуются, чтобы не было обходного пути и утечки в окружение.
        for secret_var in ("OPENCODE_GO_API_KEY", "DEEPSEEK_API_KEY", "OPENCODE_API_KEY"):
            env.remove(secret_var)
        for name, value in (
            ("PYTHONUTF8", "1"),
            ("PYTHONIOENCODING", "utf-8"),
            ("PYTHONNOUSERSITE", "1"),
            ("CUDA_CACHE_DISABLE", "1"),
            ("CUDA_CACHE_PATH", str(tmp_dir / "cache" / "cuda")),
            ("TEMP", str(tmp_dir)),
            ("TMP", str(tmp_dir)),
            ("TMPDIR", str(tmp_dir)),
            ("HF_HUB_OFFLINE", "1"),
            ("TRANSFORMERS_OFFLINE", "1"),
            ("HF_HUB_DISABLE_TELEMETRY", "1"),
            ("DO_NOT_TRACK", "1"),
            ("NO_COLOR", "1"),
        ):
            env.insert(name, value)
        process.setProcessEnvironment(env)
        self._process = process
        self._request_id = request_id
        self._tmp_dir = tmp_dir
        self._stdout_buffer = b""
        self._stderr_buffer = b""
        self._terminal_received = False
        self._cancel_requested = False
        process.readyReadStandardOutput.connect(self._read_stdout)
        process.readyReadStandardError.connect(self._read_stderr)
        process.finished.connect(self._on_process_finished)
        process.errorOccurred.connect(self._on_process_error)
        process.start()
        if process.write(payload) < 0:
            self._finalize(process, error_message="Не удалось передать запрос worker-процессу.")

    def send_answers(
        self,
        request_id: str,
        answers: list[AnswerGroup],
        *,
        round_no: int | None = None,
        finish: bool = False,
        user_edits: TaskContextEdits | None = None,
    ) -> bool:
        process = self._process
        if process is None or self._request_id != request_id:
            return False
        try:
            request = AnswersRequest(
                id=request_id,
                answers=answers,
                round=round_no,
                finish=finish,
                user_edits=user_edits,
            )
        except ValueError:
            return False
        payload = request.model_dump_json().encode("utf-8") + b"\n"
        return process.write(payload) >= 0

    def send_continue(
        self,
        request_id: str,
        *,
        round_no: int | None = None,
        finish: bool = False,
        user_edits: TaskContextEdits | None = None,
    ) -> bool:
        process = self._process
        if process is None or self._request_id != request_id:
            return False
        try:
            request = ContinueRequest(
                id=request_id,
                round=round_no,
                finish=finish,
                user_edits=user_edits,
            )
        except ValueError:
            return False
        payload = request.model_dump_json().encode("utf-8") + b"\n"
        return process.write(payload) >= 0

    def cancel(self) -> None:
        """Попросить worker остановить llama-cli; при зависании — принудительно."""
        process = self._process
        request_id = self._request_id
        if process is None or request_id is None or self._cancel_requested:
            return
        self._cancel_requested = True
        try:
            payload = CancelRequest(id=request_id).model_dump_json().encode("utf-8") + b"\n"
            process.write(payload)
            process.waitForBytesWritten(500)
        except Exception:  # noqa: BLE001, S110 — отмена не должна падать
            pass
        QTimer.singleShot(4000, lambda: self._force_kill(process, request_id))

    def shutdown(self) -> None:
        """Отмена при закрытии окна: остановить worker и гарантированно очистить tmp."""
        process = self._process
        request_id = self._request_id
        if process is not None and request_id is not None:
            self.cancel()
            if not process.waitForFinished(2500):
                self._kill_tree(process)
                process.kill()
                process.waitForFinished(1500)
            if self._process is process:
                self._finalize(process)
        self._cleanup_tmp()

    def _read_stdout(self) -> None:
        process = self._process
        if process is None:
            return
        self._consume_stdout(process, final=False)

    def _consume_stdout(self, process: QProcess, *, final: bool) -> None:
        self._stdout_buffer += process.readAllStandardOutput().data()
        while b"\n" in self._stdout_buffer:
            line, self._stdout_buffer = self._stdout_buffer.split(b"\n", 1)
            line = line.strip()
            if line:
                self._handle_line(line)
        if final and self._stdout_buffer.strip():
            line = self._stdout_buffer.strip()
            self._stdout_buffer = b""
            self._handle_line(line)

    def _handle_line(self, line: bytes) -> None:
        try:
            message = parse_worker_message(line)
        except Exception as exc:  # noqa: BLE001 — защита от некорректного протокола
            self._protocol_error(f"Некорректное сообщение worker: {exc}")
            return
        if message.id != self._request_id:
            return
        if isinstance(message, ProgressMessage):
            self.progress.emit(message)
        elif isinstance(message, TaskCardMessage):
            self.task_card.emit(message)
        elif isinstance(message, ClarificationMessage):
            self.clarification.emit(message)
        elif isinstance(message, ResultMessage):
            self._terminal_received = True
            self.result.emit(message)
            self._close_stdin_gracefully()
        elif isinstance(message, ErrorMessage):
            self._terminal_received = True
            self.error.emit(message)
            self._close_stdin_gracefully()
        elif isinstance(message, CancelledMessage):
            self._terminal_received = True
            self.cancelled.emit(message)
            self._close_stdin_gracefully()
        elif isinstance(message, ProviderCheckMessage):
            self._terminal_received = True
            self.provider_check.emit(message)
            self._close_stdin_gracefully()
        elif isinstance(message, ModelsMessage):
            self._terminal_received = True
            self.models_listed.emit(message)
            self._close_stdin_gracefully()

    def _protocol_error(self, text: str) -> None:
        if self._terminal_received or self._request_id is None:
            return
        self._terminal_received = True
        self.error.emit(
            ErrorMessage(id=self._request_id, code="internal", message=_short(text, 3500))
        )
        self._close_stdin_gracefully()

    def _close_stdin_gracefully(self) -> None:
        process = self._process
        request_id = self._request_id
        if process is None or request_id is None:
            return
        process.closeWriteChannel()
        QTimer.singleShot(3000, lambda: self._force_kill(process, request_id))

    def _read_stderr(self) -> None:
        process = self._process
        if process is None:
            return
        data = process.readAllStandardError().data()
        if data:
            self._stderr_buffer = (self._stderr_buffer + data)[-MAX_STDERR_BUFFER:]

    def _on_process_finished(
        self, exit_code: int, exit_status: QProcess.ExitStatus
    ) -> None:
        process = self._process
        if process is None or process is not self.sender():
            return
        message = None
        if not self._terminal_received and not self._cancel_requested:
            tail = _short(self._stderr_buffer.decode("utf-8", errors="replace"), 1500)
            message = (
                f"Worker завершился без результата (код {exit_code}, статус {exit_status.name})"
                + (f": {tail}" if tail else "")
            )
        self._finalize(process, error_message=message)

    def _on_process_error(self, error: QProcess.ProcessError) -> None:
        process = self._process
        if process is None or process is not self.sender():
            return
        if error == QProcess.ProcessError.FailedToStart:
            self._finalize(
                process,
                error_message=f"Не удалось запустить worker: {process.errorString()}",
            )
        elif error in (
            QProcess.ProcessError.Crashed,
            QProcess.ProcessError.Timedout,
        ):
            tail = _short(self._stderr_buffer.decode("utf-8", errors="replace"), 1500)
            self._finalize(
                process,
                error_message="Worker аварийно завершился"
                + (f": {tail}" if tail else ""),
            )

    def _finalize(self, process: QProcess, *, error_message: str | None = None) -> None:
        if self._process is not process:
            return
        request_id = self._request_id or ""
        self._consume_stdout(process, final=True)
        self._read_stderr()
        if not self._terminal_received:
            self._terminal_received = True
            if self._cancel_requested:
                self.cancelled.emit(CancelledMessage(id=request_id))
            elif error_message is not None:
                self.error.emit(
                    ErrorMessage(
                        id=request_id or "unknown",
                        code="internal",
                        message=_short(error_message, 3500) or "Ошибка worker-процесса",
                    )
                )
        self._cleanup_tmp()
        self._stdout_buffer = b""
        self._stderr_buffer = b""
        self._process = None
        self._request_id = None
        self._terminal_received = False
        self._cancel_requested = False
        process.deleteLater()
        self.finished.emit()

    def _force_kill(self, process: QProcess, request_id: str) -> None:
        if self._process is not process or self._request_id != request_id:
            return
        self._kill_tree(process)
        process.kill()
        process.waitForFinished(1500)
        if self._process is process:
            self._finalize(process)

    @staticmethod
    def _kill_tree(process: QProcess) -> None:
        """Остановить дерево процессов (worker + дочерний llama-cli) без shell."""
        if os.name != "nt":
            return
        pid = process.processId()
        if not pid:
            return
        QProcess.execute("taskkill", ["/PID", str(pid), "/T", "/F"])

    def _cleanup_tmp(self) -> None:
        tmp_dir = self._tmp_dir
        self._tmp_dir = None
        if tmp_dir is not None:
            shutil.rmtree(tmp_dir, ignore_errors=True)

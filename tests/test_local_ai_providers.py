"""Мок-тесты облачных провайдеров: контракт, runner, worker и отсутствие утечек."""

from __future__ import annotations

import io
import json
import socket
import sys
import threading
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any, Self

import pytest
from pydantic import ValidationError

ROOT = Path(__file__).resolve().parent.parent
TESTS = Path(__file__).resolve().parent
for _path in (TESTS, ROOT / "tools", ROOT / "src", ROOT / ".deps"):
    if str(_path) not in sys.path:
        sys.path.insert(0, str(_path))

import triz_api_runner
import triz_catalog
import triz_gui_worker
import triz_pipeline
from local_ai_helpers import TASK, FakeProcedureRunner, make_result

from triz_dss.application.local_ai import (
    AnalyzeRequest,
    AnswerGroup,
    AnswerItem,
    CancelledMessage,
    ClarificationMessage,
    ErrorMessage,
    LLMProvider,
    LocalAIResult,
    ModelInfo,
    ModelsMessage,
    ModelsRequest,
    ProviderCheckMessage,
    ProviderCheckRequest,
    ResultMessage,
    parse_worker_message,
)


def _header(headers: dict[str, str], name: str) -> str | None:
    lowered = name.lower()
    for key, value in headers.items():
        if key.lower() == lowered:
            return value
    return None


class FakeResponse:
    def __init__(self, payload: dict[str, Any] | bytes, status: int = 200) -> None:
        self.status = status
        if isinstance(payload, bytes):
            self._data = payload
        else:
            self._data = json.dumps(payload, ensure_ascii=False).encode("utf-8")

    def read(self, amt: int = -1) -> bytes:
        if amt is None or amt < 0:
            return self._data
        return self._data[:amt]

    def getcode(self) -> int:
        return self.status

    def __enter__(self) -> Self:
        return self

    def __exit__(self, *_args: object) -> bool:
        return False


class FakeOpener:
    def __init__(self, outcome: Any) -> None:
        self.outcome = outcome
        self.calls: list[dict[str, Any]] = []

    def open(self, request: urllib.request.Request, timeout: float | None = None) -> Any:
        body = json.loads(request.data.decode("utf-8")) if request.data else None
        self.calls.append(
            {
                "request": request,
                "timeout": timeout,
                "body": body,
                "headers": dict(request.header_items()),
            }
        )
        if callable(self.outcome):
            return self.outcome(request, timeout)
        if isinstance(self.outcome, BaseException):
            raise self.outcome
        if isinstance(self.outcome, FakeResponse):
            return self.outcome
        return FakeResponse(self.outcome)


def _ok_payload(content: str = '{"ok": true}') -> dict[str, Any]:
    return {
        "choices": [
            {
                "message": {"role": "assistant", "content": content},
                "finish_reason": "stop",
            }
        ]
    }


def _http_error(url: str, code: int, body: bytes = b"") -> urllib.error.HTTPError:
    return urllib.error.HTTPError(url, code, "err", {}, io.BytesIO(body))


# ------------------------------------------------------------------ contract


def test_provider_selection_and_secret_not_in_persisted_models() -> None:
    local = AnalyzeRequest(id="req-1", task="задача", tmp_dir="x")
    assert local.provider is LLMProvider.local
    assert local.api_key is None
    assert "api_key" not in local.model_dump()
    assert "api_key" not in local.model_dump_json()

    secret = "SECRET_PROVIDER_KEY_123"
    for provider in (LLMProvider.opencode_go, LLMProvider.deepseek):
        request = AnalyzeRequest(
            id="req-2",
            task="задача",
            tmp_dir="x",
            provider=provider,
            api_key=secret,
        )
        assert request.provider is provider
        assert request.api_key is not None
        assert request.api_key.get_secret_value() == secret
        assert secret not in request.model_dump_json()
        assert secret not in repr(request)
        assert "api_key" not in request.model_dump()
        assert "api_key" not in json.loads(request.model_dump_json())

    with pytest.raises(ValidationError):
        AnalyzeRequest(id="req-1", task="задача", tmp_dir="x", provider="unknown")
    with pytest.raises(ValidationError, match="ключ API"):
        AnalyzeRequest(id="req-1", task="задача", tmp_dir="x", provider="deepseek")
    with pytest.raises(ValidationError, match="ключ API"):
        AnalyzeRequest(
            id="req-1", task="задача", tmp_dir="x", provider="opencode_go", api_key="   "
        )

    check_secret = "SECRET_CHECK_KEY_456"
    check = ProviderCheckRequest(
        id="chk-1", provider=LLMProvider.deepseek, api_key=check_secret
    )
    assert check_secret not in check.model_dump_json()
    assert check_secret not in repr(check)
    assert "api_key" not in check.model_dump()
    with pytest.raises(ValidationError):
        ProviderCheckRequest(id="chk-1", provider="local", api_key="x")
    with pytest.raises(ValidationError):
        ProviderCheckRequest(id="chk-1", provider="opencode_go")
    with pytest.raises(ValidationError):
        ProviderCheckRequest(
            id="chk-1", provider="opencode_go", api_key="secret", extra="no"  # type: ignore[call-arg]
        )

    message = ProviderCheckMessage(
        id="chk-1", provider="opencode_go", ok=True, message="Подключение подтверждено."
    )
    parsed = parse_worker_message(message.model_dump_json())
    assert isinstance(parsed, ProviderCheckMessage)
    assert parsed.ok is True and parsed.provider is LLMProvider.opencode_go
    with pytest.raises(ValidationError):
        ProviderCheckMessage(id="chk-1", provider="unknown", ok=True, message="x")
    local_message = ProviderCheckMessage(id="chk-1", provider="local", ok=True, message="x")
    assert local_message.provider is LLMProvider.local


def test_result_provider_and_offline_consistency() -> None:
    local = make_result()
    assert local.provider is LLMProvider.local and local.offline is True
    data = json.loads(local.model_dump_json())
    data["offline"] = False
    with pytest.raises(ValidationError):
        LocalAIResult.model_validate(data)
    data = json.loads(local.model_dump_json())
    data["provider"] = "deepseek"
    data["offline"] = False
    cloud = LocalAIResult.model_validate(data)
    assert cloud.provider is LLMProvider.deepseek and cloud.offline is False
    data["offline"] = True
    with pytest.raises(ValidationError):
        LocalAIResult.model_validate(data)


# ------------------------------------------------------------------ API runner


def test_go_runner_endpoint_headers_model_prompt_and_stable_session(
    tmp_path: Path,
) -> None:
    opener = FakeOpener(_ok_payload())
    work_root = tmp_path / "work"
    runner = triz_api_runner.ApiChatRunner(
        "opencode_go",
        "go-key-123",
        timeout=5,
        opener=opener,
        work_root=work_root,
        session_id="req-abc",
    )
    first = runner(prompt="Верни JSON-объект. /no_think", stage="analysis", attempt=1)
    second = runner(prompt="Ещё JSON /no_think", stage="critique", attempt=2)
    assert first == second == '{"ok": true}'
    assert len(opener.calls) == 2
    for call in opener.calls:
        request = call["request"]
        assert request.full_url == (
            "https://opencode.ai/inference/go/openai/v1/chat/completions"
        )
        assert request.get_method() == "POST"
        assert _header(call["headers"], "Authorization") == "Bearer go-key-123"
        assert _header(call["headers"], "User-Agent") == triz_api_runner.USER_AGENT
        assert "TRIZ-DSS" in (_header(call["headers"], "User-Agent") or "")
        session_header = _header(call["headers"], "x-opencode-session")
        assert session_header == runner.session_id
        assert session_header is not None and session_header.startswith("ses_triz_")
        assert call["body"]["model"] == "deepseek-v4.1-flash"
        assert call["body"]["stream"] is False
        assert call["body"]["thinking"] == {"type": "disabled"}
        assert call["body"]["response_format"] == {"type": "json_object"}
        content = call["body"]["messages"][0]["content"]
        assert "/no_think" not in content
        assert "JSON" in content
        assert call["timeout"] == 5
    assert [c["body"]["max_tokens"] for c in opener.calls] == [
        triz_api_runner.CLOUD_MIN_MAX_TOKENS["analysis"],
        triz_api_runner.CLOUD_MIN_MAX_TOKENS["critique"],
    ]
    assert opener.calls[0]["body"]["messages"][0]["content"] != (
        opener.calls[1]["body"]["messages"][0]["content"]
    )
    assert [call["stage"] for call in runner.calls] == ["analysis", "critique"]
    assert runner.calls[0]["provider"] == "opencode_go"
    assert runner.calls[0]["model"] == "deepseek-v4.1-flash"
    assert "go-key-123" not in json.dumps(runner.calls)
    assert "go-key-123" not in repr(runner)
    # Runner не создаёт файлов и не пишет ключ в work_root.
    assert not work_root.exists()


def test_deepseek_runner_uses_own_endpoint_key_and_model() -> None:
    opener = FakeOpener(_ok_payload('{"selected": []}'))
    runner = triz_api_runner.ApiChatRunner(
        "deepseek", "ds-key-456", timeout=5, opener=opener, session_id="req-ds"
    )
    answer = runner(prompt="Верни JSON /no_think", stage="selection", attempt=1)
    assert answer == '{"selected": []}'
    call = opener.calls[0]
    assert call["request"].full_url == "https://api.deepseek.com/chat/completions"
    assert call["body"]["model"] == "deepseek-flash"
    assert call["body"]["thinking"] == {"type": "disabled"}
    assert call["body"]["response_format"] == {"type": "json_object"}
    assert _header(call["headers"], "Authorization") == "Bearer ds-key-456"
    assert _header(call["headers"], "User-Agent") == triz_api_runner.USER_AGENT
    assert _header(call["headers"], "x-opencode-session") is None
    assert "/no_think" not in call["body"]["messages"][0]["content"]
    assert "ds-key-456" not in json.dumps(runner.calls)
    assert "ds-key-456" not in repr(runner)


def test_runner_does_not_switch_provider_or_key_on_401() -> None:
    go_url = triz_api_runner.PROVIDER_ENDPOINTS["opencode_go"]
    secret_body = b"echo secret-key-go and user text"
    opener = FakeOpener(_http_error(go_url, 401, secret_body))
    runner = triz_api_runner.ApiChatRunner("opencode_go", "secret-key-go", opener=opener)
    with pytest.raises(triz_pipeline.LLMError) as exc_info:
        runner(prompt="задача /no_think", stage="analysis", attempt=1)
    text = str(exc_info.value)
    assert "HTTP 401" in text and "авторизац" in text.lower()
    assert "secret-key-go" not in text
    assert "echo secret" not in text
    assert len(opener.calls) == 1
    assert opener.calls[0]["request"].full_url == go_url
    assert runner.calls == []


@pytest.mark.parametrize(
    ("status", "expected"),
    [
        (401, "HTTP 401"),
        (403, "HTTP 403"),
        (408, "HTTP 408"),
        (429, "HTTP 429"),
        (500, "HTTP 500"),
        (504, "HTTP 504"),
        (302, "HTTP 302"),
    ],
)
def test_safe_http_errors_do_not_echo_secret_or_body(status: int, expected: str) -> None:
    url = triz_api_runner.PROVIDER_ENDPOINTS["deepseek"]
    opener = FakeOpener(_http_error(url, status, b"PRIVATE_BODY_AND_KEY"))
    runner = triz_api_runner.ApiChatRunner("deepseek", "SECRET_KEY_XYZ", opener=opener)
    with pytest.raises(triz_pipeline.LLMError) as exc_info:
        runner(prompt="секретный текст пользователя", stage="analysis", attempt=1)
    message = str(exc_info.value)
    assert expected in message
    assert "SECRET_KEY_XYZ" not in message
    assert "PRIVATE_BODY" not in message
    assert "секретный текст" not in message
    assert len(opener.calls) == 1


def test_runner_retries_transient_network_error_then_succeeds() -> None:
    calls = 0

    def outcome(_request: urllib.request.Request, _timeout: float | None) -> FakeResponse:
        nonlocal calls
        calls += 1
        if calls <= 2:
            raise urllib.error.URLError(ConnectionResetError("connection reset"))
        return FakeResponse(_ok_payload('{"ok": true}'))

    opener = FakeOpener(outcome)
    runner = triz_api_runner.ApiChatRunner(
        "opencode_go",
        "retry-key",
        timeout=5,
        opener=opener,
        retry_delay=0,
    )
    assert runner(
        prompt="Верни JSON /no_think", stage="application", attempt=1
    ) == '{"ok": true}'
    assert calls == 3
    assert len(opener.calls) == 3
    assert runner.calls[0]["network_retries"] == 2
    assert "retry-key" not in json.dumps(runner.calls)


def test_runner_persistent_network_error_is_clear_and_bounded() -> None:
    opener = FakeOpener(
        urllib.error.URLError(socket.gaierror(-2, "Name or service not known"))
    )
    runner = triz_api_runner.ApiChatRunner(
        "deepseek",
        "secret-network-key",
        timeout=5,
        opener=opener,
        retry_delay=0,
    )
    with pytest.raises(triz_pipeline.LLMError) as exc_info:
        runner(prompt="секретный текст задачи", stage="application", attempt=1)
    message = str(exc_info.value)
    assert "не удалось подключиться к сервису (сеть или TLS)" in message
    assert "DNS" in message
    assert "secret-network-key" not in message
    assert "секретный текст" not in message
    assert len(opener.calls) == 3


def test_runner_cancel_interrupts_network_retry_delay() -> None:
    event = threading.Event()
    opener = FakeOpener(
        urllib.error.URLError(ConnectionResetError("connection reset"))
    )
    runner = triz_api_runner.ApiChatRunner(
        "opencode_go",
        "cancel-retry-key",
        timeout=5,
        opener=opener,
        retry_delay=5,
        cancel_event=event,
    )
    timer = threading.Timer(0.1, event.set)
    timer.start()
    started = time.monotonic()
    try:
        with pytest.raises(triz_pipeline.PipelineCancelled):
            runner(prompt="задача", stage="application", attempt=1)
    finally:
        timer.cancel()
    assert time.monotonic() - started < 0.7
    assert len(opener.calls) == 1


def test_runner_network_retries_can_be_disabled() -> None:
    opener = FakeOpener(urllib.error.URLError(ConnectionResetError("reset")))
    runner = triz_api_runner.ApiChatRunner(
        "deepseek", "key-1", timeout=5, opener=opener, network_retries=0
    )
    with pytest.raises(triz_pipeline.LLMError, match="соединение прервано"):
        runner(prompt="x", stage="application", attempt=1)
    assert len(opener.calls) == 1


def test_runner_timeout_is_bounded_and_does_not_retry() -> None:
    def slow(_request: urllib.request.Request, _timeout: float | None) -> FakeResponse:
        time.sleep(0.8)
        return FakeResponse(_ok_payload())

    opener = FakeOpener(slow)
    runner = triz_api_runner.ApiChatRunner("deepseek", "timeout-key", timeout=0.15, opener=opener)
    started = time.monotonic()
    with pytest.raises(triz_pipeline.LLMError, match="тайм-аут"):
        runner(prompt="задача", stage="analysis", attempt=1)
    assert time.monotonic() - started < 0.7
    assert len(opener.calls) == 1
    assert runner.calls == []


def test_runner_cancel_interrupts_waiting_request() -> None:
    def slow(_request: urllib.request.Request, _timeout: float | None) -> FakeResponse:
        time.sleep(0.8)
        return FakeResponse(_ok_payload())

    event = threading.Event()
    opener = FakeOpener(slow)
    runner = triz_api_runner.ApiChatRunner(
        "opencode_go", "cancel-key", timeout=5, opener=opener, cancel_event=event
    )
    timer = threading.Timer(0.1, event.set)
    timer.start()
    started = time.monotonic()
    try:
        with pytest.raises(triz_pipeline.PipelineCancelled):
            runner(prompt="задача", stage="analysis", attempt=1)
    finally:
        timer.cancel()
    assert time.monotonic() - started < 0.7
    assert runner.cancel_event.is_set()


def test_runner_invalid_responses_are_safe_errors() -> None:
    opener = FakeOpener(b"not json")
    runner = triz_api_runner.ApiChatRunner("deepseek", "key-1", opener=opener)
    with pytest.raises(triz_pipeline.LLMError, match="некорректный JSON"):
        runner(prompt="x", stage="analysis", attempt=1)

    opener = FakeOpener({"choices": []})
    runner = triz_api_runner.ApiChatRunner("deepseek", "key-1", opener=opener)
    with pytest.raises(triz_pipeline.LLMError, match="не вернул вариантов"):
        runner(prompt="x", stage="analysis", attempt=1)

    opener = FakeOpener(
        {"choices": [{"message": {"content": ""}, "finish_reason": "length"}]}
    )
    runner = triz_api_runner.ApiChatRunner("deepseek", "key-1", opener=opener)
    with pytest.raises(triz_pipeline.LLMError, match="обрезан"):
        runner(prompt="x", stage="analysis", attempt=1)

    opener = FakeOpener({"choices": [{"message": {"content": None}}]})
    runner = triz_api_runner.ApiChatRunner("deepseek", "key-1", opener=opener)
    with pytest.raises(triz_pipeline.LLMError, match="пустой ответ"):
        runner(prompt="x", stage="analysis", attempt=1)


def test_check_connection_sends_minimal_request_without_user_data() -> None:
    opener = FakeOpener(_ok_payload("ok"))
    runner = triz_api_runner.ApiChatRunner(
        "opencode_go", "check-key-1", timeout=20, opener=opener, session_id="check-1"
    )
    message = runner.check_connection()
    assert "подтверждено" in message.lower()
    call = opener.calls[0]
    assert call["request"].full_url == (
        "https://opencode.ai/inference/go/openai/v1/chat/completions"
    )
    assert call["body"]["model"] == "deepseek-v4.1-flash"
    assert call["body"]["messages"] == [{"role": "user", "content": "ping"}]
    assert call["body"]["thinking"] == {"type": "disabled"}
    assert call["body"]["max_tokens"] <= 8
    assert _header(call["headers"], "x-opencode-session") == runner.session_id
    assert _header(call["headers"], "Authorization") == "Bearer check-key-1"
    assert runner.calls == []

    opener401 = FakeOpener(
        _http_error(triz_api_runner.PROVIDER_ENDPOINTS["deepseek"], 401)
    )
    ds_runner = triz_api_runner.ApiChatRunner(
        "deepseek", "check-key-ds", timeout=20, opener=opener401
    )
    with pytest.raises(triz_pipeline.LLMError, match="HTTP 401"):
        ds_runner.check_connection()


def test_redirect_disabled_and_input_validation() -> None:
    handler = triz_api_runner._NoRedirectHandler()
    request = urllib.request.Request("https://opencode.ai/x")
    assert (
        handler.redirect_request(request, None, 302, "Found", {}, "https://evil.example")
        is None
    )
    with pytest.raises(ValueError):
        triz_api_runner._validate_endpoint("http://opencode.ai/x")
    with pytest.raises(ValueError):
        triz_api_runner.ApiChatRunner("unknown", "key")
    with pytest.raises(ValueError, match="формат ключа"):
        triz_api_runner.ApiChatRunner("deepseek", "bad key\nInjected: 1")
    with pytest.raises(ValueError, match="тайм-аут"):
        triz_api_runner.ApiChatRunner("deepseek", "key-1", timeout=0)
    assert triz_api_runner.clean_prompt("Текст /no_think\n/no_think") == "Текст"


# ------------------------------------------------------------------ worker


def test_cloud_worker_resource_check_skips_llama_gguf_and_cuda(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(triz_gui_worker, "LLAMA_CLI", tmp_path / "no-llama-cli.exe")
    monkeypatch.setattr(triz_gui_worker, "MODEL_PATH", tmp_path / "no-model.gguf")
    monkeypatch.setattr(triz_gui_worker.triz_search, "verify_model_files", lambda _dir: None)
    assert triz_gui_worker.check_resources("deepseek", "hybrid") == []
    assert triz_gui_worker.check_resources("opencode_go", "lexical") == []
    local_missing = triz_gui_worker.check_resources("local", "hybrid")
    assert any("llama-cli" in item for item in local_missing)
    assert any("GGUF" in item for item in local_missing)

    def broken(_dir: Path) -> None:
        raise triz_gui_worker.triz_search.SearchError("нет эмбеддера")

    monkeypatch.setattr(triz_gui_worker.triz_search, "verify_model_files", broken)
    hybrid_missing = triz_gui_worker.check_resources("deepseek", "hybrid")
    assert hybrid_missing == []
    # e5-small необязателен: его отсутствие не блокирует режим, будет лексический поиск.
    assert triz_gui_worker.check_resources("deepseek", "lexical") == []


def test_cloud_worker_session_keeps_flow_and_no_secret_leak(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    secret = "SECRET_CLOUD_WORKER_KEY_789"
    tmp_root = tmp_path / "tmp"
    request = AnalyzeRequest(
        id="req-cloud",
        task=TASK,
        retrieval_mode="lexical",
        max_cards=5,
        max_methods=2,
        tmp_dir=str(tmp_root / "job-cloud"),
        provider=LLMProvider.deepseek,
        api_key=secret,
    )
    assert secret not in request.model_dump_json()
    cards = triz_catalog.build_cards()
    messages: list[Any] = []
    lock = threading.Lock()

    def capture(message: Any) -> None:
        with lock:
            messages.append(message)

    monkeypatch.setattr(triz_gui_worker, "emit_model", capture)
    runner = FakeProcedureRunner()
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
    method = clarification.methods[0]
    assert method.questions == [
        "Есть ли доступ к наружной поверхности?",
        "Материал стенки известен?",
    ]
    assert session.provide_answers(
        [
            AnswerGroup(
                id=method.id,
                answers=[
                    AnswerItem(question=question, answer="") for question in method.questions
                ],
            )
        ],
        round_no=clarification.round,
    )
    thread.join(timeout=15)
    assert not thread.is_alive()
    assert not any(isinstance(m, ErrorMessage) for m in messages)
    clarifications = [
        message for message in messages if isinstance(message, ClarificationMessage)
    ]
    assert len(clarifications) == 1
    assert clarifications[0].round == 1
    assert clarifications[0].methods[0].questions == method.questions
    result_messages = [m for m in messages if isinstance(m, ResultMessage)]
    assert len(result_messages) == 1
    result = result_messages[0].result
    assert result.provider is LLMProvider.deepseek
    assert result.offline is False
    assert result.answers_used is False
    dumped = "\n".join(m.model_dump_json() for m in messages)
    assert secret not in dumped
    assert secret not in result.model_dump_json()
    assert all(secret not in prompt for _stage, prompt in runner.prompts)
    assert not (tmp_root / "job-cloud").exists()


def test_worker_default_runner_selects_cloud_provider(tmp_path: Path) -> None:
    secret = "SECRET_DEFAULT_RUNNER"
    for provider, model, endpoint in (
        (
            LLMProvider.opencode_go,
            "deepseek-v4.1-flash",
            "https://opencode.ai/inference/go/openai/v1/chat/completions",
        ),
        (LLMProvider.deepseek, "deepseek-flash", "https://api.deepseek.com/chat/completions"),
    ):
        request = AnalyzeRequest(
            id=f"req-{provider.value}",
            task=TASK,
            tmp_dir=str(tmp_path / "job"),
            provider=provider,
            api_key=secret,
        )
        session = triz_gui_worker.WorkerSession(request)
        job_tmp = tmp_path / ready_job_dir_name(provider)
        runner = session._default_runner(job_tmp)
        assert isinstance(runner, triz_api_runner.ApiChatRunner)
        assert runner.provider == provider.value
        assert runner.model == model
        assert runner.endpoint == endpoint
        assert runner.work_root == job_tmp
        assert runner.cancel_event is session.cancel_event
        assert runner.session_id.startswith("ses_triz_")
        assert secret not in repr(runner)
        assert runner.calls == []


def ready_job_dir_name(provider: LLMProvider) -> str:
    return f"job-{provider.value}"


def test_worker_redacts_secret_from_validation_error() -> None:
    secret = "SECRET_VALIDATION_KEY_000"
    line = json.dumps(
        {
            "type": "analyze",
            "id": "req-bad",
            "task": "задача",
            "tmp_dir": "x",
            "provider": "deepseek",
            "api_key": secret,
            "max_cards": 100,
        }
    )
    with pytest.raises(ValidationError) as exc_info:
        triz_gui_worker.parse_client_message(line)
    detail = triz_gui_worker._parse_error_detail(line, exc_info.value)
    assert secret not in detail
    assert "input_value" not in detail
    assert secret not in triz_gui_worker._redact_secrets(line, str(exc_info.value))
    assert triz_gui_worker._redact_secrets(line, f"bad {secret}") == "bad ***"

    check_line = json.dumps(
        {
            "type": "check",
            "id": "chk-bad",
            "provider": "local",
            "api_key": secret,
        }
    )
    with pytest.raises(ValidationError) as check_exc:
        triz_gui_worker.parse_client_message(check_line)
    check_detail = triz_gui_worker._parse_error_detail(check_line, check_exc.value)
    assert secret not in check_detail
    assert "input_value" not in check_detail
    assert "SECRET" not in check_detail


def test_provider_check_session_success_error_and_cancel(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    secret = "SECRET_CHECK_SESSION_KEY"
    messages: list[Any] = []
    monkeypatch.setattr(triz_gui_worker, "emit_model", messages.append)

    class GoodRunner:
        def __init__(self) -> None:
            self.cancelled = False

        def cancel(self) -> None:
            self.cancelled = True

        def check_connection(self) -> str:
            return "Подключение к DeepSeek API подтверждено (модель deepseek-flash)."

    seen: list[tuple[str, str, threading.Event]] = []

    def factory(provider: str, key: str, event: threading.Event) -> GoodRunner:
        seen.append((provider, key, event))
        return GoodRunner()

    request = ProviderCheckRequest(
        id="chk-ok", provider=LLMProvider.deepseek, api_key=secret
    )
    session = triz_gui_worker.ProviderCheckSession(request, runner_factory=factory)
    session.run()
    assert session.finished.is_set()
    assert seen == [("deepseek", secret, session.cancel_event)]
    assert len(messages) == 1
    message = messages[0]
    assert isinstance(message, ProviderCheckMessage)
    assert message.ok is True and message.provider is LLMProvider.deepseek
    assert secret not in message.model_dump_json()

    messages.clear()

    class ErrorRunner:
        def cancel(self) -> None:
            pass

        def check_connection(self) -> str:
            raise triz_pipeline.LLMError(
                "OpenCode Go: ошибка авторизации (HTTP 401). Проверьте ключ API."
            )

    error_request = ProviderCheckRequest(
        id="chk-err", provider=LLMProvider.opencode_go, api_key=secret
    )
    error_session = triz_gui_worker.ProviderCheckSession(
        error_request, runner_factory=lambda _p, _k, _e: ErrorRunner()
    )
    error_session.run()
    error_message = messages[0]
    assert isinstance(error_message, ProviderCheckMessage)
    assert error_message.ok is False and "HTTP 401" in error_message.message
    assert secret not in error_message.model_dump_json()

    messages.clear()

    class BoomRunner:
        def cancel(self) -> None:
            pass

        def check_connection(self) -> str:
            raise RuntimeError(f"boom {secret}")

    boom_request = ProviderCheckRequest(
        id="chk-boom", provider=LLMProvider.deepseek, api_key=secret
    )
    boom_session = triz_gui_worker.ProviderCheckSession(
        boom_request, runner_factory=lambda _p, _k, _e: BoomRunner()
    )
    boom_session.run()
    boom_message = messages[0]
    assert isinstance(boom_message, ProviderCheckMessage)
    assert boom_message.ok is False
    assert secret not in boom_message.message

    messages.clear()
    cancel_event_holder: dict[str, threading.Event] = {}

    class BlockingRunner:
        def __init__(self, event: threading.Event) -> None:
            self.event = event

        def cancel(self) -> None:
            self.event.set()

        def check_connection(self) -> str:
            while not self.event.wait(0.05):
                pass
            raise triz_pipeline.PipelineCancelled("Проверка подключения отменена пользователем")

    def blocking_factory(_p: str, _k: str, event: threading.Event) -> BlockingRunner:
        cancel_event_holder["event"] = event
        return BlockingRunner(event)

    cancel_request = ProviderCheckRequest(
        id="chk-cancel", provider=LLMProvider.opencode_go, api_key=secret
    )
    cancel_session = triz_gui_worker.ProviderCheckSession(
        cancel_request, runner_factory=blocking_factory
    )
    thread = threading.Thread(target=cancel_session.run, daemon=True)
    thread.start()
    deadline = time.monotonic() + 5
    while "event" not in cancel_event_holder and time.monotonic() < deadline:
        time.sleep(0.01)
    cancel_session.cancel()
    thread.join(timeout=5)
    assert not thread.is_alive()
    assert cancel_session.finished.is_set()
    assert any(isinstance(m, CancelledMessage) and m.id == "chk-cancel" for m in messages)
    assert secret not in "\n".join(m.model_dump_json() for m in messages)


def test_provider_check_message_contract_roundtrip_and_unknown_type() -> None:
    message = ProviderCheckMessage(
        id="chk-1", provider="deepseek", ok=False, message="HTTP 429"
    )
    parsed = parse_worker_message(message.model_dump_json())
    assert isinstance(parsed, ProviderCheckMessage)
    assert parsed.ok is False
    with pytest.raises(ValidationError):
        ProviderCheckMessage(id="chk-1", provider="deepseek", ok=True, message="  ")


def test_application_env_keys_are_provider_specific() -> None:
    assert triz_dss_env_keys() == {
        LLMProvider.opencode_go: "OPENCODE_GO_API_KEY",
        LLMProvider.deepseek: "DEEPSEEK_API_KEY",
    }


def triz_dss_env_keys() -> dict[LLMProvider, str]:
    from triz_dss.application.local_ai import PROVIDER_ENV_KEYS

    return dict(PROVIDER_ENV_KEYS)


def test_runner_lists_only_chat_models_from_own_provider_endpoint() -> None:
    go_payload = {
        "object": "list",
        "data": [
            {"id": "deepseek-v4.1-flash", "type": "chat", "name": "DeepSeek V4.1 Flash 1214"},
            {"id": "glm-5.3", "type": "chat", "name": "GLM-5.3"},
            {"id": "jev-1.14", "type": "decision", "name": "Decision"},
            {"id": "bad id", "type": "chat", "name": "Bad"},
        ],
    }
    opener = FakeOpener(go_payload)
    runner = triz_api_runner.ApiChatRunner(
        "opencode_go", "go-list-key", timeout=5, opener=opener, session_id="models-1"
    )
    listed = runner.list_models()
    assert [item["id"] for item in listed] == ["deepseek-v4.1-flash", "glm-5.3"]
    assert listed[0]["name"] == "DeepSeek V4.1 Flash 1214"
    call = opener.calls[0]
    assert call["request"].full_url == "https://opencode.ai/inference/go/v1/models"
    assert call["request"].get_method() == "GET"
    assert call["body"] is None
    assert _header(call["headers"], "Authorization") == "Bearer go-list-key"
    assert _header(call["headers"], "x-opencode-session") == runner.session_id
    assert runner.calls == []

    ds_payload = {
        "object": "list",
        "data": [
            {"id": "deepseek-flash", "object": "model", "name": "DeepSeek Flash"},
            {"id": "deepseek-v4-pro", "object": "model"},
        ],
    }
    ds_opener = FakeOpener(ds_payload)
    ds_runner = triz_api_runner.ApiChatRunner(
        "deepseek", "ds-list-key", opener=ds_opener, session_id="models-2"
    )
    ds_listed = ds_runner.list_models()
    assert [item["id"] for item in ds_listed] == ["deepseek-flash", "deepseek-v4-pro"]
    ds_call = ds_opener.calls[0]
    assert ds_call["request"].full_url == "https://api.deepseek.com/models"
    assert ds_call["request"].get_method() == "GET"
    assert _header(ds_call["headers"], "Authorization") == "Bearer ds-list-key"
    assert _header(ds_call["headers"], "x-opencode-session") is None


def test_runner_selected_model_is_validated_and_sent() -> None:
    opener = FakeOpener(_ok_payload())
    runner = triz_api_runner.ApiChatRunner(
        "opencode_go", "go-model-key", model="glm-5.3", opener=opener
    )
    assert runner.model == "glm-5.3"
    runner(prompt="Верни JSON /no_think", stage="analysis", attempt=1)
    assert opener.calls[0]["body"]["model"] == "glm-5.3"
    assert opener.calls[0]["body"]["thinking"] == {"type": "disabled"}
    with pytest.raises(ValueError, match="модел"):
        triz_api_runner.ApiChatRunner("deepseek", "key", model="bad model\n")
    with pytest.raises(ValueError, match="модел"):
        triz_api_runner.ApiChatRunner("deepseek", "key", model="-bad")

    opener_bad = FakeOpener({"object": "list", "data": []})
    empty_runner = triz_api_runner.ApiChatRunner("deepseek", "key", opener=opener_bad)
    with pytest.raises(triz_pipeline.LLMError, match="моделей"):
        empty_runner.list_models()


def test_models_request_and_message_contract() -> None:
    secret = "SECRET_MODELS_KEY"
    request = ModelsRequest(
        id="models-1", provider=LLMProvider.opencode_go, api_key=secret
    )
    assert secret not in request.model_dump_json()
    assert secret not in repr(request)
    assert "api_key" not in request.model_dump()
    with pytest.raises(ValidationError):
        ModelsRequest(id="models-1", provider="local", api_key="x")
    with pytest.raises(ValidationError):
        ModelsRequest(id="models-1", provider="deepseek")

    message = ModelsMessage(
        id="models-1",
        provider=LLMProvider.opencode_go,
        ok=True,
        message="Доступно моделей: 1.",
        models=[ModelInfo(id="glm-5.3", name="GLM 5.3")],
    )
    parsed = parse_worker_message(message.model_dump_json())
    assert isinstance(parsed, ModelsMessage)
    assert parsed.models[0].id == "glm-5.3"
    with pytest.raises(ValidationError):
        ModelInfo(id="bad model id", name="x")


def test_model_list_session_success_error_and_cancel(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    secret = "SECRET_MODEL_SESSION_KEY"
    messages: list[Any] = []
    monkeypatch.setattr(triz_gui_worker, "emit_model", messages.append)

    class GoodRunner:
        def cancel(self) -> None:
            pass

        def list_models(self) -> list[dict[str, str]]:
            return [
                {"id": "deepseek-v4.1-flash", "name": "DeepSeek V4.1 Flash 1214"},
                {"id": "glm-5.3", "name": "GLM-5.3"},
            ]

    seen: list[tuple[str, str, threading.Event]] = []

    def factory(provider: str, key: str, event: threading.Event) -> GoodRunner:
        seen.append((provider, key, event))
        return GoodRunner()

    request = ModelsRequest(
        id="models-ok",
        provider=LLMProvider.opencode_go,
        api_key=secret,
    )
    session = triz_gui_worker.ModelListSession(request, runner_factory=factory)
    session.run()
    assert session.finished.is_set()
    assert seen == [("opencode_go", secret, session.cancel_event)]
    message = messages[0]
    assert isinstance(message, ModelsMessage)
    assert message.ok is True
    assert [item.id for item in message.models] == ["deepseek-v4.1-flash", "glm-5.3"]
    assert secret not in message.model_dump_json()

    messages.clear()

    class ErrorRunner:
        def cancel(self) -> None:
            pass

        def list_models(self) -> list[dict[str, str]]:
            raise triz_pipeline.LLMError("DeepSeek API: ошибка авторизации (HTTP 401).")

    error_request = ModelsRequest(
        id="models-err", provider=LLMProvider.deepseek, api_key=secret
    )
    error_session = triz_gui_worker.ModelListSession(
        error_request, runner_factory=lambda _p, _k, _e: ErrorRunner()
    )
    error_session.run()
    error_message = messages[0]
    assert isinstance(error_message, ModelsMessage)
    assert error_message.ok is False and error_message.models == []
    assert "HTTP 401" in error_message.message
    assert secret not in error_message.model_dump_json()

    messages.clear()
    cancel_event_holder: dict[str, threading.Event] = {}

    class BlockingRunner:
        def __init__(self, event: threading.Event) -> None:
            self.event = event

        def cancel(self) -> None:
            self.event.set()

        def list_models(self) -> list[dict[str, str]]:
            while not self.event.wait(0.05):
                pass
            raise triz_pipeline.PipelineCancelled("Загрузка моделей отменена пользователем")

    def blocking_factory(_p: str, _k: str, event: threading.Event) -> BlockingRunner:
        cancel_event_holder["event"] = event
        return BlockingRunner(event)

    cancel_request = ModelsRequest(
        id="models-cancel", provider=LLMProvider.opencode_go, api_key=secret
    )
    cancel_session = triz_gui_worker.ModelListSession(
        cancel_request, runner_factory=blocking_factory
    )
    thread = threading.Thread(target=cancel_session.run, daemon=True)
    thread.start()
    deadline = time.monotonic() + 5
    while "event" not in cancel_event_holder and time.monotonic() < deadline:
        time.sleep(0.01)
    cancel_session.cancel()
    thread.join(timeout=5)
    assert not thread.is_alive()
    assert any(isinstance(m, CancelledMessage) and m.id == "models-cancel" for m in messages)


def test_worker_default_runner_uses_selected_model(tmp_path: Path) -> None:
    request = AnalyzeRequest(
        id="req-model",
        task=TASK,
        tmp_dir=str(tmp_path / "job"),
        provider=LLMProvider.opencode_go,
        api_key="secret-model-key",
        model="glm-5.3",
    )
    session = triz_gui_worker.WorkerSession(request)
    runner = session._default_runner(tmp_path / "job")
    assert isinstance(runner, triz_api_runner.ApiChatRunner)
    assert runner.model == "glm-5.3"


def test_runner_requests_json_mode_and_falls_back_if_unsupported() -> None:
    # Если шлюз не принимает response_format (HTTP 400), делается одна попытка без него.
    calls: list[dict[str, Any]] = []

    def outcome(request: urllib.request.Request, _timeout: float | None) -> FakeResponse:
        body = json.loads(request.data.decode("utf-8"))
        calls.append(body)
        if "response_format" in body:
            raise _http_error(request.full_url, 400, b"unsupported response_format")
        return FakeResponse(_ok_payload('{"ok": true}'))

    opener = FakeOpener(outcome)
    runner = triz_api_runner.ApiChatRunner("opencode_go", "go-key", opener=opener)
    assert runner(prompt="Верни JSON /no_think", stage="analysis", attempt=1) == '{"ok": true}'
    assert len(calls) == 2
    assert calls[0]["response_format"] == {"type": "json_object"}
    assert "response_format" not in calls[1]
    assert calls[1]["thinking"] == {"type": "disabled"}

    # Обрезанный даже непустой ответ — явная ошибка лимита, а не «нет JSON».
    partial = FakeOpener(
        {
            "choices": [
                {
                    "message": {"role": "assistant", "content": '{"facts": ["вода"'},
                    "finish_reason": "length",
                }
            ]
        }
    )
    partial_runner = triz_api_runner.ApiChatRunner("deepseek", "key", opener=partial)
    with pytest.raises(triz_pipeline.LLMError, match="обрезан"):
        partial_runner(prompt="x", stage="analysis", attempt=1)
    assert len(partial.calls) == 2

    # Если и повтор без response_format вернул 400, ошибка безопасна и без третьей попытки.
    bad = FakeOpener(_http_error(triz_api_runner.PROVIDER_ENDPOINTS["deepseek"], 400))
    bad_runner = triz_api_runner.ApiChatRunner("deepseek", "key", opener=bad)
    with pytest.raises(triz_pipeline.LLMError, match="HTTP 400"):
        bad_runner(prompt="x", stage="analysis", attempt=1)
    assert len(bad.calls) == 2
    assert "response_format" not in bad.calls[1]["body"]


def test_runner_accepts_complete_json_marked_length_but_not_partial() -> None:
    complete = FakeOpener(
        {
            "choices": [
                {
                    "message": {"role": "assistant", "content": '{"ok": true}'},
                    "finish_reason": "length",
                }
            ]
        }
    )
    runner = triz_api_runner.ApiChatRunner("opencode_go", "key", opener=complete)
    assert runner(prompt="x", stage="critique", attempt=1) == '{"ok": true}'

    partial = FakeOpener(
        {
            "choices": [
                {
                    "message": {"role": "assistant", "content": '{"ok": true'},
                    "finish_reason": "length",
                }
            ]
        }
    )
    partial_runner = triz_api_runner.ApiChatRunner("opencode_go", "key", opener=partial)
    with pytest.raises(triz_pipeline.LLMError, match="обрезан"):
        partial_runner(prompt="x", stage="critique", attempt=1)

    empty = FakeOpener(
        {
            "choices": [
                {
                    "message": {"role": "assistant", "content": ""},
                    "finish_reason": "length",
                }
            ]
        }
    )
    empty_runner = triz_api_runner.ApiChatRunner("opencode_go", "key", opener=empty)
    with pytest.raises(triz_pipeline.LLMError, match="обрезан"):
        empty_runner(prompt="x", stage="critique", attempt=1)


@pytest.mark.parametrize("content", ["", '{"facts": ['])
@pytest.mark.parametrize(
    ("stage", "initial", "retry"),
    [
        ("analysis", 1500, 5000),
        ("selection", 2500, 5000),
        ("application", 3500, 7000),
        ("critique", 5000, 10000),
    ],
)
def test_cloud_retries_truncated_json_once(
    content: str, stage: str, initial: int, retry: int
) -> None:
    truncated = _ok_payload(content)
    truncated["choices"][0]["finish_reason"] = "length"
    responses = iter([truncated, _ok_payload()])
    opener = FakeOpener(lambda request, timeout: FakeResponse(next(responses)))
    runner = triz_api_runner.ApiChatRunner("opencode_go", "key", opener=opener)
    assert runner("Верни JSON", stage, 1) == '{"ok": true}'
    assert [call["body"]["max_tokens"] for call in opener.calls] == [initial, retry]
    assert runner.calls[0]["max_tokens"] == retry

    fixed = FakeOpener(truncated)
    runner = triz_api_runner.ApiChatRunner("opencode_go", "key", opener=fixed, max_tokens=900)
    with pytest.raises(triz_pipeline.LLMError, match="обрезан"):
        runner("Верни JSON", stage, 1)
    assert len(fixed.calls) == 1


def test_opencode_allows_more_time_for_solutions_only() -> None:
    opener = FakeOpener(_ok_payload())
    runner = triz_api_runner.ApiChatRunner("opencode_go", "test-token", opener=opener)
    for stage in ("analysis", "application", "critique"):
        runner(prompt="JSON", stage=stage, attempt=1)
    assert [call["timeout"] for call in opener.calls] == [90, 180, 180]

    slow = FakeOpener(TimeoutError())
    runner = triz_api_runner.ApiChatRunner("opencode_go", "test-token", opener=slow)
    with pytest.raises(triz_pipeline.LLMTimeout, match="180 с"):
        runner(prompt="JSON", stage="application", attempt=1)
    assert len(slow.calls) == 1

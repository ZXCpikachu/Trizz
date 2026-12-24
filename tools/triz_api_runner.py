#!/usr/bin/env python3
"""Облачный runner стадий для TRIZ DSS: только stdlib HTTPS и фиксированные API.

Поддерживаются два явно выбираемых провайдера:
- ``opencode_go`` — OpenCode Go, ``deepseek-v4.1-flash``, ключ Go;
- ``deepseek`` — прямой DeepSeek API, ``deepseek-flash``, ключ DeepSeek.

Адреса и модели зафиксированы по официальной документации (сверено 22.12.2026):
https://opencode.ai/docs/go/ , https://opencode.ai/docs/console/api/inference ,
https://opencode.ai/docs/console/harnesses/ ,
https://api-docs.deepseek.com/api/create-chat-completion .
Перенаправления запрещены, автоматической смены провайдера и ключа нет.
Ключ передаётся только в заголовке Authorization, не пишется в файлы, логи,
метрики, сообщения об ошибках и не попадает в ``calls``. Промпты очищаются от
локальной директивы ``/no_think``; модель просят вернуть JSON текстом промпта.
"""

from __future__ import annotations

import hashlib
import json
import queue
import re
import socket
import ssl
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid
from pathlib import Path
from typing import Any

import triz_pipeline

PROVIDER_LABELS: dict[str, str] = {
    "opencode_go": "OpenCode Go",
    "deepseek": "DeepSeek API",
}
PROVIDER_ENDPOINTS: dict[str, str] = {
    "opencode_go": "https://opencode.ai/inference/go/openai/v1/chat/completions",
    "deepseek": "https://api.deepseek.com/chat/completions",
}
PROVIDER_MODELS: dict[str, str] = {
    "opencode_go": "deepseek-v4.1-flash",
    "deepseek": "deepseek-flash",
}
PROVIDER_MODELS_ENDPOINTS: dict[str, str] = {
    "opencode_go": "https://opencode.ai/inference/go/v1/models",
    "deepseek": "https://api.deepseek.com/models",
}
MODEL_ID_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:/@+-]{0,199}$")
PROVIDER_KEY_ENV: dict[str, str] = {
    "opencode_go": "OPENCODE_GO_API_KEY",
    "deepseek": "DEEPSEEK_API_KEY",
}
# Запас на JSON-ответ стадии для облака: локальный лимит рассчитан на Qwen,
# а DeepSeek без отключённого thinking может потратить весь лимит на рассуждение.
CLOUD_MIN_MAX_TOKENS: dict[str, int] = {
    "analysis": 1500,
    "selection": 2500,
    "application": 3500,
    "critique": 5000,
}
USER_AGENT = "TRIZ-DSS/0.1"
DEFAULT_TIMEOUT = 90.0
SOLUTION_TIMEOUT = 180.0
CHECK_TIMEOUT = 20.0
MAX_TIMEOUT = 300.0
DEFAULT_NETWORK_RETRIES = 2
DEFAULT_RETRY_DELAY = 0.5
MAX_RETRY_DELAY = 10.0
MAX_RESPONSE_BYTES = 2_000_000
_SESSION_CLEAN_RE = re.compile(r"[^A-Za-z0-9_-]+")
_KEY_FORMAT_RE = re.compile(r"^[A-Za-z0-9._\-]{1,512}$")
_TRAILING_SPACE_RE = re.compile(r"[ \t]+\n")


class _NoRedirectHandler(urllib.request.HTTPRedirectHandler):
    """Запретить автоматическое следование HTTP-перенаправлениям."""

    def redirect_request(
        self,
        req: urllib.request.Request,
        fp: Any,
        code: int,
        msg: str,
        headers: Any,
        newurl: str,
    ) -> urllib.request.Request | None:
        return None


def _build_opener() -> urllib.request.OpenerDirector:
    return urllib.request.build_opener(
        urllib.request.HTTPSHandler(context=ssl.create_default_context()),
        _NoRedirectHandler(),
    )


def clean_prompt(prompt: str) -> str:
    """Убрать локальную директиву Qwen ``/no_think`` без изменения смысла промпта."""
    cleaned = prompt.replace("/no_think", "")
    cleaned = _TRAILING_SPACE_RE.sub("\n", cleaned)
    return cleaned.strip()


def _clean_session_id(value: str | None) -> str:
    cleaned = _SESSION_CLEAN_RE.sub("", value or "")
    if not cleaned:
        cleaned = uuid.uuid4().hex
    return f"ses_triz_{cleaned[:64]}"


def _validate_endpoint(url: str) -> None:
    parsed = urllib.parse.urlsplit(url)
    if parsed.scheme != "https" or not parsed.hostname:
        raise ValueError("облачный endpoint должен использовать HTTPS")


def _http_error_message(label: str, status: int) -> str:
    if status == 401:
        return f"{label}: ошибка авторизации (HTTP 401). Проверьте ключ API."
    if status == 402:
        return f"{label}: недостаточно средств (HTTP 402)."
    if status == 403:
        return (
            f"{label}: доступ запрещён (HTTP 403). "
            "Проверьте ключ, подписку/тариф и доступ к модели."
        )
    if status == 429:
        return f"{label}: превышен лимит запросов (HTTP 429). Повторите позже."
    if status in (408, 504):
        return f"{label}: превышен тайм-аут сервиса (HTTP {status})."
    if 300 <= status < 400:
        return f"{label}: перенаправление запрещено (HTTP {status})."
    return f"{label}: ошибка сервиса (HTTP {status})."


def _is_transient_network_error(exc: BaseException) -> bool:
    """Можно ли безопасно повторить запрос при сетевом сбое (без тайм-аута/HTTP)."""
    reason: BaseException = exc
    if isinstance(exc, urllib.error.URLError):
        if not isinstance(exc.reason, BaseException):
            return False
        reason = exc.reason
    if isinstance(reason, (TimeoutError, socket.timeout)):
        return False
    if isinstance(reason, ssl.SSLCertVerificationError):
        return False
    return isinstance(
        reason,
        (ssl.SSLError, ConnectionError, socket.gaierror, OSError),
    )


def _network_error_message(label: str, timeout: float, exc: BaseException) -> str:
    reason: BaseException = exc
    if isinstance(exc, urllib.error.URLError) and isinstance(
        exc.reason, BaseException
    ):
        reason = exc.reason
    if isinstance(reason, (TimeoutError, socket.timeout)):
        return f"{label}: превышен тайм-аут запроса ({timeout:g} с)."
    if isinstance(reason, ssl.SSLCertVerificationError):
        return (
            f"{label}: ошибка проверки TLS-сертификата сервиса. "
            "Проверьте системное время и доверенные сертификаты."
        )
    if isinstance(reason, ssl.SSLError):
        return f"{label}: ошибка TLS при подключении к сервису."
    if isinstance(reason, socket.gaierror):
        return (
            f"{label}: не удалось подключиться к сервису (сеть или TLS): "
            "не удалось разрешить имя (DNS). Проверьте интернет, VPN/прокси и DNS."
        )
    if isinstance(reason, (ConnectionResetError, ConnectionAbortedError, BrokenPipeError)):
        return (
            f"{label}: не удалось подключиться к сервису (сеть или TLS): "
            "соединение прервано. Проверьте интернет, VPN/прокси и повторите анализ."
        )
    if isinstance(reason, ConnectionRefusedError):
        return (
            f"{label}: не удалось подключиться к сервису (сеть или TLS): "
            "соединение отклонено. Проверьте интернет, VPN/прокси и файрвол."
        )
    if isinstance(exc, (ssl.SSLError, OSError)):
        return (
            f"{label}: не удалось подключиться к сервису (сеть или TLS). "
            "Проверьте интернет, VPN/прокси и системное время."
        )
    return f"{label}: сетевая ошибка при запросе."


class _TruncatedResponse(triz_pipeline.LLMError):
    """Провайдер исчерпал лимит до завершения JSON."""


class ApiChatRunner:
    """Runner стадий через HTTPS API выбранного провайдера (без смены провайдера)."""

    def __init__(
        self,
        provider: str,
        api_key: str,
        *,
        model: str | None = None,
        timeout: float | None = None,
        max_tokens: int | None = None,
        temperature: float = 0.2,
        work_root: Path | None = None,
        cancel_event: threading.Event | None = None,
        session_id: str | None = None,
        opener: Any | None = None,
        network_retries: int = DEFAULT_NETWORK_RETRIES,
        retry_delay: float = DEFAULT_RETRY_DELAY,
    ) -> None:
        if provider not in PROVIDER_ENDPOINTS:
            raise ValueError(f"неизвестный облачный провайдер: {provider!r}")
        key = (api_key or "").strip()
        if not key:
            raise ValueError("не задан ключ API")
        if not _KEY_FORMAT_RE.fullmatch(key):
            raise ValueError("некорректный формат ключа API")
        self.solution_timeout = SOLUTION_TIMEOUT if timeout is None else float(timeout)
        if timeout is None:
            timeout = DEFAULT_TIMEOUT
        if not 0 < float(timeout) <= MAX_TIMEOUT:
            raise ValueError(f"тайм-аут должен быть в пределах (0, {MAX_TIMEOUT:g}] с")
        if (
            isinstance(network_retries, bool)
            or not isinstance(network_retries, int)
            or not 0 <= network_retries <= 5
        ):
            raise ValueError("число сетевых повторов должно быть от 0 до 5")
        if not 0 <= float(retry_delay) <= MAX_RETRY_DELAY:
            raise ValueError(
                f"задержка повтора должна быть в пределах [0, {MAX_RETRY_DELAY:g}] с"
            )
        endpoint = PROVIDER_ENDPOINTS[provider]
        _validate_endpoint(endpoint)
        self.provider = provider
        self.label = PROVIDER_LABELS[provider]
        self.endpoint = endpoint
        model_value = (model or PROVIDER_MODELS[provider]).strip()
        if not MODEL_ID_RE.fullmatch(model_value):
            raise ValueError("некорректный идентификатор модели API")
        self.model = model_value
        self.models_endpoint = PROVIDER_MODELS_ENDPOINTS[provider]
        self._api_key = key
        self.timeout = float(timeout)
        self.max_tokens = max_tokens
        self.temperature = float(temperature)
        self.network_retries = network_retries
        self.retry_delay = float(retry_delay)
        self.last_network_retries = 0
        self.work_root = (
            Path(work_root)
            if work_root is not None
            else triz_pipeline.PROJECT_ROOT / ".local-ai" / "rag"
        )
        self.cancel_event = cancel_event if cancel_event is not None else threading.Event()
        self.session_id = _clean_session_id(session_id)
        self._opener = opener if opener is not None else _build_opener()
        self.calls: list[dict[str, Any]] = []

    def __repr__(self) -> str:
        return f"ApiChatRunner(provider={self.provider!r}, model={self.model!r})"

    def cancel(self) -> None:
        self.cancel_event.set()

    def _max_tokens_for(self, stage: str) -> int:
        if self.max_tokens is not None and self.max_tokens > 0:
            return int(self.max_tokens)
        base = int(triz_pipeline.STAGE_MAX_TOKENS.get(stage, 1000))
        return max(base, CLOUD_MIN_MAX_TOKENS.get(stage, base))

    def _headers(self) -> dict[str, str]:
        headers = {
            "Authorization": f"Bearer {self._api_key}",
            "Content-Type": "application/json",
            "Accept": "application/json",
            "User-Agent": USER_AGENT,
        }
        if self.provider == "opencode_go":
            headers["x-opencode-session"] = self.session_id
        return headers

    def _body(self, prompt: str, max_tokens: int) -> dict[str, Any]:
        return {
            "model": self.model,
            "messages": [{"role": "user", "content": clean_prompt(prompt)}],
            "max_tokens": max_tokens,
            "temperature": self.temperature,
            "stream": False,
            # JSON-режим OpenAI-совместимого API: сервис обязан вернуть
            # валидный JSON-объект, а не поясняющий текст вокруг него.
            "response_format": {"type": "json_object"},
            # DeepSeek V4.1 Flash по умолчанию может тратить весь max_tokens на
            # reasoning_content и возвращать пустой content с finish_reason=length.
            # Для структурированного JSON-ответа рассуждение отключается.
            "thinking": {"type": "disabled"},
        }

    def _send(
        self, request: urllib.request.Request, timeout: float
    ) -> tuple[Any, ...]:
        """Выполнить запрос с общим дедлайном и опросом отмены (в фоновом потоке)."""
        if self.cancel_event.is_set():
            raise triz_pipeline.PipelineCancelled("Запрос к API остановлен пользователем")
        results: queue.Queue[tuple[Any, ...]] = queue.Queue(maxsize=1)

        def worker() -> None:
            try:
                with self._opener.open(request, timeout=timeout) as response:
                    status_value = getattr(response, "status", None)
                    if status_value is None:
                        status_value = response.getcode()
                    status = int(status_value)
                    raw = response.read(MAX_RESPONSE_BYTES + 1)
                    results.put(("ok", status, bytes(raw)))
            except urllib.error.HTTPError as exc:
                status = int(exc.code) if exc.code is not None else 0
                try:
                    exc.close()
                except Exception:  # noqa: BLE001, S110 — закрытие не должно падать
                    pass
                results.put(("http_error", status))
            except Exception as exc:  # noqa: BLE001 — ошибка передаётся в вызывающий поток
                results.put(("error", exc))

        threading.Thread(target=worker, name="triz-api-request", daemon=True).start()
        deadline = time.monotonic() + timeout
        while True:
            try:
                return results.get(timeout=0.05)
            except queue.Empty:
                if self.cancel_event.is_set():
                    raise triz_pipeline.PipelineCancelled(
                        "Запрос к API остановлен пользователем"
                    )
                if time.monotonic() >= deadline:
                    raise triz_pipeline.LLMTimeout(
                        f"{self.label}: превышен тайм-аут запроса ({timeout:g} с)."
                    )

    def _wait_before_retry(self, retry_index: int) -> None:
        delay = self.retry_delay * (2 ** retry_index)
        deadline = time.monotonic() + delay
        while True:
            if self.cancel_event.is_set():
                raise triz_pipeline.PipelineCancelled(
                    "Запрос к API остановлен пользователем"
                )
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                return
            time.sleep(min(0.05, remaining))

    def _request_json(
        self,
        body: dict[str, Any] | None,
        *,
        timeout: float | None = None,
        method: str = "POST",
        url: str | None = None,
        network_retries: int | None = None,
    ) -> dict[str, Any]:
        timeout_value = self.timeout if timeout is None else float(timeout)
        target = url or self.endpoint
        _validate_endpoint(target)
        data = (
            json.dumps(body, ensure_ascii=False).encode("utf-8")
            if body is not None
            else None
        )
        request = urllib.request.Request(
            target,
            data=data,
            headers=self._headers(),
            method=method,
        )
        retries = (
            self.network_retries
            if network_retries is None
            else max(0, min(5, int(network_retries)))
        )
        self.last_network_retries = 0
        outcome: tuple[Any, ...]
        for retry_index in range(retries + 1):
            outcome = self._send(request, timeout_value)
            if outcome[0] != "error":
                break
            error = outcome[1]
            reason = error.reason if isinstance(error, urllib.error.URLError) else error
            if isinstance(reason, TimeoutError):
                raise triz_pipeline.LLMTimeout(
                    _network_error_message(self.label, timeout_value, reason)
                )
            if (
                retry_index >= retries
                or not isinstance(error, BaseException)
                or not _is_transient_network_error(error)
            ):
                raise triz_pipeline.LLMError(
                    _network_error_message(self.label, timeout_value, error)
                    if isinstance(error, BaseException)
                    else f"{self.label}: сетевая ошибка при запросе."
                )
            self.last_network_retries = retry_index + 1
            self._wait_before_retry(retry_index)
        kind = outcome[0]
        if kind == "http_error":
            raise triz_pipeline.LLMError(_http_error_message(self.label, int(outcome[1])))
        if kind == "error":
            error = outcome[1]
            raise triz_pipeline.LLMError(
                _network_error_message(self.label, timeout_value, error)
                if isinstance(error, BaseException)
                else f"{self.label}: сетевая ошибка при запросе."
            )
        status = int(outcome[1])
        if status >= 400:
            raise triz_pipeline.LLMError(_http_error_message(self.label, status))
        raw = outcome[2]
        if len(raw) > MAX_RESPONSE_BYTES:
            raise triz_pipeline.LLMError(f"{self.label}: ответ превышает допустимый размер.")
        try:
            payload = json.loads(raw.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise triz_pipeline.LLMError(
                f"{self.label}: некорректный JSON в ответе сервиса."
            ) from exc
        if not isinstance(payload, dict):
            raise triz_pipeline.LLMError(f"{self.label}: некорректный формат ответа сервиса.")
        return payload

    @staticmethod
    def _extract_content(payload: dict[str, Any], label: str) -> str:
        choices = payload.get("choices")
        if not isinstance(choices, list) or not choices:
            raise triz_pipeline.LLMError(f"{label}: сервис не вернул вариантов ответа.")
        first = choices[0]
        if not isinstance(first, dict):
            raise triz_pipeline.LLMError(f"{label}: некорректный формат ответа сервиса.")
        message = first.get("message")
        if not isinstance(message, dict):
            raise triz_pipeline.LLMError(f"{label}: некорректный формат ответа сервиса.")
        content = message.get("content")
        if isinstance(content, list):
            parts = [
                part["text"]
                for part in content
                if isinstance(part, dict) and isinstance(part.get("text"), str)
            ]
            content = "\n".join(parts)
        if first.get("finish_reason") == "length":
            # Некоторые шлюзы выставляют length, даже когда финальный JSON уже
            # полностью сформирован; такой ответ принимаем, частичный — нет.
            try:
                parsed = json.loads(content) if isinstance(content, str) else None
            except (json.JSONDecodeError, TypeError):
                parsed = None
            if not (isinstance(parsed, dict) and parsed):
                raise _TruncatedResponse(f"{label}: ответ обрезан по лимиту токенов.")
        if not isinstance(content, str) or not content.strip():
            raise triz_pipeline.LLMError(f"{label}: сервис вернул пустой ответ.")
        return content.strip()

    def _request_chat(self, body: dict[str, Any], timeout: float) -> dict[str, Any]:
        """Отправить chat-запрос; при отказе сервиса от response_format повторить без него."""
        try:
            return self._request_json(body, timeout=timeout)
        except triz_pipeline.LLMError as exc:
            text = str(exc)
            if "response_format" in body and (
                "HTTP 400" in text or "HTTP 422" in text
            ):
                fallback = {
                    key: value for key, value in body.items() if key != "response_format"
                }
                return self._request_json(fallback, timeout=timeout)
            raise

    def __call__(self, prompt: str, stage: str, attempt: int) -> str:
        if self.cancel_event.is_set():
            raise triz_pipeline.PipelineCancelled("Запуск остановлен пользователем")
        max_tokens = self._max_tokens_for(stage)
        body = self._body(prompt, max_tokens)
        started = time.monotonic()
        timeout = self.solution_timeout if stage in {"application", "critique"} else self.timeout
        payload = self._request_chat(body, timeout)
        try:
            answer = self._extract_content(payload, self.label)
        except _TruncatedResponse:
            if (self.max_tokens or 0) > 0:
                raise
            max_tokens = max(5000, 2 * max_tokens)
            body["max_tokens"] = max_tokens
            answer = self._extract_content(self._request_chat(body, timeout), self.label)
        elapsed = round(time.monotonic() - started, 3)
        self.calls.append(
            {
                "provider": self.provider,
                "model": self.model,
                "stage": stage,
                "attempt": attempt,
                "elapsed_seconds": elapsed,
                "max_tokens": max_tokens,
                "answer_chars": len(answer),
                "answer_sha256": hashlib.sha256(answer.encode("utf-8")).hexdigest(),
                "network_retries": self.last_network_retries,
            }
        )
        return answer

    def list_models(self) -> list[dict[str, str]]:
        """Получить доступные текстовые/чат-модели выбранного провайдера по ключу."""
        if self.cancel_event.is_set():
            raise triz_pipeline.PipelineCancelled("Загрузка моделей остановлена пользователем")
        payload = self._request_json(
            None,
            timeout=min(self.timeout, CHECK_TIMEOUT),
            method="GET",
            url=self.models_endpoint,
            network_retries=0,
        )
        entries = payload.get("data")
        if not isinstance(entries, list):
            raise triz_pipeline.LLMError(f"{self.label}: сервис не вернул список моделей.")
        models: list[dict[str, str]] = []
        seen: set[str] = set()
        for entry in entries:
            if not isinstance(entry, dict):
                continue
            model_type = entry.get("type")
            if isinstance(model_type, str) and model_type not in {"chat", "model"}:
                continue
            raw_id = entry.get("id")
            if not isinstance(raw_id, str):
                continue
            model_id = raw_id.strip()
            if not MODEL_ID_RE.fullmatch(model_id) or model_id in seen:
                continue
            raw_name = entry.get("name")
            name = (
                " ".join(raw_name.split())[:300]
                if isinstance(raw_name, str) and raw_name.strip()
                else model_id
            )
            seen.add(model_id)
            models.append({"id": model_id, "name": name})
            if len(models) >= 200:
                break
        if not models:
            raise triz_pipeline.LLMError(
                f"{self.label}: сервис не вернул доступных моделей."
            )
        return models

    def check_connection(self) -> str:
        """Минимальный запрос без данных пользователя для проверки ключа и сети."""
        if self.cancel_event.is_set():
            raise triz_pipeline.PipelineCancelled("Проверка подключения отменена пользователем")
        body = {
            "model": self.model,
            "messages": [{"role": "user", "content": "ping"}],
            "max_tokens": 8,
            "temperature": 0.0,
            "stream": False,
            "thinking": {"type": "disabled"},
        }
        payload = self._request_json(
            body, timeout=min(self.timeout, CHECK_TIMEOUT), network_retries=0
        )
        choices = payload.get("choices")
        if not isinstance(choices, list) or not choices:
            raise triz_pipeline.LLMError(f"{self.label}: сервис не вернул вариантов ответа.")
        return f"Подключение к {self.label} подтверждено (модель {self.model})."

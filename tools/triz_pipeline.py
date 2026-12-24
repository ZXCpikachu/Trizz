#!/usr/bin/env python3
"""Многоэтапный локальный RAG-пилот на исходной Qwen3-8B (без LoRA).

Этапы: разбор задачи -> поиск по карточкам -> выбор ID с обоснованием и
вопросами -> применение по шагам и гипотезы -> критика и проверка условий.
LLM вызывается только как локальный subprocess llama-cli (без shell, серверов
и адаптера). Ответы модели проходят JSON-валидацию; ID допустимы только из
выданных карточек, названия подставляет программа. На ошибку формата даётся
не более одной повторной попытки; ошибки процесса и тайм-ауты явные.

Все артефакты запуска (промпты, ответы, отчёт, метрики) сохраняются только в
каталоге запуска внутри .local-ai/rag/runs.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
import threading
import time
import uuid
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from datetime import datetime
from difflib import SequenceMatcher
from functools import partial
from pathlib import Path
from typing import Any, Protocol

TOOLS_DIR = Path(__file__).resolve().parent
if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))
PROJECT_ROOT = TOOLS_DIR.parent
SRC_DIR = PROJECT_ROOT / "src"
if SRC_DIR.is_dir() and str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

import triz_catalog
import triz_context
import triz_search
from triz_context_budget import (
    CHAT_TEMPLATE_RESERVE_TOKENS,
    DEFAULT_CONTEXT_SIZE,
    TOKENIZER_TIMEOUT_SECONDS,
    BudgetDecision,
    TokenCount,
    build_budget_decision,
    detect_context_overflow_output,
    estimate_tokens_conservative,
    format_overflow_message,
    parse_token_count,
    tokenize_command,
    tokenizer_path_for,
)
from triz_context_budget import ContextOverflowError as _BudgetContextOverflowError

from triz_dss.application.clarification import is_design_detail, parameter_key
from triz_dss.application.context_manager import (
    ContextManager,
    ContextOperation,
    select_compact_cards,
)
from triz_dss.application.feasibility import (
    EvidenceSource,
    FeasibilityContext,
    build_feasibility_context,
    resolve_feasibility_audit,
)

from triz_dss.engine.task_model import extract_explicit_facts

DEFAULT_LLAMA_CLI = (
    PROJECT_ROOT / ".local-ai" / "llama.cpp" / "b13580-cuda-12.4" / "llama-cli.exe"
)
DEFAULT_MODEL_PATH = (
    PROJECT_ROOT / ".local-ai" / "models" / "Qwen3-8B-GGUF" / "Qwen3-8B-Q4_K_M.gguf"
)
DEFAULT_RUNS_DIR = PROJECT_ROOT / ".local-ai" / "rag" / "runs"
DEFAULT_CACHE_DIR = triz_search.DEFAULT_CACHE_DIR
DEFAULT_MODEL_DIR = triz_search.DEFAULT_MODEL_DIR

STAGE_MAX_TOKENS = {
    "analysis": 700,
    "initial_questions": 600,
    "selection": 800,
    "application": 1800,
    "critique": 2600,
}
TRIZ_PRINCIPLE_NAMES: tuple[str, ...] = triz_context.load_principles()
TRIZ_PRINCIPLES_PROMPT_LIST = "; ".join(
    f"{index}. {name}" for index, name in enumerate(TRIZ_PRINCIPLE_NAMES, start=1)
)
STAGE_RETRIEVAL_FILE = "stage-2-retrieval.json"
TARGET_ALTERNATIVE_PRINCIPLES = 3
ALTERNATIVES_PROMPT_MARKER = "Дополнительные независимые идеи"
EMPTY_SELECTION_ERROR = "selected: ожидался непустой список"
SELECTED_MISSING_ERROR = "selected: поле отсутствует (ожидался массив)"
NO_SOLUTIONS_MESSAGE = (
    "Не удалось получить решения: модель не выбрала подходящих карточек каталога "
    "и не предложила собственную идею. Уточните задачу или повторите запуск."
)
MAX_SELECTION_ATTEMPTS = 2
MAX_IDEA_RECOVERY_ATTEMPTS = 1
APPLICATION_BATCH_SIZE = 2
CRITIQUE_BATCH_SIZE = 2
MAX_ITEM_ATTEMPTS = 2
MAX_SELECTION_QUESTION_CHARS = 200
MAX_SELECTION_QUESTIONS = 5
MAX_MODEL_IDEAS = 6
MODEL_IDEA_SOURCE = "Идея модели"
MODEL_IDEA_KIND = "idea"
IDEA_RECOVERY_FIELDS = frozenset(
    {
        "name",
        "reason",
        "essence",
        "steps",
        "confirmed",
        "hypotheses",
        "data_gaps",
        "resources",
        "calculations",
        "pros",
        "cons",
        "risks",
        "limitations",
        "verification",
        "preliminary_estimates",
    }
)
IDEA_OPTIONAL_LIST_FIELDS = (
    "confirmed",
    "data_gaps",
    "resources",
    "calculations",
    "pros",
    "cons",
    "risks",
    "limitations",
)
IDEA_REQUIRED_LIST_FIELDS = ("steps", "hypotheses", "verification")
ESTIMATE_CRITERIA = (
    "goal",
    "constraints",
    "principle",
    "feasibility",
    "effectiveness",
    "resources",
    "complexity",
    "risks",
)
TASK_CARD_TEXT_FIELDS = (
    "domain",
    "object",
    "goal",
    "technical_contradiction",
    "physical_contradiction",
    "ideal_result",
)
TASK_CARD_LIST_FIELDS = ("conditions", "constraints", "resources", "unknowns")

_OPEN_QUESTION_RE = re.compile(
    r"(?<![А-Яа-яЁё])(?:"
    r"как|какой|какая|какое|какие|каким|какими|какого|какому|каком|какую|какою|каких|"
    r"каков|какова|каково|каковы|какову|каковым|"
    r"что|чем|чём|почему|зачем|где|куда|откуда|когда|сколько|кто|кого|кому|кем|"
    r"опишите|расскажите|перечислите|объясните|оцените|уточните|приведите|назовите|"
    r"сравните|обоснуйте"
    r")(?![А-Яа-яЁё])",
    re.IGNORECASE,
)
_ALTERNATIVE_RE = re.compile(
    r"(?<![А-Яа-яЁё])(?:или|либо)(?![А-Яа-яЁё])", re.IGNORECASE
)
_NEGATION_RE = re.compile(
    r"(?<![А-Яа-яЁё])(?:не|ни|нет|нельзя|без)(?![А-Яа-яЁё])", re.IGNORECASE
)
_CONJUNCTION_RE = re.compile(r"(?<![А-Яа-яЁё])и(?![А-Яа-яЁё])", re.IGNORECASE)

ANSWER_SEMANTICS_RULES = """Правила интерпретации уточнений пользователя (если они есть в задаче):
- «Да» — пользователь подтвердил условие (считай установленным фактом).
- «Нет» — пользователь опроверг условие (не выполнено; исключай или адаптируй несовместимые решения и шаги).
- пропуск или пустой ответ — неизвестно (не считай ни подтверждением, ни отрицанием).
- В обоснованиях, шагах и критике явно покажи, как ответы пользователя повлияли на выбор и оценку применимости.
- Расчёты — только по известным величинам с единицами измерения; не выдумывай числа, оценки, вероятности и баллы; итоговый рейтинг не выставляй — его считает только пользователь."""

SELECTION_QUESTION_RULES = """Требования к questions:
- короткие однозначные закрытые вопросы об одном условии с ответом «Да»/«Нет»;
- без отрицаний (не, ни, нет, нельзя, без), без альтернатив (или, либо), без открытых вопросов (как, какой, что, почему, где, когда, сколько, кто, опишите, перечислите);
- каждый вопрос заканчивается «?» и не повторяет уже заданный;
- спрашивай о неизвестных, которые блокируют соблюдение жёстких ограничений, запретов, доступа, свойств среды или разрешений; второстепенные — после них;
- не подменяй вопрос пустой заглушкой: сформулируй короткий закрытый вопрос об одном неясном условии."""
FORBIDDEN_KEYS = frozenset(
    {
        "score",
        "scores",
        "rating",
        "ratings",
        "probability",
        "probabilities",
        "confidence",
        "percent",
        "percentage",
        "оценка",
        "оценки",
        "балл",
        "баллы",
        "вероятность",
        "уверенность",
    }
)


class PipelineError(RuntimeError):
    """Базовая явная ошибка конвейера."""


class LLMError(PipelineError):
    """Ошибка запуска llama-cli, тайм-аут или пустой ответ."""

    def __init__(
        self,
        message: str,
        *,
        stdout: str = "",
        stderr: str = "",
        returncode: int | None = None,
    ) -> None:
        super().__init__(message)
        self.stdout = stdout
        self.stderr = stderr
        self.returncode = returncode


class LLMTimeout(LLMError):
    """Провайдер не ответил в отведённое время. Повтор может списать токены дважды."""


class ContextOverflowError(PipelineError, _BudgetContextOverflowError):
    """Переполнение контекста локальной модели с безопасной диагностикой."""

    def __init__(
        self,
        message: str,
        *,
        stage: str = "",
        prompt_tokens: int = 0,
        output_tokens: int = 0,
        template_reserve: int = 0,
        context_size: int = DEFAULT_CONTEXT_SIZE,
        tokenizer_used: bool = False,
        tokenizer_status: str = "",
    ) -> None:
        _BudgetContextOverflowError.__init__(
            self,
            message,
            stage=stage,
            prompt_tokens=prompt_tokens,
            output_tokens=output_tokens,
            template_reserve=template_reserve,
            context_size=context_size,
            tokenizer_used=tokenizer_used,
            tokenizer_status=tokenizer_status,
        )


class ValidationError(PipelineError):
    """Ответ модели не прошёл JSON-схему или проверку ID."""


class StageError(PipelineError):
    """Этап не завершён; содержит число попыток и ошибки валидации."""

    def __init__(
        self,
        stage: str,
        message: str,
        *,
        attempts: int,
        validation_errors: list[str] | None = None,
    ) -> None:
        super().__init__(f"Этап {stage}: {message}")
        self.stage = stage
        self.attempts = attempts
        self.validation_errors = validation_errors or []


def is_empty_selection_failure(exc: BaseException) -> bool:
    """Исчерпаны валидационные попытки повторного выбора только из-за пустого selected.

    Возвращает False для ошибок вызова LLM/сети/отмены, ошибок других стадий,
    невалидного JSON, неизвестных ID, лишних полей и любых иных ошибок
    валидации: подменять их предыдущим выбором нельзя.
    """
    if not isinstance(exc, StageError) or exc.stage != "selection":
        return False
    if exc.attempts < 1 or len(exc.validation_errors) != exc.attempts:
        return False
    if "ошибка вызова LLM" in str(exc):
        return False
    for entry in exc.validation_errors:
        detail = entry
        prefix, separator, remainder = entry.partition(": ")
        if separator and prefix.startswith("попытка "):
            detail = remainder
        if detail.strip() != EMPTY_SELECTION_ERROR:
            return False
    return True


class PipelineCancelled(PipelineError):
    """Запуск остановлен пользователем."""


def _write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def _write_json(path: Path, data: Any) -> None:
    _write_text(path, json.dumps(data, ensure_ascii=False, indent=2) + "\n")


def _sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def isolated_env(work_root: Path) -> dict[str, str]:
    """Переменные окружения только для дочернего процесса (кэши внутри .local-ai)."""
    work_root = Path(work_root)
    tmp_dir = work_root / "tmp"
    home_dir = work_root / "home"
    cache_dir = work_root / "cache"
    cuda_dir = cache_dir / "cuda"
    for directory in (
        tmp_dir,
        home_dir,
        cache_dir,
        cuda_dir,
        cache_dir / "xdg",
        cache_dir / "huggingface" / "hub",
        cache_dir / "llama",
        cache_dir / "pip",
        cache_dir / "torch",
    ):
        directory.mkdir(parents=True, exist_ok=True)
    env = dict(os.environ)
    env.update(
        {
            "TEMP": str(tmp_dir),
            "TMP": str(tmp_dir),
            "TMPDIR": str(tmp_dir),
            "HOME": str(home_dir),
            "CURL_HOME": str(home_dir),
            "XDG_CACHE_HOME": str(cache_dir / "xdg"),
            "XDG_CONFIG_HOME": str(work_root / "config"),
            "XDG_DATA_HOME": str(work_root / "data"),
            "HF_HOME": str(cache_dir / "huggingface"),
            "HF_HUB_CACHE": str(cache_dir / "huggingface" / "hub"),
            "HUGGINGFACE_HUB_CACHE": str(cache_dir / "huggingface" / "hub"),
            "TRANSFORMERS_CACHE": str(cache_dir / "huggingface" / "hub"),
            "HF_HUB_DISABLE_TELEMETRY": "1",
            "DO_NOT_TRACK": "1",
            "LLAMA_CACHE": str(cache_dir / "llama"),
            "PIP_CACHE_DIR": str(cache_dir / "pip"),
            "TORCH_HOME": str(cache_dir / "torch"),
            "NO_COLOR": "1",
            "CUDA_CACHE_DISABLE": "1",
            "CUDA_CACHE_PATH": str(cuda_dir),
            "PYTHONUTF8": "1",
            "PYTHONIOENCODING": "utf-8",
            "PYTHONNOUSERSITE": "1",
        }
    )
    return env


def _stop_process(proc: subprocess.Popen[bytes]) -> None:
    """Остановить дочерний процесс и дождаться его завершения."""
    try:
        proc.terminate()
    except OSError:
        pass
    try:
        proc.wait(timeout=2)
        return
    except subprocess.TimeoutExpired:
        pass
    try:
        proc.kill()
    except OSError:
        pass
    try:
        proc.wait(timeout=2)
    except subprocess.TimeoutExpired:
        pass


def run_process(
    command: list[str],
    *,
    cwd: Path,
    timeout: float,
    env: dict[str, str] | None = None,
    cancel_event: threading.Event | None = None,
) -> dict[str, Any]:
    """Запустить процесс без shell с тайм-аутом, отменой и явными ошибками."""
    started = time.monotonic()
    if cancel_event is not None:
        return _run_cancellable_process(
            command, cwd=cwd, timeout=timeout, env=env, cancel_event=cancel_event,
            started=started,
        )
    try:
        completed = subprocess.run(
            command,
            cwd=str(cwd),
            env=env,
            stdin=subprocess.DEVNULL,
            capture_output=True,
            timeout=timeout,
            shell=False,
            check=False,
            text=True,
            encoding="utf-8",
            errors="replace",
        )
    except subprocess.TimeoutExpired as exc:
        elapsed = round(time.monotonic() - started, 3)
        stdout = exc.stdout.decode("utf-8", "replace") if isinstance(exc.stdout, bytes) else (exc.stdout or "")
        stderr = exc.stderr.decode("utf-8", "replace") if isinstance(exc.stderr, bytes) else (exc.stderr or "")
        raise LLMError(
            f"Процесс превысил тайм-аут {timeout} с (после {elapsed} с): {command[0]}",
            stdout=stdout,
            stderr=stderr,
        ) from exc
    except OSError as exc:
        raise LLMError(f"Не удалось запустить процесс {command[0]}: {exc}") from exc
    elapsed = round(time.monotonic() - started, 3)
    if completed.returncode != 0:
        tail = (completed.stderr or completed.stdout or "").strip()[-800:]
        raise LLMError(
            f"Процесс {Path(command[0]).name} завершился с кодом "
            f"{completed.returncode}: {tail}",
            stdout=completed.stdout or "",
            stderr=completed.stderr or "",
            returncode=completed.returncode,
        )
    return {
        "returncode": completed.returncode,
        "stdout": completed.stdout or "",
        "stderr": completed.stderr or "",
        "elapsed_seconds": elapsed,
    }


def _run_cancellable_process(
    command: list[str],
    *,
    cwd: Path,
    timeout: float,
    env: dict[str, str] | None,
    cancel_event: threading.Event,
    started: float,
) -> dict[str, Any]:
    """Запуск с опросом отмены; stdout/stderr пишутся во временные файлы каталога."""
    work_dir = Path(cwd)
    stdout_path = work_dir / ".process-stdout.tmp"
    stderr_path = work_dir / ".process-stderr.tmp"
    try:
        with stdout_path.open("wb") as stdout_file, stderr_path.open("wb") as stderr_file:
            try:
                proc = subprocess.Popen(
                    command,
                    cwd=str(work_dir),
                    env=env,
                    stdin=subprocess.DEVNULL,
                    stdout=stdout_file,
                    stderr=stderr_file,
                    shell=False,
                )
            except OSError as exc:
                raise LLMError(f"Не удалось запустить процесс {command[0]}: {exc}") from exc
            deadline = started + timeout
            while True:
                returncode = proc.poll()
                if returncode is not None:
                    break
                if cancel_event.is_set():
                    _stop_process(proc)
                    raise PipelineCancelled("Процесс остановлен пользователем")
                if time.monotonic() >= deadline:
                    _stop_process(proc)
                    elapsed = round(time.monotonic() - started, 3)
                    stdout = (
                        stdout_path.read_text(encoding="utf-8", errors="replace")
                        if stdout_path.is_file()
                        else ""
                    )
                    stderr = (
                        stderr_path.read_text(encoding="utf-8", errors="replace")
                        if stderr_path.is_file()
                        else ""
                    )
                    raise LLMError(
                        f"Процесс превысил тайм-аут {timeout} с "
                        f"(после {elapsed} с): {command[0]}",
                        stdout=stdout,
                        stderr=stderr,
                    )
                time.sleep(0.05)
        stdout = stdout_path.read_text(encoding="utf-8", errors="replace")
        stderr = stderr_path.read_text(encoding="utf-8", errors="replace")
    finally:
        stdout_path.unlink(missing_ok=True)
        stderr_path.unlink(missing_ok=True)
    elapsed = round(time.monotonic() - started, 3)
    if returncode != 0:
        tail = (stderr or stdout or "").strip()[-800:]
        raise LLMError(
            f"Процесс {Path(command[0]).name} завершился с кодом {returncode}: {tail}",
            stdout=stdout,
            stderr=stderr,
            returncode=returncode,
        )
    return {
        "returncode": returncode,
        "stdout": stdout,
        "stderr": stderr,
        "elapsed_seconds": elapsed,
    }


class RunnerProtocol(Protocol):
    """Интерфейс runner стадий, общий для локального llama-cli и облачного API."""

    work_root: Path
    calls: list[dict[str, Any]]

    def __call__(self, prompt: str, stage: str, attempt: int) -> str: ...

    def cancel(self) -> None: ...


class LlamaCliRunner:
    """Вызов llama-cli CUDA с Qwen3-8B-Q4_K_M.gguf и preflight бюджета контекста."""

    local_context_limited = True

    def __init__(
        self,
        llama_cli: Path = DEFAULT_LLAMA_CLI,
        model_path: Path = DEFAULT_MODEL_PATH,
        *,
        threads: int = 0,
        context_size: int = DEFAULT_CONTEXT_SIZE,
        max_tokens: int | None = None,
        seed: int = 42,
        temperature: float = 0.2,
        timeout: int = 300,
        work_root: Path | None = None,
        cancel_event: threading.Event | None = None,
        tokenizer_path: Path | None = None,
        tokenizer_timeout: float = TOKENIZER_TIMEOUT_SECONDS,
        gpu_layers: int = 99,
    ) -> None:
        self.llama_cli = Path(llama_cli)
        self.model_path = Path(model_path)
        self.gpu_layers = max(0, int(gpu_layers))
        self.threads = threads if threads > 0 else min(8, os.cpu_count() or 1)
        self.context_size = int(context_size)
        self.max_tokens = max_tokens
        self.seed = int(seed)
        self.temperature = float(temperature)
        self.timeout = int(timeout)
        self.work_root = Path(work_root) if work_root is not None else PROJECT_ROOT / ".local-ai" / "rag"
        self.cancel_event = cancel_event
        self.tokenizer_path = tokenizer_path_for(self.llama_cli, tokenizer_path)
        self.tokenizer_timeout = float(tokenizer_timeout)
        self.calls: list[dict[str, Any]] = []
        self.last_prompt_tokens = 0
        self.last_budget: BudgetDecision | None = None
        self._token_cache: dict[str, TokenCount] = {}

    def cancel(self) -> None:
        if self.cancel_event is not None:
            self.cancel_event.set()

    def _max_tokens_for(self, stage: str) -> int:
        if self.max_tokens is not None and self.max_tokens > 0:
            return int(self.max_tokens)
        return STAGE_MAX_TOKENS.get(stage, 1000)

    def _count_prompt_tokens(
        self, prompt: str, prompt_file: Path | None
    ) -> TokenCount:
        if not self.tokenizer_path.is_file():
            return TokenCount(
                estimate_tokens_conservative(prompt),
                method="conservative",
                tokenizer_used=False,
                tokenizer_status="missing",
            )
        token_dir: Path | None = None
        tokenize_file = prompt_file
        try:
            if tokenize_file is None:
                token_dir = self.work_root / "tokenize"
                token_dir.mkdir(parents=True, exist_ok=True)
                tokenize_file = token_dir / f"prompt-{uuid.uuid4().hex}.txt"
                _write_text(tokenize_file, prompt)
            command = tokenize_command(
                self.tokenizer_path, self.model_path, tokenize_file
            )
            options: dict[str, Any] = {
                "cwd": tokenize_file.parent,
                "timeout": self.tokenizer_timeout,
                "env": isolated_env(self.work_root),
            }
            if self.cancel_event is not None:
                options["cancel_event"] = self.cancel_event
            try:
                result = run_process(command, **options)
            except PipelineCancelled:
                raise
            except LLMError as exc:
                status = "timeout" if "тайм-аут" in str(exc) else "error"
                return TokenCount(
                    estimate_tokens_conservative(prompt),
                    method="conservative",
                    tokenizer_used=False,
                    tokenizer_status=status,
                )
            count = parse_token_count(str(result.get("stdout") or ""))
            if count is None:
                count = parse_token_count(str(result.get("stderr") or ""))
            if count is None:
                return TokenCount(
                    estimate_tokens_conservative(prompt),
                    method="conservative",
                    tokenizer_used=False,
                    tokenizer_status="parse_error",
                )
            return TokenCount(count, method="tokenizer", tokenizer_used=True)
        finally:
            if token_dir is not None and prompt_file is None:
                try:
                    for item in token_dir.glob("prompt-*.txt"):
                        if item == tokenize_file:
                            item.unlink(missing_ok=True)
                    token_dir.rmdir()
                except OSError:
                    pass

    def preflight_prompt(
        self,
        prompt: str,
        stage: str,
        *,
        prompt_file: Path | None = None,
        max_tokens: int | None = None,
    ) -> BudgetDecision:
        """Посчитать промпт до llama-cli и вернуть решение о влезании в контекст."""
        if self.cancel_event is not None and self.cancel_event.is_set():
            raise PipelineCancelled("Запуск остановлен пользователем")
        output_tokens = (
            self._max_tokens_for(stage) if max_tokens is None else int(max_tokens)
        )
        cache_key = hashlib.sha256(prompt.encode("utf-8")).hexdigest()
        cached = self._token_cache.get(cache_key)
        if cached is None:
            cached = self._count_prompt_tokens(prompt, prompt_file)
            self._token_cache[cache_key] = cached
            while len(self._token_cache) > 64:
                self._token_cache.pop(next(iter(self._token_cache)))
        decision = build_budget_decision(
            stage=stage,
            prompt_tokens=cached.tokens,
            output_tokens=output_tokens,
            context_size=self.context_size,
            template_reserve=CHAT_TEMPLATE_RESERVE_TOKENS,
            tokenizer_used=cached.tokenizer_used,
            method=cached.method,
            tokenizer_status=cached.tokenizer_status,
        )
        self.last_prompt_tokens = decision.prompt_tokens
        self.last_budget = decision
        return decision

    @staticmethod
    def _overflow_from_decision(decision: BudgetDecision) -> ContextOverflowError:
        return ContextOverflowError(
            format_overflow_message(decision),
            stage=decision.stage,
            prompt_tokens=decision.prompt_tokens,
            output_tokens=decision.output_tokens,
            template_reserve=decision.template_reserve,
            context_size=decision.context_size,
            tokenizer_used=decision.tokenizer_used,
            tokenizer_status=decision.tokenizer_status,
        )

    def _make_output_overflow_error(
        self,
        *,
        stage: str,
        decision: BudgetDecision,
        output_tokens: int,
        stdout: str,
        stderr: str,
    ) -> ContextOverflowError | None:
        found = detect_context_overflow_output(stdout, stderr)
        if found is None:
            return None
        request_tokens, context_size = found
        return ContextOverflowError(
            "llama-cli сообщил о переполнении контекста локальной модели: запрос "
            "не помещается в контекст; контекст модели не увеличивается.",
            stage=stage,
            prompt_tokens=request_tokens or decision.prompt_tokens,
            output_tokens=output_tokens,
            template_reserve=CHAT_TEMPLATE_RESERVE_TOKENS,
            context_size=context_size or self.context_size,
            tokenizer_used=decision.tokenizer_used,
            tokenizer_status=decision.tokenizer_status,
        )

    def __call__(self, prompt: str, stage: str, attempt: int) -> str:
        if self.cancel_event is not None and self.cancel_event.is_set():
            raise PipelineCancelled("Запуск остановлен пользователем")
        if not self.llama_cli.is_file():
            raise LLMError("llama-cli не найден")
        if not self.model_path.is_file():
            raise LLMError("модель GGUF не найдена")
        stage_dir = self.work_root / "llm" / stage / f"attempt-{attempt}"
        stage_dir.mkdir(parents=True, exist_ok=True)
        prompt_path = stage_dir / "prompt.txt"
        transcript_path = stage_dir / "transcript.txt"
        _write_text(prompt_path, prompt)
        max_tokens = self._max_tokens_for(stage)
        decision = self.preflight_prompt(
            prompt, stage, prompt_file=prompt_path, max_tokens=max_tokens
        )
        _write_json(
            stage_dir / "budget.json",
            {
                "stage": stage,
                "attempt": attempt,
                "prompt_tokens": decision.prompt_tokens,
                "output_tokens": decision.output_tokens,
                "template_reserve": decision.template_reserve,
                "context_size": decision.context_size,
                "total_tokens": decision.total_tokens,
                "available_prompt_tokens": decision.available_prompt_tokens,
                "fits": decision.fits,
                "tokenizer_used": decision.tokenizer_used,
                "tokenizer_status": decision.tokenizer_status,
            },
        )
        if not decision.fits:
            raise self._overflow_from_decision(decision)
        args = [
            "-m", str(self.model_path),
            "-f", str(prompt_path),
            "-st",
            "--jinja",
            "-ngl", str(self.gpu_layers),
            "-t", str(self.threads),
            "-c", str(self.context_size),
            "-n", str(max_tokens),
            "--seed", str(self.seed),
            "--temp", str(self.temperature),
            "--top-p", "0.8",
            "--top-k", "20",
            "--min-p", "0",
            "--repeat-penalty", "1.05",
            "--no-warmup",
            "--no-display-prompt",
            "--color", "off",
            "--simple-io",
            "--perf",
            "-lv", "4",
            "-o", str(transcript_path),
        ]
        command = [str(self.llama_cli), *args]
        _write_json(
            stage_dir / "command.json",
            {
                "argv": command,
                "shell": False,
                "stage": stage,
                "attempt": attempt,
                "max_tokens": max_tokens,
                "context_size": self.context_size,
                "gpu_layers": self.gpu_layers,
                "adapter": None,
                "prompt_tokens": decision.prompt_tokens,
                "template_reserve": decision.template_reserve,
                "tokenizer_used": decision.tokenizer_used,
            },
        )
        process_options: dict[str, Any] = {
            "cwd": stage_dir,
            "timeout": self.timeout,
            "env": isolated_env(self.work_root),
        }
        if self.cancel_event is not None:
            process_options["cancel_event"] = self.cancel_event
        try:
            result = run_process(command, **process_options)
        except PipelineCancelled:
            raise
        except LLMError as exc:
            stdout = getattr(exc, "stdout", "") or ""
            stderr = getattr(exc, "stderr", "") or ""
            overflow = self._make_output_overflow_error(
                stage=stage,
                decision=decision,
                output_tokens=max_tokens,
                stdout=stdout or str(exc),
                stderr=stderr,
            )
            if overflow is not None:
                raise overflow from exc
            if "тайм-аут" in str(exc):
                raise LLMError("llama-cli превысил тайм-аут") from exc
            if "Не удалось запустить" in str(exc):
                raise LLMError("не удалось запустить llama-cli") from exc
            code = getattr(exc, "returncode", None)
            suffix = f" (код {code})" if code is not None else ""
            raise LLMError(f"llama-cli завершился с ошибкой{suffix}") from exc
        _write_text(stage_dir / "stdout.txt", result["stdout"])
        _write_text(stage_dir / "stderr.log", result["stderr"])
        overflow = self._make_output_overflow_error(
            stage=stage,
            decision=decision,
            output_tokens=max_tokens,
            stdout=result["stdout"],
            stderr=result["stderr"],
        )
        if overflow is not None:
            raise overflow
        if not transcript_path.is_file():
            raise LLMError("llama-cli не вернул корректный ответ (транскрипт отсутствует)")
        transcript = transcript_path.read_text(encoding="utf-8", errors="replace")
        marker = "Assistant:"
        marker_index = transcript.rfind(marker)
        if marker_index < 0:
            raise LLMError("llama-cli вернул ответ без секции Assistant")
        answer = transcript[marker_index + len(marker):].strip()
        if not answer:
            raise LLMError("llama-cli вернул пустой ответ")
        self.calls.append(
            {
                "stage": stage,
                "attempt": attempt,
                "dir": str(stage_dir),
                "elapsed_seconds": result["elapsed_seconds"],
                "max_tokens": max_tokens,
                "prompt_tokens": decision.prompt_tokens,
                "output_tokens": decision.output_tokens,
                "template_reserve": decision.template_reserve,
                "context_size": decision.context_size,
                "tokenizer_used": decision.tokenizer_used,
                "tokenizer_status": decision.tokenizer_status,
                "answer_chars": len(answer),
                "answer_sha256": _sha256_text(answer),
            }
        )
        return answer


def _strip_trailing_commas(text: str) -> str:
    """Убрать запятые перед закрывающими }/] вне строк (типичная ошибка модели)."""
    chars: list[str] = []
    in_string = False
    escaped = False
    for index, char in enumerate(text):
        if in_string:
            chars.append(char)
            if escaped:
                escaped = False
            elif char == "\\":
                escaped = True
            elif char == '"':
                in_string = False
            continue
        if char == '"':
            in_string = True
            chars.append(char)
            continue
        if char == ",":
            next_index = index + 1
            while next_index < len(text) and text[next_index] in " \t\r\n":
                next_index += 1
            if next_index < len(text) and text[next_index] in "}]":
                continue
        chars.append(char)
    return "".join(chars)


def extract_json_object(text: str) -> dict[str, Any]:
    """Извлечь первый корректный JSON-объект из ответа модели."""
    if not isinstance(text, str) or not text.strip():
        raise ValidationError("пустой ответ вместо JSON")
    cleaned = text.strip()
    if cleaned.startswith("```"):
        cleaned = re.sub(r"^```[a-zA-Z0-9_-]*\s*", "", cleaned)
    cleaned = re.sub(r"\s*```\s*$", "", cleaned)
    if (
        len(cleaned) >= 2
        and cleaned[0] == '"'
        and cleaned[-1] == '"'
    ):
        try:
            nested = json.loads(cleaned)
        except json.JSONDecodeError:
            pass
        else:
            if isinstance(nested, str) and nested.strip() != cleaned.strip():
                return extract_json_object(nested)
    candidates = (cleaned, _strip_trailing_commas(cleaned))
    for candidate in candidates:
        for strict in (True, False):
            decoder = json.JSONDecoder(strict=strict)
            for match in re.finditer(r"\{", candidate):
                try:
                    value, _end = decoder.raw_decode(candidate, match.start())
                except json.JSONDecodeError:
                    continue
                if isinstance(value, dict):
                    return value
    has_brace = "{" in cleaned
    raise ValidationError(
        "в ответе не найден корректный JSON-объект "
        f"(длина ответа: {len(cleaned)}; открывающая скобка: "
        f"{'есть' if has_brace else 'нет'})"
    )


def _stage_object(raw: str, stage: str) -> dict[str, Any]:
    """Допустим только пропуск внешней скобки после полного блока аудита."""
    if stage == "critique" and isinstance(raw, str) and raw.rstrip().endswith("}}"):
        try:
            candidate = json.loads(raw + "}")
        except json.JSONDecodeError:
            pass
        else:
            if isinstance(candidate, dict) and list(candidate)[-1:] == ["feasibility"]:
                audit = candidate["feasibility"]
                if (
                    isinstance(audit, dict)
                    and isinstance(audit.get("requirement_checks"), list)
                    and isinstance(audit.get("step_checks"), list)
                    and isinstance(audit.get("rationale"), dict)
                ):
                    # Далее обязательны обычные проверки ID, схемы и свидетельств.
                    return candidate
    return extract_json_object(raw)


def find_forbidden_keys(value: Any, path: str = "$") -> list[str]:
    found: list[str] = []
    if isinstance(value, dict):
        for key, item in value.items():
            key_text = str(key)
            key_path = f"{path}.{key_text}"
            if key_text.strip().lower() in FORBIDDEN_KEYS:
                found.append(key_path)
            found.extend(find_forbidden_keys(item, key_path))
    elif isinstance(value, list):
        for index, item in enumerate(value):
            found.extend(find_forbidden_keys(item, f"{path}[{index}]"))
    return found


def json_type_name(value: Any) -> str:
    """Безопасное имя типа значения для диагностики формы без сырых данных."""
    if value is None:
        return "null"
    if isinstance(value, bool):
        return "логическое значение"
    if isinstance(value, (int, float)):
        return "число"
    if isinstance(value, str):
        return "строка"
    if isinstance(value, list):
        return "массив"
    if isinstance(value, dict):
        return "объект"
    return "неизвестный тип"


def _clean_str(value: Any) -> str:
    return " ".join(str(value).split()) if isinstance(value, str) else ""


def _short_text(value: Any, limit: int) -> str:
    cleaned = " ".join(str(value or "").split())
    if len(cleaned) <= limit:
        return cleaned
    return cleaned[: max(0, limit - 1)].rstrip() + "…"


def _prompt_json(value: Any) -> str:
    """Компактный JSON для промпта: меньше токенов контекста Qwen без потери данных."""
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"))


_DEDUP_WORD_RE = re.compile(r"[0-9a-zа-я]+")
_DEDUP_STOPWORDS = frozenset(
    {
        "без", "быть", "все", "для", "его", "если", "есть", "или", "как", "когда",
        "между", "можно", "над", "нужно", "она", "они", "от", "перед", "по", "под",
        "после", "при", "про", "так", "только", "через", "что", "чтобы", "это",
    }
)


def _normalize_dedup_text(value: Any) -> str:
    lowered = str(value or "").casefold().replace("ё", "е")
    return " ".join(_DEDUP_WORD_RE.findall(lowered))


def _dedup_tokens(text: str) -> set[str]:
    return {
        token
        for token in _normalize_dedup_text(text).split()
        if len(token) >= 3 and token not in _DEDUP_STOPWORDS
    }


@dataclass(frozen=True)
class SolutionProfile:
    name: str
    name_tokens: frozenset[str]
    description: str
    description_tokens: frozenset[str]
    steps: tuple[str, ...]
    steps_text: str


def solution_dedup_profile(
    item: dict[str, Any], card: dict[str, Any] | None = None
) -> SolutionProfile:
    """Профиль решения для дедупликации по именам, описаниям и шагам."""
    raw_name = item.get("name") or (card or {}).get("name") or ""
    name = _normalize_dedup_text(raw_name)
    desc_parts: list[str] = []
    for field in ("essence", "reason", "summary"):
        value = item.get(field)
        if isinstance(value, str) and value.strip():
            desc_parts.append(value)
    steps_raw = item.get("steps")
    steps_list: list[Any] = list(steps_raw) if isinstance(steps_raw, list) else []
    if isinstance(card, dict):
        for field in ("summary", "text"):
            value = card.get(field)
            if isinstance(value, str) and value.strip():
                desc_parts.append(value)
        record = card.get("record")
        if isinstance(record, dict):
            for field in ("purpose", "mechanism", "idea", "summary"):
                value = record.get(field)
                if isinstance(value, str) and value.strip():
                    desc_parts.append(value)
            if not steps_list:
                record_steps = record.get("steps")
                if isinstance(record_steps, list):
                    steps_list = list(record_steps)
                elif isinstance(record_steps, str) and record_steps.strip():
                    steps_list = [record_steps]
    description = _normalize_dedup_text(" ".join(desc_parts))
    steps = tuple(
        normalized
        for normalized in (_normalize_dedup_text(step) for step in steps_list)
        if normalized
    )
    return SolutionProfile(
        name=name,
        name_tokens=frozenset(_dedup_tokens(name)),
        description=description,
        description_tokens=frozenset(_dedup_tokens(description)),
        steps=steps,
        steps_text=_normalize_dedup_text(" ".join(steps)),
    )


def is_duplicate_solution(left: SolutionProfile, right: SolutionProfile) -> bool:
    """Считать решения дублями при близких именах/описаниях/шагах."""
    if left.name and right.name:
        if left.name == right.name:
            return True
        if len(left.name) >= 5 and SequenceMatcher(None, left.name, right.name).ratio() >= 0.86:
            return True
        if left.name_tokens and right.name_tokens:
            common = len(left.name_tokens & right.name_tokens)
            union = len(left.name_tokens | right.name_tokens)
            if union and common >= 2 and common / union >= 0.75:
                return True
    if left.description and right.description:
        if left.description == right.description:
            return True
        if (
            len(left.description) >= 24
            and SequenceMatcher(None, left.description, right.description).ratio() >= 0.88
        ):
            return True
        if left.description_tokens and right.description_tokens:
            common = len(left.description_tokens & right.description_tokens)
            union = len(left.description_tokens | right.description_tokens)
            if union and common >= 4 and common / union >= 0.72:
                return True
    if left.steps and right.steps:
        left_steps = set(left.steps)
        right_steps = set(right.steps)
        if left_steps == right_steps:
            return True
        common = len(left_steps & right_steps)
        union = len(left_steps | right_steps)
        if union and common >= 1 and common / union >= 0.8:
            return True
        if (
            len(left.steps_text) >= 24
            and SequenceMatcher(None, left.steps_text, right.steps_text).ratio() >= 0.86
        ):
            return True
    return False


def unique_solution_indices(
    items: list[dict[str, Any]], card_lookup: dict[str, dict[str, Any]]
) -> list[int]:
    """Индексы первых представителей уникальных решений без изменения исходного списка."""
    profiles: list[SolutionProfile] = []
    unique: list[int] = []
    for index, item in enumerate(items):
        card = card_lookup.get(str(item.get("id", "")))
        profile = solution_dedup_profile(item, card)
        if any(is_duplicate_solution(profile, existing) for existing in profiles):
            continue
        profiles.append(profile)
        unique.append(index)
    return unique


def count_unique_solutions(
    items: list[dict[str, Any]], card_lookup: dict[str, dict[str, Any]]
) -> int:
    return len(unique_solution_indices(items, card_lookup))


def solution_summaries(
    items: list[dict[str, Any]],
    card_lookup: dict[str, dict[str, Any]],
    *,
    unique_only: bool = True,
) -> list[str]:
    """Краткие описания уже выбранных механизмов для запроса альтернатив."""
    indices = unique_solution_indices(items, card_lookup) if unique_only else list(range(len(items)))
    summaries: list[str] = []
    for index in indices:
        item = items[index]
        card = card_lookup.get(str(item.get("id", "")), {})
        name = _short_text(item.get("name") or card.get("name") or "без названия", 160)
        kind = str(item.get("kind") or card.get("kind") or "")
        kind_label = triz_catalog.KIND_LABELS.get(kind, kind)
        description = ""
        for candidate in (
            item.get("essence"),
            item.get("reason"),
            card.get("summary"),
            card.get("text"),
        ):
            if isinstance(candidate, str) and candidate.strip():
                description = _short_text(candidate, 260)
                break
        steps_raw = item.get("steps")
        steps = steps_raw if isinstance(steps_raw, list) else []
        if not steps:
            record = card.get("record") if isinstance(card, dict) else None
            if isinstance(record, dict):
                record_steps = record.get("steps")
                if isinstance(record_steps, list):
                    steps = record_steps
                elif isinstance(record_steps, str):
                    steps = [record_steps]
        steps_text = _short_text("; ".join(str(step) for step in steps), 180) if steps else ""
        line = f"- {name}"
        if kind_label:
            line += f" ({kind_label})"
        if description:
            line += f": {description}"
        if steps_text:
            line += f" | шаги: {steps_text}"
        summaries.append(line)
    return summaries


def build_alternatives_recovery_prompt(
    original_task: str,
    analysis: dict[str, Any],
    selected_summaries: list[str],
    *,
    answers_text: str | None = None,
    edits_text: str | None = None,
    max_new: int = 1,
    total_limit: int | None = None,
    rejected_summaries: Sequence[str] | None = None,
    hard_prohibitions: Sequence[str] | None = None,
) -> str:
    """Компактный запрос недостающих независимых идей с иным техническим принципом."""
    raw_card = analysis.get("task_card")
    card: dict[str, Any] = raw_card if isinstance(raw_card, dict) else {}
    constraint_lines: list[str] = []

    def add_values(source: dict[str, Any], field: str, label: str) -> None:
        raw_values = source.get(field)
        if not isinstance(raw_values, list):
            return
        values = [_short_text(value, 180) for value in raw_values if str(value).strip()]
        if values:
            constraint_lines.append(f"- {label}: " + "; ".join(values[:8]))

    for field, label in (
        ("constraints", "Запреты/ограничения"),
        ("conditions", "Условия"),
        ("unknowns", "Неизвестно"),
    ):
        add_values(card, field, label)
    if not constraint_lines:
        add_values(analysis, "facts", "Факты")
        add_values(analysis, "unknowns", "Неизвестно")
    constraints_text = "\n".join(constraint_lines) or "- не указаны"
    answers_block = (
        answers_text.strip()
        if isinstance(answers_text, str) and answers_text.strip()
        else "не заданы"
    )
    edits_block = edits_text.strip() if isinstance(edits_text, str) and edits_text.strip() else ""
    summaries_text = "\n".join(selected_summaries) or "- пока нет"
    rejected_text = (
        "\n".join(item for item in (rejected_summaries or []) if item.strip())
        or "- нет"
    )
    prohibitions_text = (
        "\n".join(item for item in (hard_prohibitions or []) if item.strip())
        or "- нет"
    )
    goal = _short_text(analysis.get("goal"), 300)
    limit_note = (
        f" Общий лимит вариантов max_methods={total_limit}; уже выбрано {len(selected_summaries)}."
        if total_limit is not None
        else ""
    )
    return f"""{ALTERNATIVES_PROMPT_MARKER} (не повторяй уже выбранные механизмы). Верни только один JSON-объект без markdown. /no_think

Исходная задача:
{original_task.strip()}

Цель по разбору: {goal or 'не указана'}

Ограничения и условия:
{constraints_text}

Уточнения и ответы пользователя:
{answers_block}
{edits_block}

Уже выбраны механизмы (не повторяй их и близкие по смыслу или шагам варианты):
{summaries_text}

Причины отбраковки после аудита ограничений (не повторяй эти механизмы и их нарушения):
{rejected_text}

Жёсткие запреты и противопоказания после аудита (не нарушай их):
{prohibitions_text}

Нужно дополнить подбор: предложи от 1 до {max_new} недостающих независимых идей с ДРУГИМИ техническими принципами, а не близкими переформулировками уже выбранного.{limit_note} Не задавай уточняющих вопросов и не возвращай questions. Не подставляй идеи без отношения к задаче; если другой принцип не обоснован, верни пустой список ideas. Не предлагай решения, нарушающие указанные запреты или повторяющие причины отбраковки.

{ANSWER_SEMANTICS_RULES}

Минимальная схема ответа (только ideas, без selected и без обёртки вокруг идеи):
{{"ideas":[{{"name":"название идеи","reason":"почему подходит","steps":["шаг"],"hypotheses":["что проверить"],"verification":["как проверить"]}}]}}

Не указывай ID, названия и источники карточек каталога; не выдумывай числа, единицы и итоговые оценки. Не считай неизвестные свойства среды/материала, доступ внутрь или контакт с рабочей средой подтверждёнными; если способ требует этого без доказательства — явно укажи условие или риск в hypotheses/verification."""


def validate_ideas_expansion(
    data: dict[str, Any], *, max_ideas: int = MAX_MODEL_IDEAS
) -> dict[str, Any]:
    """Строгая проверка ответа дополнительного запроса идей."""
    if not isinstance(data, dict):
        raise ValidationError(
            f"ожидался объект ideas, получен {json_type_name(data)}"
        )
    errors: list[str] = []
    _check_forbidden(data, errors)
    if "selected" in data:
        errors.append("selected: не допускается в дополнительном запросе независимых идей")
    if any(key not in {"ideas", "selected"} for key in data):
        errors.append("лишние поля ответа; допустим только объект ideas")
    ideas: list[dict[str, Any]] = []
    if "ideas" not in data:
        errors.append("ideas: поле отсутствует (ожидался массив)")
    else:
        raw_ideas = data["ideas"]
        if not isinstance(raw_ideas, list):
            errors.append(f"ideas: ожидался массив, получен {json_type_name(raw_ideas)}")
        elif len(raw_ideas) > max_ideas:
            errors.append(f"ideas: допускается не более {max_ideas} идей")
        else:
            ideas = _validate_model_ideas(raw_ideas, errors)
    if errors:
        raise ValidationError("; ".join(errors))
    return {"ideas": ideas}


def run_alternatives_recovery_stage(
    original_task: str,
    analysis: dict[str, Any],
    selected_summaries: list[str],
    runner: RunnerProtocol,
    run_dir: Path,
    *,
    answers_text: str | None = None,
    edits_text: str | None = None,
    max_new: int = 1,
    total_limit: int | None = None,
    attempt: int = 2,
    rejected_summaries: Sequence[str] | None = None,
    hard_prohibitions: Sequence[str] | None = None,
    artifact_tag: str = "",
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Один ограниченный запрос недостающих независимых идей."""
    validated, meta = run_stage_json(
        stage="selection",
        prompt=build_alternatives_recovery_prompt(
            original_task,
            analysis,
            selected_summaries,
            answers_text=answers_text,
            edits_text=edits_text,
            max_new=max_new,
            total_limit=total_limit,
            rejected_summaries=rejected_summaries,
            hard_prohibitions=hard_prohibitions,
        ),
        validator=validate_ideas_expansion,
        runner=runner,
        run_dir=run_dir,
        max_attempts=1,
        attempt_offset=max(0, attempt - 1),
        artifact_prefix=f"-{artifact_tag}" if artifact_tag else "",
    )
    return validated["ideas"], meta


def merge_alternative_ideas(
    selection: dict[str, Any],
    selected_cards: list[dict[str, Any]],
    ideas: list[dict[str, Any]],
    cards_by_id: dict[str, dict[str, Any]],
    *,
    max_total: int,
) -> tuple[dict[str, Any], list[dict[str, Any]], int]:
    """Добавить только новые уникальные идеи, сохранив прежние решения и их порядок."""
    existing_items = list(selection.get("selected", []))
    existing_cards = list(selected_cards)
    capacity = max(0, int(max_total) - len(existing_items))
    if capacity <= 0 or not ideas:
        return {"selected": existing_items}, existing_cards, 0
    card_lookup = dict(cards_by_id)
    for card in existing_cards:
        card_lookup.setdefault(str(card.get("id", "")), card)
    existing_profiles = [
        solution_dedup_profile(item, card_lookup.get(str(item.get("id", ""))))
        for item in existing_items
    ]
    filtered: list[dict[str, Any]] = []
    new_profiles: list[SolutionProfile] = []
    for idea in ideas:
        profile = solution_dedup_profile(idea)
        if any(
            is_duplicate_solution(profile, known)
            for known in [*existing_profiles, *new_profiles]
        ):
            continue
        filtered.append(idea)
        new_profiles.append(profile)
        if len(filtered) >= capacity:
            break
    if not filtered:
        return {"selected": existing_items}, existing_cards, 0
    reserved = {str(card_id) for card_id in cards_by_id}
    reserved.update(str(item.get("id", "")) for item in existing_items)
    reserved.update(str(card.get("id", "")) for card in existing_cards)
    idea_selection, idea_cards = build_idea_selection(
        filtered, cards_by_id, reserved_ids=reserved
    )
    merged_items = [*existing_items, *idea_selection["selected"]]
    return (
        {"selected": merged_items},
        [*existing_cards, *idea_cards],
        len(filtered),
    )


def _string_list(value: Any, where: str, errors: list[str], *, min_items: int = 0) -> list[str]:
    if not isinstance(value, list):
        errors.append(f"{where}: ожидался список строк")
        return []
    result: list[str] = []
    for index, item in enumerate(value):
        if not isinstance(item, str) or not item.strip():
            errors.append(f"{where}[{index}]: ожидалась непустая строка")
            continue
        result.append(" ".join(item.split()))
    if len(result) < min_items:
        errors.append(f"{where}: нужно не менее {min_items} элем.")
    return result


def _check_forbidden(data: dict[str, Any], errors: list[str]) -> None:
    forbidden = find_forbidden_keys(data)
    if forbidden:
        errors.append("запрещённые поля оценок: " + ", ".join(forbidden))


def validate_task_card(value: Any, where: str = "task_card") -> dict[str, Any]:
    """Структурированная карточка задачи; отсутствующие поля остаются пустыми."""
    if value is None:
        value = {}
    if not isinstance(value, dict):
        raise ValidationError(f"{where}: ожидался объект")
    errors: list[str] = []
    _check_forbidden(value, errors)
    result: dict[str, Any] = {}
    for field in TASK_CARD_TEXT_FIELDS:
        raw = value.get(field)
        if raw is None:
            result[field] = ""
        elif isinstance(raw, str):
            result[field] = " ".join(raw.split())
        else:
            errors.append(f"{where}.{field}: ожидалась строка")
            result[field] = ""
    for field in TASK_CARD_LIST_FIELDS:
        raw_list = value.get(field)
        if raw_list is None:
            result[field] = []
        else:
            result[field] = _string_list(raw_list, f"{where}.{field}", errors)
    if errors:
        raise ValidationError("; ".join(errors))
    if not result["goal"] and value.get("goal"):
        result["goal"] = str(value.get("goal"))
    return result


def validate_analysis(data: dict[str, Any]) -> dict[str, Any]:
    errors: list[str] = []
    _check_forbidden(data, errors)
    goal = _clean_str(data.get("goal"))
    if not goal:
        errors.append("goal: ожидалась непустая строка")
    facts = _string_list(data.get("facts"), "facts", errors, min_items=1)
    unknowns = _string_list(data.get("unknowns"), "unknowns", errors)
    queries_raw = _string_list(data.get("search_queries"), "search_queries", errors, min_items=1)
    queries: list[str] = []
    for query in queries_raw:
        if query not in queries:
            queries.append(query)
    if len(queries) > 8:
        queries = queries[:8]
    try:
        task_card = validate_task_card(data.get("task_card"))
    except ValidationError as exc:
        errors.append(str(exc))
        task_card = validate_task_card(None)
    if errors:
        raise ValidationError("; ".join(errors))
    return {
        "facts": facts,
        "unknowns": unknowns,
        "goal": goal,
        "search_queries": queries,
        "task_card": task_card,
    }


def _selection_question_errors(question: str, where: str) -> list[str]:
    errors: list[str] = []
    if len(question) > MAX_SELECTION_QUESTION_CHARS:
        errors.append(
            f"{where}: вопрос слишком длинный (нужен короткий закрытый вопрос об одном условии)"
        )
    if len(question) < 5 or not re.search(r"[А-Яа-яЁёA-Za-z]", question):
        errors.append(
            f"{where}: вопрос пустой или бессмысленный; нужен короткий закрытый вопрос об одном условии"
        )
    if not question.endswith("?"):
        errors.append(f"{where}: вопрос должен заканчиваться знаком «?»")
    if _OPEN_QUESTION_RE.search(question):
        errors.append(
            f"{where}: очевидно открытый вопрос недопустим; нужен короткий закрытый вопрос с ответом «Да»/«Нет»"
        )
    if _ALTERNATIVE_RE.search(question):
        errors.append(
            f"{where}: альтернатива (или/либо) недопустима; задай один вопрос об одном условии"
        )
    if _NEGATION_RE.search(question):
        errors.append(
            f"{where}: отрицание в вопросе недопустимо; сформулируй условие положительно"
        )
    if _CONJUNCTION_RE.search(question):
        errors.append(
            f"{where}: вопрос должен содержать одно условие без соединения «и»"
        )
    return errors


def _validate_preliminary_scores(
    value: Any, where: str, errors: list[str]
) -> dict[str, dict[str, Any]]:
    if value is None:
        return {}
    if not isinstance(value, dict):
        errors.append(f"{where}: ожидался объект предварительных оценок")
        return {}
    result: dict[str, dict[str, Any]] = {}
    for criterion, estimate in value.items():
        if criterion not in ESTIMATE_CRITERIA:
            errors.append(f"{where}.{criterion}: неизвестный критерий предварительной оценки")
            continue
        if not isinstance(estimate, dict):
            errors.append(f"{where}.{criterion}: ожидался объект value/rationale")
            continue
        _check_forbidden(estimate, errors)
        raw_value = estimate.get("value")
        numeric: float | None
        if raw_value is None:
            numeric = None
        elif isinstance(raw_value, (int, float)) and not isinstance(raw_value, bool):
            if not 0.0 <= float(raw_value) <= 1.0:
                errors.append(f"{where}.{criterion}.value: оценка должна быть в диапазоне 0..1")
                numeric = None
            else:
                numeric = float(raw_value)
        else:
            errors.append(f"{where}.{criterion}.value: ожидалось число 0..1 или null")
            numeric = None
        rationale = _clean_str(estimate.get("rationale"))
        if not rationale:
            errors.append(f"{where}.{criterion}.rationale: ожидалось обоснование")
        result[criterion] = {"value": numeric, "rationale": rationale}
    return result


def _idea_text_field(
    raw: dict[str, Any],
    field: str,
    where: str,
    errors: list[str],
    *,
    optional: bool = False,
) -> str:
    if field not in raw:
        if optional:
            return ""
        errors.append(f"{where}.{field}: поле отсутствует")
        return ""
    value_text = raw[field]
    if not isinstance(value_text, str):
        errors.append(
            f"{where}.{field}: ожидалась строка, получен {json_type_name(value_text)}"
        )
        return ""
    text = _clean_str(value_text)
    if not text and not optional:
        errors.append(f"{where}.{field}: ожидалась непустая строка")
    return text


def _validate_model_ideas(value: Any, errors: list[str]) -> list[dict[str, Any]]:
    if not isinstance(value, list):
        errors.append(f"ideas: ожидался массив, получен {json_type_name(value)}")
        return []
    if len(value) > MAX_MODEL_IDEAS:
        errors.append(f"ideas: допускается не более {MAX_MODEL_IDEAS} идей модели")
    ideas: list[dict[str, Any]] = []
    for index, raw in enumerate(value[:MAX_MODEL_IDEAS]):
        where = f"ideas[{index}]"
        if not isinstance(raw, dict):
            errors.append(f"{where}: ожидался объект, получен {json_type_name(raw)}")
            continue
        _check_forbidden(raw, errors)
        name = _idea_text_field(raw, "name", where, errors)
        reason = _idea_text_field(raw, "reason", where, errors)
        essence = _idea_text_field(raw, "essence", where, errors, optional=True)
        lists: dict[str, list[str]] = {}
        for field in IDEA_REQUIRED_LIST_FIELDS:
            if field not in raw:
                errors.append(
                    f"{where}.{field}: поле отсутствует (ожидался непустой массив строк)"
                )
                lists[field] = []
                continue
            raw_list = raw[field]
            if not isinstance(raw_list, list):
                errors.append(
                    f"{where}.{field}: ожидался массив, получен {json_type_name(raw_list)}"
                )
                lists[field] = []
                continue
            if not raw_list:
                errors.append(
                    f"{where}.{field}: пустой массив (нужен хотя бы один пункт)"
                )
                lists[field] = []
                continue
            lists[field] = _string_list(raw_list, f"{where}.{field}", errors, min_items=1)
        for field in IDEA_OPTIONAL_LIST_FIELDS:
            if field not in raw:
                lists[field] = []
                continue
            raw_list = raw[field]
            if not isinstance(raw_list, list):
                errors.append(
                    f"{where}.{field}: ожидался массив, получен {json_type_name(raw_list)}"
                )
                lists[field] = []
                continue
            lists[field] = _string_list(raw_list, f"{where}.{field}", errors)
        scores = _validate_preliminary_scores(
            raw.get("preliminary_estimates"), f"{where}.preliminary_estimates", errors
        )
        ideas.append(
            {
                "name": name,
                "reason": reason,
                "essence": essence,
                **lists,
                "preliminary_estimates": scores,
            }
        )
    return ideas


def _validate_selection_structure(
    data: dict[str, Any],
    allowed_ids: set[str],
    max_methods: int,
    *,
    allow_empty_selected: bool = False,
) -> dict[str, Any]:
    """Строгая структурная проверка карточек без эвристики качества вопросов.

    Проверяются запрещённые поля, непустой selected (кроме режима без каталога),
    лимит max_methods, ID только из выданных карточек, уникальность ID, непустой
    reason и структура questions (непустой список непустых строк). Формулировки
    вопросов здесь не оцениваются.
    """
    errors: list[str] = []
    _check_forbidden(data, errors)
    if "selected" not in data:
        errors.append(SELECTED_MISSING_ERROR)
        selected_raw: Any = []
    else:
        selected_raw = data["selected"]
        if not isinstance(selected_raw, list):
            errors.append(
                f"selected: ожидался массив, получен {json_type_name(selected_raw)}"
            )
            selected_raw = []
        elif not selected_raw and not allow_empty_selected:
            errors.append(EMPTY_SELECTION_ERROR)
    if len(selected_raw) > max_methods:
        errors.append(f"selected: выбрано больше {max_methods} карточек")
    selected: list[dict[str, Any]] = []
    seen: set[str] = set()
    for index, item in enumerate(selected_raw):
        where = f"selected[{index}]"
        if not isinstance(item, dict):
            errors.append(f"{where}: ожидался объект, получен {json_type_name(item)}")
            continue
        card_id = _clean_str(item.get("id"))
        if card_id not in allowed_ids:
            errors.append(f"{where}: ID отсутствует среди выданных карточек")
        if card_id in seen:
            errors.append(f"{where}: повторный ID")
        seen.add(card_id)
        reason = _clean_str(item.get("reason"))
        if not reason:
            errors.append(f"{where}.reason: ожидалась непустая строка")
        questions = _string_list(item.get("questions"), f"{where}.questions", errors, min_items=1)
        selected.append({"id": card_id, "reason": reason, "questions": questions})
    if errors:
        raise ValidationError("; ".join(errors))
    return {"selected": selected}


def validate_selection(
    data: dict[str, Any], allowed_ids: set[str], max_methods: int
) -> dict[str, Any]:
    """Строгая валидация selection по умолчанию: структура + качество вопросов."""
    errors: list[str] = []
    try:
        selection = _validate_selection_structure(data, allowed_ids, max_methods)
    except ValidationError as exc:
        errors.append(str(exc))
        selection = {"selected": []}
    for index, item in enumerate(selection["selected"]):
        for question_index, question in enumerate(item["questions"]):
            errors.extend(
                _selection_question_errors(
                    question, f"selected[{index}].questions[{question_index}]"
                )
            )
    ideas: list[dict[str, Any]] = []
    if "ideas" in data:
        ideas = _validate_model_ideas(data["ideas"], errors)
    if errors:
        raise ValidationError("; ".join(errors))
    result: dict[str, Any] = {"selected": selection["selected"]}
    if ideas:
        result["ideas"] = ideas
    return result


def validate_selection_working(
    data: dict[str, Any],
    allowed_ids: set[str],
    max_methods: int,
    *,
    allow_empty_catalog: bool = False,
) -> tuple[dict[str, Any], list[str]]:
    """Структурная проверка карточек + фильтрация эвристики вопросов для run_selection_stage.

    Возвращает все валидные карточки и собственные идеи модели; в каталожных
    карточках остаются только пригодные закрытые вопросы (до 5). Отфильтрованные
    вопросы не приводят к ошибке; пригодные вопросы не подставляются и не делятся
    механически. При пустом каталоге разрешены только идеи модели с локальными ID.
    """
    raw_ideas = data.get("ideas")
    has_ideas = isinstance(raw_ideas, list) and bool(raw_ideas)
    errors: list[str] = []
    try:
        selection = _validate_selection_structure(
            data,
            allowed_ids,
            max_methods,
            allow_empty_selected=allow_empty_catalog or has_ideas,
        )
    except ValidationError as exc:
        errors.append(str(exc))
        selection = {"selected": []}
    ideas: list[dict[str, Any]] = []
    if "ideas" in data:
        ideas = _validate_model_ideas(raw_ideas, errors)
    if errors:
        raise ValidationError("; ".join(errors))
    if not selection["selected"] and not ideas:
        raise ValidationError(EMPTY_SELECTION_ERROR)
    filtered_selected: list[dict[str, Any]] = []
    rejected: list[str] = []
    for index, item in enumerate(selection["selected"]):
        usable: list[str] = []
        for question_index, question in enumerate(item["questions"]):
            where = f"selected[{index}].questions[{question_index}]"
            question_errors = _selection_question_errors(question, where)
            if question_errors:
                rejected.extend(question_errors)
                continue
            if len(usable) < MAX_SELECTION_QUESTIONS:
                usable.append(question)
            else:
                rejected.append(
                    f"{where}: оставлен максимум {MAX_SELECTION_QUESTIONS} пригодных вопросов; лишний отфильтрован"
                )
        filtered_selected.append(
            {"id": item["id"], "reason": item["reason"], "questions": usable}
        )
    result: dict[str, Any] = {"selected": filtered_selected}
    if ideas:
        result["ideas"] = ideas
    return result, rejected


def _normalize_triz_principles(value: Any) -> list[str]:
    """Сопоставить названия приёмов ТРИЗ с каноническими 40 приёмами (до 3)."""
    if not isinstance(value, list):
        return []
    names = TRIZ_PRINCIPLE_NAMES
    normalized = [
        " ".join(name.casefold().replace("ё", "е").split()) for name in names
    ]
    result: list[str] = []
    for raw in value:
        if not isinstance(raw, str) or not raw.strip():
            continue
        text = " ".join(raw.casefold().replace("ё", "е").split())
        number_match = re.search(
            r"(?:принцип|при[её]м|p\s*-?)\s*(\d{1,2})", text
        )
        match = ""
        if number_match is not None:
            number = int(number_match.group(1))
            if 1 <= number <= len(names):
                match = names[number - 1]
        if not match:
            for index, alias in sorted(
                enumerate(normalized), key=lambda pair: len(pair[1]), reverse=True
            ):
                if alias and alias in text:
                    match = names[index]
                    break
        if match and match not in result:
            result.append(match)
        if len(result) >= 3:
            break
    return result


def _parse_application_fields(
    item: dict[str, Any], where: str, errors: list[str]
) -> dict[str, Any]:
    steps = _string_list(item.get("steps"), f"{where}.steps", errors, min_items=1)
    confirmed = _string_list(item.get("confirmed"), f"{where}.confirmed", errors)
    hypotheses = _string_list(
        item.get("hypotheses"), f"{where}.hypotheses", errors, min_items=1
    )
    data_gaps = _string_list(item.get("data_gaps"), f"{where}.data_gaps", errors)
    triz_principles = _normalize_triz_principles(item.get("triz_principles"))

    def optional_list(field: str) -> list[str]:
        raw = item.get(field)
        if raw is None:
            return []
        return _string_list(raw, f"{where}.{field}", errors)

    essence = _clean_str(item.get("essence"))
    detailed_lists = {
        field: optional_list(field)
        for field in ("resources", "calculations", "pros", "cons", "risks", "limitations")
    }
    preliminary = _validate_preliminary_scores(
        item.get("preliminary_estimates"), f"{where}.preliminary_estimates", errors
    )
    return {
        "essence": essence,
        "triz_principles": triz_principles,
        "steps": steps,
        "confirmed": confirmed,
        "hypotheses": hypotheses,
        "data_gaps": data_gaps,
        **detailed_lists,
        "preliminary_estimates": preliminary,
    }


def _parse_critique_fields(
    item: dict[str, Any], where: str, errors: list[str], *, rescore: bool = False
) -> dict[str, Any]:
    allowed_verdicts = {"supported", "conditional", "not_applicable"}
    verdict = _clean_str(item.get("verdict"))
    if verdict not in allowed_verdicts:
        errors.append(f"{where}.verdict: допустимо только supported, conditional, not_applicable")
    conditions_met = _string_list(item.get("conditions_met"), f"{where}.conditions_met", errors)
    conditions_unclear = _string_list(
        item.get("conditions_unclear"), f"{where}.conditions_unclear", errors
    )
    contraindications = _string_list(
        item.get("contraindications_triggered"),
        f"{where}.contraindications_triggered",
        errors,
    )
    critique = _clean_str(item.get("critique"))
    if not critique:
        errors.append(f"{where}.critique: ожидалась непустая строка")
    verification = _string_list(
        item.get("verification"), f"{where}.verification", errors, min_items=1
    )
    extra = {}
    if rescore or item.get("preliminary_estimates"):
        raw = item.get("preliminary_estimates")
        estimates = _validate_preliminary_scores(raw, f"{where}.preliminary_estimates", errors)
        if rescore and (
            set(estimates) != set(ESTIMATE_CRITERIA)
            or any("value" not in raw[key] for key in estimates)
        ):
            errors.append(f"{where}.preliminary_estimates: нужны все 8 оценок с value и rationale")
        extra["preliminary_scores"] = estimates
    return {
        **extra,
        "verdict": verdict,
        "conditions_met": conditions_met,
        "conditions_unclear": conditions_unclear,
        "contraindications_triggered": contraindications,
        "critique": critique,
        "verification": verification,
    }


def validate_applications(data: dict[str, Any], selected_ids: list[str]) -> dict[str, Any]:
    errors: list[str] = []
    _check_forbidden(data, errors)
    applications_raw = data.get("applications")
    if not isinstance(applications_raw, list):
        errors.append("applications: ожидался список")
        applications_raw = []
    expected = set(selected_ids)
    seen: set[str] = set()
    applications: list[dict[str, Any]] = []
    for index, item in enumerate(applications_raw):
        where = f"applications[{index}]"
        if not isinstance(item, dict):
            errors.append(f"{where}: ожидался объект")
            continue
        card_id = _clean_str(item.get("id"))
        if card_id not in expected:
            errors.append(f"{where}: ID не входит в выбранные карточки")
        if card_id in seen:
            errors.append(f"{where}: повторный ID")
        seen.add(card_id)
        fields = _parse_application_fields(item, where, errors)
        applications.append({"id": card_id, **fields})
    missing = sorted(expected - seen)
    if missing:
        errors.append("applications: нет применения для ID " + ", ".join(missing))
    if errors:
        raise ValidationError("; ".join(errors))
    return {"applications": applications}


def validate_critiques(
    data: dict[str, Any], selected_ids: list[str], *, rescore: bool = False
) -> dict[str, Any]:
    errors: list[str] = []
    _check_forbidden(data, errors)
    critiques_raw = data.get("critiques")
    if not isinstance(critiques_raw, list):
        errors.append("critiques: ожидался список")
        critiques_raw = []
    expected = set(selected_ids)
    seen: set[str] = set()
    critiques: list[dict[str, Any]] = []
    for index, item in enumerate(critiques_raw):
        where = f"critiques[{index}]"
        if not isinstance(item, dict):
            errors.append(f"{where}: ожидался объект")
            continue
        card_id = _clean_str(item.get("id"))
        if card_id not in expected:
            errors.append(f"{where}: ID не входит в выбранные карточки")
        if card_id in seen:
            errors.append(f"{where}: повторный ID")
        seen.add(card_id)
        fields = _parse_critique_fields(item, where, errors, rescore=rescore)
        critiques.append({"id": card_id, **fields})
    missing = sorted(expected - seen)
    if missing:
        errors.append("critiques: нет критики для ID " + ", ".join(missing))
    if errors:
        raise ValidationError("; ".join(errors))
    return {"critiques": critiques}


def _normalize_single_item_payload(
    data: dict[str, Any],
    *,
    list_key: str,
    expected_ids: list[str] | set[str],
) -> dict[str, Any]:
    """Привести однозначный одиночный объект с точным ID к виду со списком."""
    if not isinstance(data, dict):
        return data
    expected = {str(item_id) for item_id in expected_ids}
    if list_key not in data and "id" in data:
        item_id = _clean_str(data.get("id"))
        if item_id in expected:
            return {list_key: [data]}
        return data
    raw = data.get(list_key)
    if isinstance(raw, dict):
        item_id = _clean_str(raw.get("id"))
        if item_id in expected:
            return {**data, list_key: [raw]}
    return data


def normalize_application_payload(
    data: dict[str, Any], expected_ids: list[str] | set[str]
) -> dict[str, Any]:
    return _normalize_single_item_payload(
        data, list_key="applications", expected_ids=expected_ids
    )


def normalize_critique_payload(
    data: dict[str, Any], expected_ids: list[str] | set[str]
) -> dict[str, Any]:
    return _normalize_single_item_payload(
        data, list_key="critiques", expected_ids=expected_ids
    )


def _parse_stage_items_partial(
    data: dict[str, Any],
    expected_ids: list[str],
    *,
    list_key: str,
    normalizer: Callable[[dict[str, Any], list[str]], dict[str, Any]],
    fields_parser: Callable[[dict[str, Any], str, list[str]], dict[str, Any]],
) -> tuple[dict[str, dict[str, Any]], list[str]]:
    """Разобрать пакет по вариантам: валидные ID сохранить, спорные не принимать."""
    errors: list[str] = []
    _check_forbidden(data, errors)
    if errors:
        return {}, errors
    normalized = normalizer(data, expected_ids)
    raw = normalized.get(list_key) if isinstance(normalized, dict) else None
    if not isinstance(raw, list):
        return {}, [f"{list_key}: ожидался список"]
    expected = {str(item_id) for item_id in expected_ids}
    entries: list[tuple[int, Any, str]] = []
    counts: dict[str, int] = {}
    for index, item in enumerate(raw):
        card_id = _clean_str(item.get("id")) if isinstance(item, dict) else ""
        entries.append((index, item, card_id))
        if card_id in expected:
            counts[card_id] = counts.get(card_id, 0) + 1
    duplicate_ids = {card_id for card_id, count in counts.items() if count > 1}
    if duplicate_ids:
        errors.append(f"{list_key}: повторный ID")
    accepted: dict[str, dict[str, Any]] = {}
    for index, item, card_id in entries:
        where = f"{list_key}[{index}]"
        if not isinstance(item, dict):
            errors.append(f"{where}: ожидался объект")
            continue
        if card_id not in expected:
            errors.append(f"{where}: ID не входит в выбранные карточки")
            continue
        if card_id in duplicate_ids or card_id in accepted:
            continue
        item_errors: list[str] = []
        parsed = fields_parser(item, where, item_errors)
        if item_errors:
            errors.extend(item_errors)
            continue
        accepted[card_id] = parsed
    return accepted, errors


def parse_applications_partial(
    data: dict[str, Any], expected_ids: list[str]
) -> tuple[dict[str, dict[str, Any]], list[str]]:
    return _parse_stage_items_partial(
        data,
        expected_ids,
        list_key="applications",
        normalizer=normalize_application_payload,
        fields_parser=_parse_application_fields,
    )


def parse_critiques_partial(
    data: dict[str, Any], expected_ids: list[str], *, rescore: bool = False
) -> tuple[dict[str, dict[str, Any]], list[str]]:
    return _parse_stage_items_partial(
        data,
        expected_ids,
        list_key="critiques",
        normalizer=normalize_critique_payload,
        fields_parser=partial(_parse_critique_fields, rescore=rescore),
    )


def _extract_raw_item(
    data: dict[str, Any],
    *,
    list_key: str,
    normalizer: Callable[[dict[str, Any], list[str]], dict[str, Any]],
    expected_ids: list[str],
    item_id: str,
) -> dict[str, Any] | None:
    normalized = normalizer(data, expected_ids)
    raw = normalized.get(list_key) if isinstance(normalized, dict) else None
    if not isinstance(raw, list):
        return None
    matches = [
        item
        for item in raw
        if isinstance(item, dict) and _clean_str(item.get("id")) == item_id
    ]
    if len(matches) != 1:
        return None
    return matches[0]


def build_analysis_prompt(task_text: str) -> str:
    return f"""Ты — аналитик ТРИЗ. Разбери задачу по-русски: полезная функция, вредное взаимодействие, ресурсы. Верни только один JSON-объект без markdown и пояснений. /no_think

Задача и уточнения пользователя:
{task_text}

Схема ответа:
{{"facts": ["только явно данные факты"], "unknowns": ["Первый закрытый вопрос?", "Второй закрытый вопрос?"], "goal": "цель одной фразой", "search_queries": ["3–6 поисковых формулировок на русском"], "task_card": {{"domain": "", "object": "", "goal": "", "conditions": [], "constraints": [], "resources": [], "technical_contradiction": "", "physical_contradiction": "", "ideal_result": "", "unknowns": []}}}}

Требования:
- facts — только прямо из условия и уточнений; не додумывай параметры, материалы, среду, доступ.
- unknowns — сформулируй от 2 до 5 разных уточняющих вопросов именно по задаче. Спрашивай о неизвестных условиях, от которых зависит выбор решения. Учитывай уже данные факты, запреты и ответы. Один вопрос — одно условие, ответ «Да» или «Нет», в конце «?». Без отрицаний, «или», «либо» и объединения через «и».
- task_card — только явно следующее из условия, уточнений и правок пользователя; условия, ограничения, ресурсы — списками; неизвестное не выдумывай. goal — полезная функция; technical_contradiction — что улучшаем и что ухудшается; physical_contradiction — противоположные требования к одному свойству; ideal_result — желаемый результат без вреда и лишних ресурсов (не факт).
- search_queries — синонимы, физические явления, измерительные методы; без конкретных ответов и ID.
- Повторный разбор: перенеси ответы (Да — подтверждённое условие, Нет — опровергнутое, пропуск — неизвестно) в facts; опровергнутое не считай подтверждённым.
- facts и unknowns — до 5 кратких пунктов каждый; не добавляй числовые оценки, вероятности, баллы и лишние поля.

{ANSWER_SEMANTICS_RULES}"""


def initial_questions(
    task: str, analysis: dict[str, Any], existing: list[str], runner: RunnerProtocol, run_dir: Path,
) -> list[str]:
    """Дополнить первый раунд вопросами модели, не подставляя готовые ответы."""
    needed = 2 - len(existing)
    if needed <= 0:
        return []
    known = extract_explicit_facts(task)
    questions: list[str] = []
    seen = {parameter_key(q) for q in existing}

    def collect(items: list[str]) -> None:
        for question in items:
            key = parameter_key(question)
            if (
                not key or key in seen or key in known or is_design_detail(question)
                or _selection_question_errors(question, "questions")
            ):
                continue
            seen.add(key)
            questions.append(question)
            if len(questions) == needed:
                break

    collect(analysis["unknowns"])
    if len(questions) < needed:
        prompt = f"""Сформулируй 2–5 разных уточняющих вопросов для выбора решения задачи.
Задача пользователя:
{task}
Цель: {analysis["goal"]}
Уже учтённые вопросы, не повторяй: {_prompt_json(existing + questions)}
Не спрашивай о том, что пользователь уже указал. Не предлагай решения.
{SELECTION_QUESTION_RULES}
Верни только JSON вида {{"questions": ["...?", "...?"]}}. /no_think"""

        def validate(data: dict[str, Any]) -> dict[str, Any]:
            errors: list[str] = []
            _check_forbidden(data, errors)
            raw = _string_list(data.get("questions"), "questions", errors)
            if errors:
                raise ValidationError("; ".join(errors))
            collect(raw)
            if len(questions) < needed:
                raise ValidationError("Нужны разные закрытые вопросы о ещё неизвестных условиях.")
            return {"questions": questions}

        try:
            run_stage_json(
                stage="initial_questions", prompt=prompt, validator=validate,
                runner=runner, run_dir=run_dir,
            )
        except StageError as exc:
            # Сохраняем пригодные вопросы при ошибке формата, ошибки вызова передаём выше.
            if len(exc.validation_errors) != exc.attempts:
                raise
    return questions


def _selection_cards_short(issued_cards: list[dict[str, Any]]) -> str:
    return "\n".join(
        f"- {card['id']}: {_clean_str(card.get('name'))[:160]}" for card in issued_cards
    )


def build_selection_prompt(
    task_text: str,
    analysis: dict[str, Any],
    issued_cards: list[dict[str, Any]],
    max_methods: int,
    *,
    answers_text: str | None = None,
    repeated: bool = False,
    compact_cards: bool = True,
) -> str:
    if compact_cards:
        compact_prompts, _context_diag = select_compact_cards(
            issued_cards,
            operation=ContextOperation.METHOD_MATCHING,
            manager=ContextManager(),
            card_limit=240,
        )
        cards_text = "\n\n".join(compact_prompts)
    else:
        cards_text = "\n\n".join(
            triz_catalog.card_prompt_text(card, max_chars=600) for card in issued_cards
        )
    allowed_ids = ", ".join(card["id"] for card in issued_cards)
    if issued_cards:
        cards_block = f"""Карточки каталога (используй только реальные ID; названия и источники подставит программа):
{cards_text}

Допустимые ID: {allowed_ids}

Выбери 1–{max_methods} подходящих карточек по реальным ID или предложи 1–{MAX_MODEL_IDEAS} конкретных независимых идей; можно вернуть оба варианта. Если подходящей карточки нет, верни "selected":[] и одну конкретную идею в ideas — это допустимо и при непустом каталоге. Не выдумывай ID, названия, источники, числа и вероятности."""
        repeated_selected_rule = (
            "- Верни хотя бы одно решение: selected и/или ideas. Одна конкретная независимая идея "
            "допустима и при непустом каталоге; если подходящей карточки нет, selected может быть []."
        )
    else:
        cards_block = (
            "Каталог пуст или поиск не дал подходящих карточек: верни \"selected\":[] "
            "и предложи в ideas одну или несколько конкретных независимых идей. "
            "Не придумывай ID, названия и источники каталога."
        )
        repeated_selected_rule = (
            "- Карточек каталога нет: selected оставь [], решения предложи в ideas."
        )
    repeated_block = ""
    if repeated:
        answers_block = (
            (answers_text or "").strip()
            or "Ответы уже учтены в тексте задачи и разборе; новых вопросов от пользователя не требуется."
        )
        repeated_block = f"""

Это ПОВТОРНЫЙ выбор: уже полученные ответы — входные данные, а не новые вопросы; не задавай их повторно.
Ответы пользователя:
{answers_block}

{repeated_selected_rule}
- Поле questions обязательно для выбранной карточки: 1–5 коротких закрытых вопросов об одном условии с ответом «Да»/«Нет». Не повторяй уже заданные вопросы; если новых уточняющих вопросов больше нет или все вопросы уже получили ответы, верни один короткий вопрос по оставшемуся условию либо предложи идею без выбора карточки.
- В пуле исходные проверенные карточки; оцени их применимость заново с учётом ответов пользователя (Да — подтверждение, Нет — отрицание, пропуск — неизвестно) и покажи это в reason.
- Бери только реальные ID из допустимого списка; названия, новые методы каталога, источники и числовые оценки не выдумывай."""
    return f"""Ты — консультант по ТРИЗ. Выбери подходящие карточки по реальным ID и/или предложи собственные независимые идеи. Верни только один JSON-объект без markdown. /no_think

Задача, уточнения и правки пользователя:
{task_text}

Разбор задачи (JSON):
{_prompt_json(_compact_analysis_brief(analysis))}

{cards_block}

В reason свяжи приём, конкретное изменение объекта, физический механизм и цель; применяй ресурс самого объекта и не переноси чужие детали. Для противоположных свойств рассмотри разделение во времени или пространстве. Исключи прямой конфликт с запретом; при неизвестном условии задай решающий вопрос первым.
Ориентир — до {TARGET_ALTERNATIVE_PRINCIPLES} разных технических принципов, если это обоснованно задачей; это ориентир, а не жёсткий потолок и не повод подставлять неподходящие решения. Общий лимит max_methods={max_methods} на selected и ideas. Если selected заполняет лимит, ideas оставь пустым. Разные варианты должны опираться на разные физические/технические принципы, а не близкие переформулировки; одного сильного способа достаточно. Только при другом обоснованном механизме недостающие альтернативы предложи в ideas; не дублируй механизм. Не считай неизвестные свойства среды или материала, доступ к внутренним частям и контакт с рабочей средой подтверждёнными: без доказательства отрази сомнение в reason/questions и не выбирай способ заведомо совместимым с запретами.

{SELECTION_QUESTION_RULES}

{ANSWER_SEMANTICS_RULES}{repeated_block}

Компактная схема ответа (обязательны указанные поля; достаточно одного решения — selected или ideas; необязательные поля можно опустить; reason — 1 предложение, questions — до 5 коротких, steps идеи — 1–3 кратких пункта):
{{"selected":[{{"id":"допустимый ID","reason":"почему подходит","questions":["Условие выполнено?"]}}],"ideas":[{{"name":"название идеи","reason":"почему подходит","steps":["шаг"],"hypotheses":["что проверить"],"verification":["как проверить"]}}]}}

Пример корректного JSON (ID замени на реальный допустимый; одна конкретная идея допустима и при непустом каталоге; для идеи обязательны name, reason, steps, hypotheses, verification):
{{"selected":[],"ideas":[{{"name":"Конкретная независимая идея","reason":"почему подходит к задаче","steps":["первый шаг"],"hypotheses":["что нужно проверить"],"verification":["как проверить экспериментально"]}}]}}

Не выдумывай ID каталога, названия, источники, числа и итоговые оценки. Для questions используй короткие закрытые вопросы об одном условии с «?», без отрицаний, «или»/«либо» и соединения «и»."""


def build_selection_recovery_prompt(
    task_text: str,
    analysis: dict[str, Any],
    issued_cards: list[dict[str, Any]],
    max_methods: int,
    *,
    answers_text: str | None = None,
) -> str:
    """Короткий целевой повтор выбора после точного пустого первичного ответа."""
    allowed_ids = ", ".join(card["id"] for card in issued_cards)
    if issued_cards:
        cards_block = (
            f"Допустимые ID: {allowed_ids}\n"
            "Кратко карточки:\n"
            f"{_selection_cards_short(issued_cards)}"
        )
    else:
        cards_block = (
            "Карточек каталога нет: selected должен быть пустым массивом [], "
            "решения предложи в ideas."
        )
    answers_block = ""
    if answers_text and answers_text.strip():
        answers_block = f"\nОтветы пользователя:\n{answers_text.strip()}\n"
    goal = _clean_str(analysis.get("goal"))
    return f"""Короткий повтор выбора после пустого ответа. Исключи конфликт с запретами. В reason объясни механизм, в questions сначала уточни решающее условие. Верни только один JSON-объект без markdown. /no_think

Задача, уточнения и правки пользователя:
{task_text}
{answers_block}
Цель по разбору: {goal or 'не указана'}

{cards_block}

Нужно хотя бы одно решение:
- если подходящей карточки нет, предложи ОДНУ конкретную независимую идею в ideas с обязательными полями name, reason, steps, hypotheses, verification (массивы непустые):
{{"selected":[],"ideas":[{{"name":"название идеи","reason":"почему подходит","steps":["шаг"],"hypotheses":["что проверить"],"verification":["как проверить"]}}]}}
- либо выбери один реальный допустимый ID (не более {max_methods}) с причиной и одним коротким закрытым вопросом об одном условии с «?», без отрицаний, «или»/«либо» и «и»:
{{"selected":[{{"id":"допустимый ID","reason":"почему подходит","questions":["Условие выполнено?"]}}],"ideas":[]}}
Можно вернуть selected и ideas вместе; пустой selected допустим, если есть идея. Не выдумывай ID каталога, названия, источники, числа и итоговые оценки."""


def build_idea_recovery_prompt(task_text: str, analysis: dict[str, Any]) -> str:
    """Простая плоская схема одной идеи без selected для ограниченного recovery в GUI."""
    goal = _clean_str(analysis.get("goal"))
    facts = [str(item) for item in analysis.get("facts", [])][:5]
    unknowns = [str(item) for item in analysis.get("unknowns", [])][:5]
    facts_text = "; ".join(facts) or "не указаны"
    unknowns_text = "; ".join(unknowns) or "не указаны"
    return f"""Ты — инженер-конструктор ТРИЗ. Карточки каталога не подошли. Предложи ОДНУ конкретную независимую идею решения задачи. Верни только один JSON-объект без markdown, без поля выбора карточек и без обёртки ideas. /no_think

Задача, уточнения и правки пользователя:
{task_text}

Цель по разбору: {goal or 'не указана'}
Соблюдай все запреты исходной задачи, даже если их нет в кратком разборе.
Известные факты: {facts_text}
Неизвестно: {unknowns_text}

Схема ответа (обязательные поля name, reason, steps, hypotheses, verification; массивы непустые):
{{"name":"название идеи","reason":"почему подходит","steps":["шаг"],"hypotheses":["что проверить"],"verification":["как проверить"]}}

Не указывай ID, названия или источники карточек каталога; не выдумывай числа, единицы и итоговые оценки. Расчёты допустимы только по известным величинам."""


def validate_idea_recovery(data: dict[str, Any]) -> dict[str, Any]:
    """Строгая проверка плоского ответа с одной идеей без selected."""
    if not isinstance(data, dict):
        raise ValidationError(f"ожидался объект одной идеи, получен {json_type_name(data)}")
    errors: list[str] = []
    _check_forbidden(data, errors)
    if "selected" in data:
        errors.append("selected: не допускается в ответе на запрос одной независимой идеи")
    if any(key not in IDEA_RECOVERY_FIELDS and key != "selected" for key in data):
        errors.append("лишние поля ответа; допустимы только поля одной идеи")
    ideas = _validate_model_ideas([data], errors)
    if errors or len(ideas) != 1:
        if not errors:
            errors.append("не удалось разобрать одну независимую идею")
        raise ValidationError("; ".join(errors))
    return {"ideas": ideas}


def _selection_fallback_prompt_note(target: str) -> str:
    return f"""

ВАЖНО: повторный выбор после уточнений не дал нового непустого списка, поэтому ниже используются только исходные выбранные карточки как ПРЕДВАРИТЕЛЬНЫЕ кандидаты. Обязательно перепроверь применимость каждой карточки с учётом уже полученных ответов пользователя; не считай предыдущий выбор подтверждённым.
- {target}
- Не выдумывай ID, методы, названия и числовые оценки; не подменяй карточки."""


def _selected_cards_prompt_text(
    selected_cards: list[dict[str, Any]], *, max_chars: int = 700
) -> str:
    """Текст карточек для application/critique без дублирования данных идей из selection."""
    parts: list[str] = []
    for card in selected_cards:
        if (
            card.get("kind") == MODEL_IDEA_KIND
            or card.get("source") == MODEL_IDEA_SOURCE
        ):
            parts.append(
                f"### ID: {card.get('id', '')} | независимая идея: {card.get('name', '')} "
                "(полные данные идеи уже в «Выбор (JSON)», не дублируются)"
            )
        else:
            parts.append(triz_catalog.card_prompt_text(card, max_chars=max_chars))
    return "\n\n".join(parts)


def build_application_prompt(
    task_text: str,
    analysis: dict[str, Any],
    selected_cards: list[dict[str, Any]],
    selection: dict[str, Any],
    *,
    selection_fallback: bool = False,
) -> str:
    cards_text = _selected_cards_prompt_text(selected_cards)
    ids_text = ", ".join(card["id"] for card in selected_cards)
    fallback_note = ""
    if selection_fallback:
        fallback_note = _selection_fallback_prompt_note(
            "Если карточка или шаг не подходит с учётом ответов, прямо укажи ограничение или неприменимость в steps, hypotheses или data_gaps."
        )
    return f"""Ты — инженер-консультант по ТРИЗ. Преобразуй объект задачи выбранным приёмом: конкретное действие, физическая причина эффекта, измерение цели при неизменных ограничениях; при неизвестной причине сначала диагностика. Не копируй чужие шаги и показатели. Верни только один JSON-объект без markdown. /no_think

Задача и уточнения:
{task_text}

Разбор задачи (JSON):
{_prompt_json(_compact_analysis_brief(analysis))}

Выбор (JSON):
{_prompt_json(selection)}

Выбранные карточки:
{cards_text}

Для каждой карточки из списка ({ids_text}) верни:
- id — только ID из списка; triz_principles — 1–3 приёма точными названиями из 40 приёмов по сути преобразования: {TRIZ_PRINCIPLES_PROMPT_LIST}.
- steps — конкретные шаги с учётом условий и противопоказаний; неподтверждённые врезку, контакт с рабочей средой, ввод вещества, нагрев или доступ помечай условным/ограничением.
- confirmed — только прямо данное в условии и уточнениях (цитаты пользователя или []); свойства среды, материал, заполненность полостей, доступ внутрь/к поверхности, электропроводность без данных — в hypotheses/data_gaps. Вопрос в questions без ответа — неизвестное условие.
- hypotheses — условные идеи и предположения для проверки; data_gaps — каких данных не хватает.
- Объясни, как соблюдены запреты и ограничения задачи. Не считай неизвестные свойства среды/материала и доступ к внутренним частям подтверждёнными; внешние электроды или датчики на поверхности не доказывают контакт с рабочей средой или доступ внутрь; недоказанное — в hypotheses/data_gaps/limitations/risks.
- Если ответ «Нет» опровергает условие или делает шаг несовместимым, исключи или адаптируй шаг и отрази это в steps, hypotheses или data_gaps; не переноси опровергнутое в confirmed; покажи влияние ответов.
- В первом шаге проверь неизвестную предпосылку, далее — действие и наблюдаемый эффект; известный запрет не проси подтвердить повторно.

Числовые оценки дай только в preliminary_estimates. Оцени соответствие цели и принципу по описанию решения. Не выдумывай результаты измерений и итоговый балл; названия карточек не добавляй.

{ANSWER_SEMANTICS_RULES}{fallback_note}

Схема ответа:
{{"applications": [{{"id": "ID", "essence": "суть решения одной фразой", "triz_principles": ["Дробление"], "steps": ["шаг 1"], "confirmed": ["подтверждено фактом"], "hypotheses": ["условная идея"], "data_gaps": ["не хватает данных"], "resources": ["ресурс"], "calculations": ["расчёт только по известным величинам с единицами"], "pros": ["плюс"], "cons": ["минус"], "risks": ["риск"], "limitations": ["ограничение"], "preliminary_estimates": {{"goal": {{"value": 0.7, "rationale": "обоснование"}}, "risks": {{"value": null, "rationale": "неизвестно"}}}}}}]}}

Поля: essence — суть с механизмом и целью (1–2 предложения); limitations — причина неоднозначности; не дублируй поля. steps — 2–5 кратких пунктов; списки resources/calculations/pros/cons/risks/limitations — не более 3 пунктов каждый, только по известным данным; расчёты — только по известным величинам с единицами. preliminary_estimates — объект ровно с 8 ключами ({", ".join(ESTIMATE_CRITERIA)}): value 0..1 с кратким rationale (до 12 слов) или null с причиной; не пропускай критерии, не заменяй value строкой и не выставляй итоговый балл (это не итоговый балл); ID только из списка."""


def build_application_retry_prompt(
    task_text: str,
    analysis: dict[str, Any],
    selected_card: dict[str, Any],
    selection: dict[str, Any],
    item_id: str,
    *,
    selection_fallback: bool = False,
) -> str:
    """Компактный запрос применения только одного недостающего варианта."""
    cards_text = _selected_cards_prompt_text([selected_card])
    preliminary_example = ", ".join(
        f'"{criterion}": {{"value": 0.5, "rationale": "краткое обоснование"}}'
        for criterion in ESTIMATE_CRITERIA
    )
    fallback_note = ""
    if selection_fallback:
        fallback_note = _selection_fallback_prompt_note(
            "Если карточка или шаг не подходит с учётом ответов, прямо укажи ограничение или неприменимость в steps, hypotheses или data_gaps."
        )
    return f"""Ты — инженер-консультант по ТРИЗ. Примени только одну карточку к задаче. Верни только один JSON-объект без markdown. /no_think

Задача и уточнения:
{task_text}

Разбор (JSON): {_prompt_json(_compact_analysis_brief(analysis))}

Выбор для ID (JSON): {_prompt_json(selection)}

Карточка:
{cards_text}

Для каждой карточки из списка ({item_id}) верни ровно один объект с точным id "{item_id}" без обёртки applications:
- triz_principles — 1–3 точных названия из 40 приёмов по сути преобразования (например, «Дробление», «Посредник», «Обратить вред в пользу»), без лишних.
- preliminary_estimates — обязательный объект ровно с 8 ключами ({", ".join(ESTIMATE_CRITERIA)}); для каждого value 0..1 с rationale или null с причиной; не пропускай критерии и не выставляй итоговый балл (это не итоговый балл).
- steps — конкретные шаги; неподтверждённые врезку, контакт с рабочей средой, ввод вещества, нагрев или доступ помечай условными/ограничением. В первом шаге проверь неизвестную предпосылку, далее — действие и эффект. Известный запрет не проси подтвердить повторно.
- confirmed — только прямо данные факты и уточнения; неизвестные свойства, материал, доступ — в hypotheses/data_gaps; hypotheses — условные идеи, data_gaps — каких данных не хватает.
- Объясни, как соблюдены запреты; не считай неизвестные свойства/доступ/контакт подтверждёнными (внешние электроды или датчики на поверхности не доказывают контакт с рабочей средой или доступ внутрь); недоказанное — в hypotheses/data_gaps/limitations/risks.
- Если ответ «Нет» опровергает условие, адаптируй шаг или исключи его и отрази влияние ответов.

Числовые оценки дай только в preliminary_estimates. Оцени соответствие цели и принципу по описанию решения. Не выдумывай результаты измерений и итоговый балл. Названия карточки не добавляй. ID бери только "{item_id}".

{ANSWER_SEMANTICS_RULES}{fallback_note}

Компактная схема (обязательные поля; при наличии данных можно добавить essence/triz_principles/resources/calculations/pros/cons/risks/limitations; steps — 2–5 кратких пунктов, rationale — до 12 слов, списки — не более 3 пунктов):
{{"id": "{item_id}", "steps": ["шаг 1"], "confirmed": [], "hypotheses": ["условная идея"], "data_gaps": ["нет данных"], "triz_principles": ["Посредник"], "preliminary_estimates": {{{preliminary_example}}}}}"""


def _normalized_prompt_text(value: Any) -> str:
    return " ".join(str(value or "").casefold().replace("ё", "е").split())


def _compact_feasibility_context_prompt(
    context: FeasibilityContext, *, level: int = 0
) -> dict[str, Any]:
    """Компактное представление реестра без потери обязательных данных.

    Повторяющиеся тексты заменяются ссылками на REQ/STEP и текст задачи;
    условия, противопоказания, шаги, ответы, правки и ID свидетельств остаются.
    """
    req_texts = {
        _normalized_prompt_text(req.text): req.id for req in context.requirements
    }
    step_texts = {
        _normalized_prompt_text(step.text): step.id for step in context.steps
    }
    evidence_payload: list[dict[str, Any]] = []
    for ev in context.evidence:
        entry: dict[str, Any] = {"id": ev.id, "source": ev.source.value}
        if ev.authoritative:
            entry["auth"] = True
        if ev.polarity.value != "neutral":
            entry["polarity"] = ev.polarity.value
        normalized = _normalized_prompt_text(ev.text)
        if ev.source is EvidenceSource.source_task:
            entry["ref"] = "task_text"
        elif ev.source is EvidenceSource.catalog_rule and normalized in req_texts:
            entry["requirement_id"] = req_texts[normalized]
            entry["ref"] = "requirement_text"
        elif ev.source in {
            EvidenceSource.catalog_step,
            EvidenceSource.application_step,
        } and normalized in step_texts:
            entry["step_id"] = step_texts[normalized]
            entry["ref"] = "step_text"
        elif ev.source is EvidenceSource.user_answer and level >= 1:
            entry["ref"] = "answers_and_edits"
            entry["text"] = "ответ пользователя (см. задачу/уточнения выше)"
        elif ev.source is EvidenceSource.user_edit and level >= 1:
            entry["ref"] = "answers_and_edits"
            entry["text"] = "правка пользователя (см. задачу выше)"
        elif ev.source is EvidenceSource.resource and ev.text in context.resources:
            entry["ref"] = f"resources[{context.resources.index(ev.text)}]"
        else:
            entry["text"] = ev.text
        evidence_payload.append(entry)
    return {
        "method_id": context.method_id,
        "requirements": [
            {
                "id": req.id,
                "text": req.text,
                "kind": req.kind.value,
                "origin": req.origin.value,
                "source_ref": req.source_ref,
            }
            for req in context.requirements
        ],
        "evidence": evidence_payload,
        "steps": [{"id": step.id, "text": step.text} for step in context.steps],
        "resources": list(context.resources),
    }


def _compact_analysis_brief(
    analysis: dict[str, Any], *, level: int = 0
) -> dict[str, Any]:
    brief: dict[str, Any] = {}
    for key in ("goal", "facts", "unknowns"):
        value = analysis.get(key)
        if value:
            brief[key] = value
    raw_card = analysis.get("task_card")
    if isinstance(raw_card, Mapping):
        for key in (
            "domain",
            "object",
            "technical_contradiction",
            "physical_contradiction",
            "ideal_result",
        ):
            value = raw_card.get(key)
            if value:
                brief[key] = value
    if level >= 1:
        brief.pop("facts", None)
        brief.pop("unknowns", None)
    return brief


def _compact_application_ref(
    application: Mapping[str, Any],
    context: FeasibilityContext,
    *,
    level: int = 0,
) -> dict[str, Any]:
    confirmed_ids: list[str] = []
    hypothesis_ids: list[str] = []
    data_gap_ids: list[str] = []
    for ev in context.evidence:
        if ev.source is EvidenceSource.application_assumption:
            if ev.ref.startswith("application:confirmed_"):
                confirmed_ids.append(ev.id)
            elif ev.ref.startswith("application:hypotheses_"):
                hypothesis_ids.append(ev.id)
        elif ev.source is EvidenceSource.application_data_gap:
            data_gap_ids.append(ev.id)
    payload: dict[str, Any] = {
        "id": context.method_id,
        "step_ids": [step.id for step in context.steps],
        "confirmed_ids": confirmed_ids,
        "hypothesis_ids": hypothesis_ids,
        "data_gap_ids": data_gap_ids,
    }
    if level == 0:
        essence = _clean_str(application.get("essence"))
        if essence:
            payload["essence"] = essence
        for field in ("limitations", "risks"):
            values = application.get(field)
            if isinstance(values, list) and values:
                payload[field] = [_clean_str(item) for item in values if _clean_str(item)]
    return payload


_RECHECK_SCORE_SCHEMA = '"preliminary_estimates": {' + ", ".join(
    f'"{key}": {{"value": null, "rationale": "..."}}' for key in ESTIMATE_CRITERIA
) + '}, '


def _critique_score_rules(rescore: bool) -> str:
    if not rescore:
        return "Не выдумывай числовые оценки, баллы, проценты, вероятности и уверенность."
    return (
        "Заново оцени этот же метод с учётом всех ответов пользователя и аудита. "
        "В preliminary_estimates обязательны все 8 критериев. Для каждого value от 0 до 1 "
        "и краткое обоснование rationale по фактам. Оцени соответствие цели и принципу "
        "по описанию решения. null допустим только для действительно неизвестного критерия. "
        "Чем выше goal, constraints, principle, feasibility, effectiveness, тем лучше. "
        "Для resources, complexity, risks оцени затраты, сложность и риск напрямую "
        "(1 — максимум). Не инвертируй их и не вычисляй итоговый балл."
    )


def build_local_critique_prompt(
    task_text: str,
    analysis: dict[str, Any],
    selected_card: dict[str, Any],
    selection: dict[str, Any],
    applications: dict[str, Any],
    item_id: str,
    *,
    feasibility_context: FeasibilityContext | None,
    selection_fallback: bool = False,
    rescore: bool = False,
    level: int = 0,
    retry: bool = False,
) -> str:
    """Компактная локальная критика одного ID без дублирования полей."""
    selection_items = [
        item
        for item in selection.get("selected", [])
        if isinstance(item, Mapping) and str(item.get("id", "")) == item_id
    ]
    selection_item = selection_items[0] if selection_items else {}
    app_items = [
        item
        for item in applications.get("applications", [])
        if isinstance(item, Mapping) and str(item.get("id", "")) == item_id
    ]
    application_item = app_items[0] if app_items else {}
    origin = str(selection_item.get("origin") or "")
    kind = str(selection_item.get("kind") or "")
    source = str(selection_item.get("source") or "")
    is_model_idea = origin == "model" or kind == "idea" or source == "Идея модели"
    if is_model_idea:
        card_ref = (
            f"Самостоятельная идея ID {item_id}: необходимые предпосылки и шаги — "
            "в проверке ограничений ниже; поля выбора/применения не дублируются."
        )
    else:
        card_ref = (
            f"Карточка каталога ID {item_id}: полные условия, противопоказания, шаги и "
            "проверки — в проверке ограничений ниже; текст карточки не дублируется."
        )
    analysis_brief = _compact_analysis_brief(analysis, level=level)
    app_ref: dict[str, Any] = {"id": item_id}
    if feasibility_context is not None:
        app_ref = _compact_application_ref(
            application_item, feasibility_context, level=level
        )
    audit_payload = (
        _prompt_json(
            [_compact_feasibility_context_prompt(feasibility_context, level=level)]
        )
        if feasibility_context is not None
        else "[]"
    )
    fallback_note = ""
    if selection_fallback:
        fallback_note = _selection_fallback_prompt_note(
            "Если карточка не подходит с учётом ответов, верни verdict not_applicable и/или укажи сработавшие противопоказания и неясные условия."
        )
    retry_note = (
        "Это компактный повтор после невалидного ответа: верни только исправленный JSON. /no_think"
        if retry
        else ""
    )
    semantics = (
        "Да — подтверждение условия пользователем; Нет — отрицание; пропуск — неизвестно."
        if level >= 1
        else ANSWER_SEMANTICS_RULES
    )
    return f"""Ты — критик-верификатор ТРИЗ-решений. Проверь только одно решение и его жёсткие ограничения. Верни только один JSON-объект без markdown. /no_think
{retry_note}
Задача, уточнения и правки пользователя (один раз):
{task_text}

Краткий разбор (без дублирования условий/ограничений/ресурсов):
{_prompt_json(analysis_brief)}

Проверяемое решение: {_prompt_json({"id": item_id, "origin": origin or "catalog", "kind": kind})}
{card_ref}
Применение (ссылки на STEP/EV из контекста ниже): {_prompt_json(app_ref)}

Проверка жёстких ограничений (JSON): полные требования, свидетельства/ID, шаги и ресурсы.
{audit_payload}

Формат: critique — 1–2 предложения, verification — 1–3 пункта, explanation — одна фраза, rationale — кратко без повторов.
Правила аудита:
- Проверь текст задачи целиком и не теряй основное ограничение, даже если модель или карточка его опустили.
- requirement_checks — ровно по одному на каждый requirement_id; status только met/unknown/violated; для met/violated нужны непустое explanation и реальные ID из evidence/steps; выдуманные ID не засчитываются. Запрет/противопоказание (kind=prohibition) нарушен, если шаг ему противоречит.
- step_checks — ровно по одному на каждый step_id; проверь каждый шаг на ограничения и запреты; status met/unknown/violated, explanation, реальные requirement_ids/evidence_ids.
- Модельные confirmed/hypotheses и текст карточки не факты пользователя. Неизвестные свойства, доступ, контакт, разрешения и ресурсы — unknown, а не met; met только по реальным свидетельствам пользователя/задачи/правок/ответов.
- Нарушение или отсутствие связи механизма с целью — not_applicable. При неизвестном условии укажи, какое свойство проверить, а не повторяй запрет. В rationale.ideal_result_closeness сравни с ИКР: какой вред исчезнет и что ещё нужно.
- rationale: какое противоречие разрешается, физический эффект/механизм, доступные/дополнительные ресурсы, новое противоречие, физическая реализуемость, близость к ИКР; без данных — пустая строка/список, не выдумывай.

Для каждого ID из списка ({item_id}) верни ровно один объект с точным id "{item_id}" без обёртки critiques:
- verdict: supported, conditional или not_applicable;
- conditions_met/conditions_unclear/contraindications_triggered — словами. Риск в каталоге не означает его наличие у пользователя. Только подтверждённое нарушение допускает not_applicable; без данных — conditional и conditions_unclear с вопросом, contraindications_triggered пустым;
- critique — краткая критика применимости, запретов и рисков; проверь confirmed; не считай неизвестные свойства/материал/доступ/контакт подтверждёнными (внешние электроды или датчики на поверхности не доказывают контакт с рабочей средой или доступ внутрь);
- verification — что измерить, как трактовать результат и когда вывод невозможен; без выдуманных порогов;
- feasibility — обязательный аудит по контексту выше (requirement_checks, step_checks, rationale);
- Если ответ пользователя «Нет» опровергает условие карточки, не считай его подтверждённым: верни not_applicable или укажи противопоказание/неясное условие; покажи влияние ответов.

{_critique_score_rules(rescore)} Названия карточки не добавляй. ID бери только "{item_id}".

{semantics}{fallback_note}

Схема ответа:
{{"id": "{item_id}", "verdict": "conditional", "conditions_met": [], "conditions_unclear": ["..."], "contraindications_triggered": [], "critique": "...", "verification": ["..."], {_RECHECK_SCORE_SCHEMA if rescore else ""}"feasibility": {{"requirement_checks": [{{"requirement_id": "REQ-001", "status": "met|unknown|violated", "explanation": "...", "evidence_ids": ["EV-001"], "step_ids": ["STEP-001"]}}], "step_checks": [{{"step_id": "STEP-001", "status": "met|unknown|violated", "explanation": "...", "requirement_ids": ["REQ-001"], "evidence_ids": []}}], "rationale": {{"contradiction_resolved": "...", "mechanism": "...", "resources": [], "additional_resources": [], "new_contradiction": "...", "physical_feasibility": "...", "ideal_result_closeness": "что достигается и что мешает ИКР"}}}}}}"""


def _feasibility_prompt_block(contexts: Sequence[FeasibilityContext]) -> str:
    if not contexts:
        return ""
    payload = _prompt_json([ctx.model_dump(mode="json") for ctx in contexts])
    return f"""
Проверка жёстких ограничений (JSON): для каждого ID даны requirements (REQ-…), evidence (EV-…), steps (STEP-…) и resources.
{payload}

Для каждого ID верни в объекте critique поле "feasibility" строго по схеме:
{{"requirement_checks": [{{"requirement_id": "REQ-001", "status": "met|unknown|violated", "explanation": "обоснование", "evidence_ids": ["EV-001"], "step_ids": ["STEP-001"]}}], "step_checks": [{{"step_id": "STEP-001", "status": "met|unknown|violated", "explanation": "обоснование", "requirement_ids": ["REQ-001"], "evidence_ids": []}}], "rationale": {{"contradiction_resolved": "...", "mechanism": "...", "resources": [], "additional_resources": [], "new_contradiction": "...", "physical_feasibility": "...", "ideal_result_closeness": "что уже достигается и что мешает ИКР"}}}}
Правила аудита:
- Проверь исходный текст задачи целиком отдельно и не теряй основное ограничение, даже если модель или карточка его опустили.
- requirement_checks: ровно по одному на каждый requirement_id из контекста; status только met/unknown/violated; для met/violated нужны непустое explanation и реальные ID из evidence/steps; несовпадающие и выдуманные ID не засчитываются. Запрет/противопоказание (kind=prohibition) нарушен, если шаг или действие ему противоречит.
- step_checks: ровно по одному на каждый step_id; проверь каждый шаг на ограничения и запреты; status met/unknown/violated, explanation, реальные requirement_ids/evidence_ids.
- Модельные confirmed/hypotheses и текст карточки не являются фактами пользователя. Неизвестные свойства, доступ, контакт, разрешения и ресурсы — unknown, а не met; подтверждать met можно только реальными свидетельствами пользователя/исходной задачи/правок/ответов.
- Нарушение или отсутствие связи механизма с целью — not_applicable. При неизвестном условии укажи, какое свойство решения проверить, а не повторяй запрет. В rationale.ideal_result_closeness сравни решение с ИКР: какой вред исчезнет и что ещё потребуется.
- rationale: какое противоречие разрешается, физический эффект или иной механизм, доступные/дополнительные ресурсы, новое противоречие, физическая реализуемость, близость к ИКР; если данных нет — пустая строка/список, не выдумывай данные.
"""


def build_critique_prompt(
    task_text: str,
    analysis: dict[str, Any],
    selected_cards: list[dict[str, Any]],
    selection: dict[str, Any],
    applications: dict[str, Any],
    *,
    selection_fallback: bool = False,
    rescore: bool = False,
    feasibility_contexts: Sequence[FeasibilityContext] | None = None,
) -> str:
    cards_text = _selected_cards_prompt_text(selected_cards)
    ids_text = ", ".join(card["id"] for card in selected_cards)
    fallback_note = ""
    if selection_fallback:
        fallback_note = _selection_fallback_prompt_note(
            "Если карточка не подходит с учётом ответов, верни verdict not_applicable и/или укажи сработавшие противопоказания и неясные условия."
        )
    audit_block = _feasibility_prompt_block(feasibility_contexts or [])
    return f"""Ты — критик-верификатор ТРИЗ-решений. Проверь применимость, противопоказания и жёсткие ограничения карточек. Верни только один JSON-объект без markdown. /no_think

Задача и уточнения:
{task_text}

Разбор задачи (JSON):
{_prompt_json(_compact_analysis_brief(analysis))}

Выбор (JSON):
{_prompt_json(selection)}

Выбранные карточки:
{cards_text}

Предложения к применению (JSON):
{_prompt_json(applications)}
{audit_block}
Формат: critique — 1–2 предложения, verification — 1–3 пункта, explanation — одна фраза, rationale — кратко без повторов.
Для каждого ID из списка ({ids_text}) верни:
- id — только ID из списка;
- verdict — supported (ключевые условия подтверждены фактами), conditional (не хватает данных или есть оговорки) или not_applicable (условия нарушены или есть явное противопоказание);
- conditions_met — условия карточки, подтверждённые фактами; conditions_unclear — условия, для которых не хватает данных; contraindications_triggered — сработавшие противопоказания или [];
- critique — краткая критика применимости и рисков; verification — что наблюдать и как подтвердить или опровергнуть идею;
- feasibility — обязательный аудит по контексту выше (requirement_checks, step_checks, rationale), если контекст для ID дан.

Проверь каждый пункт confirmed: если он не следует из условия и уточнений, отметь это в critique и conditions_unclear. Сверь шаги с противопоказаниями: если шаг требует неподтверждённых врезки, контакта с рабочей средой, ввода трассера, нагрева или доступа, укажи это в contraindications_triggered или conditions_unclear.
- Проверь, объясняет ли применение, как соблюдены запреты и ограничения задачи. Не считай неизвестные свойства среды/материала и контакт с рабочей средой подтверждёнными; внешние электроды или датчики на поверхности не доказывают контакт с рабочей средой или доступ внутрь. Если это не доказано, верни verdict conditional или not_applicable и укажи conditions_unclear/contraindications_triggered/риск в critique.
- Если ответ пользователя «Нет» опровергает условие карточки, не считай его подтверждённым: верни verdict not_applicable или укажи сработавшее противопоказание/неясное условие. Если ответ «Да» подтверждает условие, учитывай его как факт пользователя. В critique и conditions_* покажи влияние ответов.

{_critique_score_rules(rescore)} Не добавляй названия карточек.

{ANSWER_SEMANTICS_RULES}{fallback_note}

Схема ответа:
{{"critiques": [{{"id": "ID", "verdict": "conditional", "conditions_met": [], "conditions_unclear": ["..."], "contraindications_triggered": [], "critique": "...", "verification": ["..."], {_RECHECK_SCORE_SCHEMA if rescore else ""}"feasibility": {{"requirement_checks": [], "step_checks": [], "rationale": {{}}}}}}]}}"""


def build_critique_retry_prompt(
    task_text: str,
    analysis: dict[str, Any],
    selected_card: dict[str, Any],
    selection: dict[str, Any],
    applications: dict[str, Any],
    item_id: str,
    *,
    selection_fallback: bool = False,
    rescore: bool = False,
    feasibility_context: FeasibilityContext | None = None,
) -> str:
    """Компактный запрос критики только одного недостающего варианта."""
    cards_text = _selected_cards_prompt_text([selected_card])
    fallback_note = ""
    if selection_fallback:
        fallback_note = _selection_fallback_prompt_note(
            "Если карточка не подходит с учётом ответов, верни verdict not_applicable и/или укажи сработавшие противопоказания и неясные условия."
        )
    audit_block = _feasibility_prompt_block(
        [feasibility_context] if feasibility_context is not None else []
    )
    return f"""Ты — критик-верификатор ТРИЗ-решений. Проверь только одну карточку и одно применение. Верни только один JSON-объект без markdown. /no_think

Задача и уточнения:
{task_text}

Разбор задачи (JSON):
{_prompt_json(_compact_analysis_brief(analysis))}

Выбор только для текущего ID (JSON):
{_prompt_json(selection)}

Карточка:
{cards_text}

Предложение к применению только для текущего ID (JSON):
{_prompt_json(applications)}
{audit_block}
Для каждого ID из списка ({item_id}) верни ровно одну критику — один объект с точным id "{item_id}" без обёртки critiques:
- verdict: supported, conditional или not_applicable;
- conditions_met/conditions_unclear/contraindications_triggered: пиши словами. Если в каталоге описан риск, это не означает, что он есть у пользователя. Только подтверждённое нарушение допускает not_applicable. При отсутствии данных верни conditional и conditions_unclear с вопросом, оставь contraindications_triggered пустым;
- critique: краткая критика применимости, соблюдения запретов и рисков; проверь каждый confirmed и не считай неизвестные свойства/материал/доступ/контакт подтверждёнными (внешние электроды или датчики на поверхности не доказывают контакт с рабочей средой или доступ внутрь);
- verification: что измерить, как трактовать результат и когда вывод невозможен. Не выдумывай пороги;
- feasibility: обязательный аудит ограничений по контексту выше (requirement_checks, step_checks, rationale), если контекст дан;
- если ответ «Нет» опровергает условие, верни not_applicable или укажи противопоказание/неясное условие; покажи влияние ответов.

{_critique_score_rules(rescore)} Названия карточки не добавляй. ID бери только "{item_id}".

{ANSWER_SEMANTICS_RULES}{fallback_note}

Компактная схема:
{{"id": "{item_id}", "verdict": "conditional", "conditions_met": [], "conditions_unclear": ["..."], "contraindications_triggered": [], "critique": "...", "verification": ["..."], {_RECHECK_SCORE_SCHEMA if rescore else ""}"feasibility": {{"requirement_checks": [], "step_checks": [], "rationale": {{}}}}}}"""


def run_stage_json(
    *,
    stage: str,
    prompt: str,
    validator: Callable[[dict[str, Any]], dict[str, Any]],
    runner: RunnerProtocol,
    run_dir: Path,
    max_attempts: int = 2,
    attempt_validator: Callable[[dict[str, Any], int], dict[str, Any]] | None = None,
    attempt_prompt_builder: Callable[[int, str], str | None] | None = None,
    attempt_offset: int = 0,
    artifact_prefix: str = "",
) -> tuple[dict[str, Any], dict[str, Any]]:
    """Вызвать LLM, разобрать JSON и при ошибке формата повторить один раз."""
    validation_errors: list[str] = []
    last_error = ""
    prompt_tokens_total = 0
    for local_attempt in range(1, max_attempts + 1):
        attempt = local_attempt + attempt_offset
        current_prompt = prompt
        if local_attempt > 1:
            custom_prompt = (
                attempt_prompt_builder(attempt, last_error)
                if attempt_prompt_builder is not None
                else None
            )
            if custom_prompt is not None:
                current_prompt = custom_prompt
            else:
                current_prompt = (
                    prompt
                    + "\n\nПредыдущий ответ не прошёл проверку: "
                    + last_error
                    + "\nВерни только исправленный JSON-объект по схеме, без markdown и пояснений. /no_think"
                )
        _write_text(
            run_dir / "prompts" / f"{stage}{artifact_prefix}-attempt-{attempt}.txt",
            current_prompt,
        )
        started = time.monotonic()
        try:
            raw = runner(prompt=current_prompt, stage=stage, attempt=attempt)
        except PipelineCancelled:
            raise
        except LLMError as exc:
            raise StageError(
                stage,
                f"ошибка вызова LLM: {exc}",
                attempts=attempt,
                validation_errors=validation_errors,
            ) from exc
        prompt_tokens_total += int(getattr(runner, "last_prompt_tokens", 0) or 0)
        elapsed = round(time.monotonic() - started, 3)
        _write_text(
            run_dir / "raw" / f"{stage}{artifact_prefix}-attempt-{attempt}.txt", raw
        )
        try:
            data = extract_json_object(raw)
            validated = (
                attempt_validator(data, attempt)
                if attempt_validator is not None
                else validator(data)
            )
        except ValidationError as exc:
            last_error = str(exc)
            validation_errors.append(f"попытка {attempt}: {last_error}")
            if local_attempt >= max_attempts:
                raise StageError(
                    stage,
                    f"формат не прошёл проверку после {attempt} попыток: {last_error}",
                    attempts=attempt,
                    validation_errors=validation_errors,
                ) from exc
            continue
        meta = {
            "stage": stage,
            "attempts": attempt,
            "retries": attempt - 1,
            "elapsed_seconds": elapsed,
            "validation_errors": validation_errors,
            "prompt_tokens": prompt_tokens_total,
        }
        return validated, meta
    raise StageError(
        stage,
        "не удалось получить корректный ответ",
        attempts=max_attempts + attempt_offset,
        validation_errors=validation_errors,
    )


def _enrich_items(
    items: list[dict[str, Any]],
    cards_by_id: dict[str, dict[str, Any]],
    *,
    key: str,
) -> list[dict[str, Any]]:
    enriched: list[dict[str, Any]] = []
    for item in items:
        card = cards_by_id[item["id"]]
        enriched.append(
            {
                **item,
                "name": card["name"],
                "kind": card["kind"],
                "source": card["source"],
                "status": card["status"],
            }
        )
    return enriched


def run_analysis_stage(
    task_text: str,
    runner: RunnerProtocol,
    run_dir: Path,
) -> tuple[dict[str, Any], dict[str, Any]]:
    """Этап 1: разбор задачи моделью с валидацией JSON."""
    analysis, meta = run_stage_json(
        stage="analysis",
        prompt=build_analysis_prompt(task_text),
        validator=validate_analysis,
        runner=runner,
        run_dir=run_dir,
    )
    _write_json(run_dir / "stage-1-analysis.json", analysis)
    return analysis, meta


def retrieve_cards(
    task: str,
    analysis: dict[str, Any],
    *,
    cards: list[dict[str, Any]],
    cards_by_id: dict[str, dict[str, Any]],
    retrieval_mode: str,
    embedder: Any,
    cache_dir: Path,
    use_cache: bool,
    rrf_k: int,
    max_cards: int,
    run_dir: Path,
    allow_empty: bool = False,
) -> tuple[list[dict[str, Any]], dict[str, Any], dict[str, Any]]:
    """Этап 2: поиск по поисковым формулировкам и исходной задаче."""
    queries = [task, *analysis["search_queries"]]
    status = ""
    retrieval_full: dict[str, Any] | None = None
    if retrieval_mode in {"semantic", "hybrid"}:
        try:
            if embedder is None:
                embedder = triz_search.build_default_embedder(DEFAULT_MODEL_DIR)
            retrieval_full = triz_search.search_queries(
                queries,
                cards,
                retrieval_mode,
                embedder=embedder,
                cache_dir=Path(cache_dir),
                use_cache=use_cache,
                limit=None,
                rrf_k=rrf_k,
            )
        except (triz_search.SearchError, ValueError) as exc:
            status = (
                f"Семантический поиск недоступен ({exc}); выполнен лексический поиск "
                "без e5-эмбеддера."
            )
            retrieval_mode = "lexical"
    if retrieval_full is None:
        try:
            retrieval_full = triz_search.search_queries(
                queries,
                cards,
                retrieval_mode,
                embedder=None,
                cache_dir=Path(cache_dir),
                use_cache=use_cache,
                limit=None,
                rrf_k=rrf_k,
            )
        except (triz_search.SearchError, ValueError) as exc:
            if not allow_empty:
                raise PipelineError(f"Поиск не выполнен: {exc}") from exc
            status = f"Поиск недоступен ({exc}); анализ продолжается без контекста каталога."
            retrieval_full = {
                "queries": queries,
                "mode": "lexical",
                "meta": {"fallback": "no_context"},
                "results": [],
                "per_query": [],
                "rrf_k": rrf_k,
            }
    results = retrieval_full["results"]
    if not results and not allow_empty:
        raise PipelineError("Поиск не вернул ни одной карточки")
    issued_cards = [cards_by_id[item["id"]] for item in results[:max_cards]]
    issued_ids = [card["id"] for card in issued_cards]
    if not results and not status:
        status = "Поиск не дал релевантных карточек; решения формируются без контекста каталога."
    retrieval_public = {
        "queries": retrieval_full["queries"],
        "mode": retrieval_full["mode"],
        "meta": retrieval_full["meta"],
        "issued_ids": issued_ids,
        "top": results[: max(max_cards, 20)],
        "per_query": retrieval_full["per_query"],
        "rrf_k": retrieval_full["rrf_k"],
        "status": status,
    }
    _write_json(run_dir / STAGE_RETRIEVAL_FILE, retrieval_public)
    return issued_cards, retrieval_public, retrieval_full


def merge_repeated_retrieval_pool(
    issued_cards: list[dict[str, Any]],
    retrieval_public: dict[str, Any],
    *,
    prior_cards: list[dict[str, Any]],
    prior_retrieval_public: dict[str, Any],
    max_cards: int,
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Включить исходные проверенные карточки в повторный пул в пределах max_cards.

    Приоритет у исходных карточек, затем новые результаты поиска без дублей.
    ``issued_ids`` и ``top`` приводятся в соответствие пулу: каждая карточка пула
    имеет запись с её ID, типом и названием; для перенесённых карточек
    сохраняются реальные retrieval-метаданные из прежнего поиска (без выдуманных
    оценок), при их отсутствии — только позиция из прежнего issued_ids/пула.
    """
    if max_cards < 1:
        raise PipelineError("max_cards должен быть положительным")
    pool: list[dict[str, Any]] = []
    seen: set[str] = set()
    for card in [*prior_cards, *issued_cards]:
        card_id = str(card["id"])
        if card_id in seen:
            continue
        if len(pool) >= max_cards:
            break
        seen.add(card_id)
        pool.append(card)
    if not pool:
        raise PipelineError("Повторный пул карточек пуст")
    pool_ids = [str(card["id"]) for card in pool]

    def entries_by_id(public: dict[str, Any]) -> dict[str, dict[str, Any]]:
        entries: dict[str, dict[str, Any]] = {}
        top = public.get("top")
        if isinstance(top, list):
            for entry in top:
                if isinstance(entry, dict) and entry.get("id") is not None:
                    entries[str(entry["id"])] = entry
        return entries

    new_entries = entries_by_id(retrieval_public)
    prior_entries = entries_by_id(prior_retrieval_public)
    raw_prior_ids = prior_retrieval_public.get("issued_ids")
    prior_issued_ids = (
        [str(card_id) for card_id in raw_prior_ids]
        if isinstance(raw_prior_ids, list)
        else []
    )
    top: list[dict[str, Any]] = []
    for index, card in enumerate(pool, start=1):
        card_id = str(card["id"])
        source = new_entries.get(card_id) or prior_entries.get(card_id)
        if source is None:
            fallback_rank = (
                prior_issued_ids.index(card_id) + 1
                if card_id in prior_issued_ids
                else index
            )
            source = {
                "rank": fallback_rank,
                "id": card_id,
                "kind": card["kind"],
                "name": card["name"],
            }
        entry = dict(source)
        entry["id"] = card_id
        entry["kind"] = str(card["kind"])
        entry["name"] = str(card["name"])
        rank = entry.get("rank")
        if not isinstance(rank, int) or isinstance(rank, bool) or rank < 1:
            entry["rank"] = index
        top.append(entry)
    updated = dict(retrieval_public)
    updated["issued_ids"] = pool_ids
    updated["top"] = top
    return pool, updated


def build_idea_selection(
    ideas: list[dict[str, Any]],
    cards_by_id: dict[str, dict[str, Any]],
    *,
    reserved_ids: set[str] | None = None,
) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    """Собрать внутренние элементы/карточки идей с уникальными локальными ID."""
    idea_items: list[dict[str, Any]] = []
    idea_cards: list[dict[str, Any]] = []
    reserved = {str(card_id) for card_id in cards_by_id}
    if reserved_ids:
        reserved.update(str(card_id) for card_id in reserved_ids)
    next_idea = 1
    for idea in ideas:
        while f"IDEA-{next_idea:03d}" in reserved:
            next_idea += 1
        idea_id = f"IDEA-{next_idea:03d}"
        reserved.add(idea_id)
        next_idea += 1
        idea_items.append(
            {
                "id": idea_id,
                "origin": "model",
                "name": idea["name"],
                "kind": MODEL_IDEA_KIND,
                "source": MODEL_IDEA_SOURCE,
                "status": "model_idea",
                "reason": idea["reason"],
                "questions": [],
                "essence": idea["essence"],
                "steps": idea["steps"],
                "confirmed": idea["confirmed"],
                "hypotheses": idea["hypotheses"],
                "data_gaps": idea["data_gaps"],
                "resources": idea["resources"],
                "calculations": idea["calculations"],
                "pros": idea["pros"],
                "cons": idea["cons"],
                "risks": idea["risks"],
                "limitations": idea["limitations"],
                "verification": idea["verification"],
                "preliminary_estimates": idea["preliminary_estimates"],
            }
        )
        purpose = idea["essence"] or idea["reason"]
        idea_cards.append(
            {
                "id": idea_id,
                "kind": MODEL_IDEA_KIND,
                "name": idea["name"],
                "summary": purpose,
                "fields": [],
                "text": purpose,
                "source": MODEL_IDEA_SOURCE,
                "status": "model_idea",
                "record": {
                    "domain": "",
                    "purpose": purpose,
                    "conditions": idea["limitations"],
                    "contraindications": idea["risks"],
                    "steps": idea["steps"],
                    "check": idea["verification"],
                },
            }
        )
    return {"selected": idea_items}, idea_cards


def run_idea_recovery_stage(
    task_text: str,
    analysis: dict[str, Any],
    runner: RunnerProtocol,
    run_dir: Path,
    *,
    attempt: int = 3,
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Один ограниченный запрос одной независимой идеи по плоской схеме без selected."""
    validated, meta = run_stage_json(
        stage="selection",
        prompt=build_idea_recovery_prompt(task_text, analysis),
        validator=validate_idea_recovery,
        runner=runner,
        run_dir=run_dir,
        max_attempts=MAX_IDEA_RECOVERY_ATTEMPTS,
        attempt_offset=max(0, attempt - 1),
    )
    return validated["ideas"], meta


def run_selection_stage(
    effective_task: str,
    analysis: dict[str, Any],
    issued_cards: list[dict[str, Any]],
    cards_by_id: dict[str, dict[str, Any]],
    max_methods: int,
    runner: RunnerProtocol,
    run_dir: Path,
    *,
    answers_text: str | None = None,
    repeated: bool = False,
) -> tuple[dict[str, Any], dict[str, Any], list[dict[str, Any]]]:
    """Этап 3: выбор карточек по ID и/или независимых идей модели.

    Структура карточек и ID проверяются строго; эвристика качества вопросов
    только фильтрует непригодные формулировки, сохраняя все валидные методы.
    На первичном выборе при полном отсутствии пригодных вопросов делается один
    корректирующий повтор; при точном пустом первичном выборе второй запрос
    использует короткий целевой recovery prompt. На повторном выборе после
    ответов эвристика вопросов не блокирует выбор, fallback не затрагивается.
    """
    issued_ids = [card["id"] for card in issued_cards]
    allowed_ids = set(issued_ids)
    allow_empty_catalog = not issued_ids
    rejected_log: list[str] = []

    def validate_for_attempt(data: dict[str, Any], attempt: int) -> dict[str, Any]:
        working, rejected = validate_selection_working(
            data, allowed_ids, max_methods, allow_empty_catalog=allow_empty_catalog
        )
        rejected_log.extend(rejected)
        usable_total = sum(len(item["questions"]) for item in working["selected"])
        if not repeated and attempt == 1 and usable_total == 0 and not working.get("ideas"):
            details = "; ".join(rejected) or "вопросы отсутствуют"
            raise ValidationError(
                "questions: нет ни одного пригодного вопроса; нужен короткий закрытый "
                "вопрос об одном условии с ответом «Да»/«Нет»; исправь формулировки "
                f"вопросов ({details})"
            )
        return working

    def retry_prompt_builder(attempt: int, last_error: str) -> str | None:
        if repeated or attempt != 2:
            return None
        if last_error.strip() != EMPTY_SELECTION_ERROR:
            return None
        return build_selection_recovery_prompt(
            effective_task,
            analysis,
            issued_cards,
            max_methods,
            answers_text=answers_text,
        )

    try:
        selection_raw, meta = run_stage_json(
            stage="selection",
            prompt=build_selection_prompt(
                effective_task,
                analysis,
                issued_cards,
                max_methods,
                answers_text=answers_text,
                repeated=repeated,
            ),
            validator=lambda data: validate_selection_working(
                data, allowed_ids, max_methods, allow_empty_catalog=allow_empty_catalog
            )[0],
            attempt_validator=validate_for_attempt,
            attempt_prompt_builder=retry_prompt_builder,
            runner=runner,
            run_dir=run_dir,
            max_attempts=MAX_SELECTION_ATTEMPTS,
        )
    except StageError as exc:
        if not repeated and is_empty_selection_failure(exc):
            raise StageError(
                "selection",
                NO_SOLUTIONS_MESSAGE,
                attempts=exc.attempts,
                validation_errors=exc.validation_errors,
            ) from exc
        raise
    if rejected_log:
        meta = {**meta, "filtered_questions": rejected_log}
    catalog_items = _enrich_items(selection_raw["selected"], cards_by_id, key="selected")
    idea_selection, idea_cards = build_idea_selection(
        selection_raw.get("ideas", []), cards_by_id
    )
    idea_items = idea_selection["selected"]
    items = [*catalog_items, *idea_items]
    selected_cards = [
        *(cards_by_id[item["id"]] for item in catalog_items),
        *idea_cards,
    ]
    # Модель может вернуть полный набор карточек и ещё несколько идей.
    # Применение и аудит должны видеть один и тот же ограниченный список.
    if len(items) > max_methods or isinstance(runner, LlamaCliRunner):
        lookup = {str(card["id"]): card for card in selected_cards}
        keep = unique_solution_indices(items, lookup)[:max_methods]
        items = [items[i] for i in keep]
        selected_cards = [selected_cards[i] for i in keep]
    selection = {"selected": items}
    _write_json(run_dir / "stage-3-selection.json", selection)
    return selection, meta, selected_cards

def _chunk_ids(ids: list[str], size: int) -> list[list[str]]:
    step = max(1, int(size))
    return [ids[index : index + step] for index in range(0, len(ids), step)]


def _filter_selection(selection: dict[str, Any], ids: list[str]) -> dict[str, Any]:
    allowed = {str(item_id) for item_id in ids}
    return {
        **selection,
        "selected": [
            item
            for item in selection.get("selected", [])
            if str(item.get("id", "")) in allowed
        ],
    }


def _filter_applications(applications: dict[str, Any], ids: list[str]) -> dict[str, Any]:
    allowed = {str(item_id) for item_id in ids}
    return {
        **applications,
        "applications": [
            item
            for item in applications.get("applications", [])
            if str(item.get("id", "")) in allowed
        ],
    }


def _run_stage_attempt(
    *,
    stage: str,
    prompt: str,
    runner: RunnerProtocol,
    run_dir: Path,
    artifact_prefix: str,
    attempt: int,
) -> tuple[str, float]:
    """Один вызов LLM с отдельным путём промпта/ответа для группы или повтора."""
    _write_text(
        run_dir / "prompts" / f"{stage}-{artifact_prefix}-attempt-{attempt}.txt",
        prompt,
    )
    started = time.monotonic()
    try:
        raw = runner(prompt=prompt, stage=stage, attempt=attempt)
    except PipelineCancelled:
        raise
    except LLMError as exc:
        raise StageError(
            stage,
            f"ошибка вызова LLM: {exc}",
            attempts=attempt,
        ) from exc
    elapsed = round(time.monotonic() - started, 3)
    _write_text(
        run_dir / "raw" / f"{stage}-{artifact_prefix}-attempt-{attempt}.txt",
        raw,
    )
    return raw, elapsed


def _run_batched_stage(
    *,
    stage: str,
    selected_ids: list[str],
    runner: RunnerProtocol,
    run_dir: Path,
    batch_size: int,
    allow_partial: bool,
    missing_label: str,
    progress_callback: Callable[[dict[str, Any]], None] | None,
    build_batch_prompt: Callable[[list[str]], str],
    build_retry_prompt: Callable[[str], str],
    normalizer: Callable[[dict[str, Any], list[str]], dict[str, Any]],
    parse_partial: Callable[
        [dict[str, Any], list[str]], tuple[dict[str, dict[str, Any]], list[str]]
    ],
    validate_single: Callable[[dict[str, Any], list[str]], dict[str, Any]],
    raw_list_key: str | None = None,
    on_item_accepted: Callable[[str, dict[str, Any] | None], None] | None = None,
) -> tuple[dict[str, dict[str, Any]], dict[str, Any]]:
    """Пакетно выполнить стадию: группы до 2 ID и один одиночный повтор на ID."""
    accepted: dict[str, dict[str, Any]] = {}
    errors: list[str] = []
    groups = _chunk_ids(selected_ids, batch_size)
    total_groups = len(groups)
    total_attempts = 0
    elapsed_total = 0.0
    max_item_attempts = 0
    batches = 0
    prompt_tokens_total = 0
    index = 0

    def emit(event: dict[str, Any]) -> None:
        if progress_callback is not None:
            progress_callback(event)

    while index < len(groups):
        group_ids = groups[index]
        group_index = index + 1
        total_groups = len(groups)
        emit(
            {
                "stage": stage,
                "phase": "start",
                "group": group_index,
                "groups": total_groups,
                "items": len(group_ids),
            }
        )
        group_started = time.monotonic()
        try:
            initial_prompt = build_batch_prompt(group_ids)
            raw, elapsed = _run_stage_attempt(
                stage=stage,
                prompt=initial_prompt,
                runner=runner,
                run_dir=run_dir,
                artifact_prefix=f"group-{group_index}",
                attempt=1,
            )
        except ContextOverflowError:
            if len(group_ids) > 1:
                groups[index : index + 1] = [[item_id] for item_id in group_ids]
                continue
            # Один ID не поместился в обычном промпте — пробуем компактную схему.
            raw, elapsed = _run_stage_attempt(
                stage=stage,
                prompt=build_retry_prompt(group_ids[0]),
                runner=runner,
                run_dir=run_dir,
                artifact_prefix=f"group-{group_index}-compact",
                attempt=1,
            )
        except StageError as exc:
            if (
                allow_partial and (accepted or group_index < total_groups)
                and isinstance(exc.__cause__, LLMTimeout)
            ):
                errors.append(str(exc))
                elapsed_total += time.monotonic() - group_started
                total_attempts += 1
                batches += 1
                index += 1
                continue
            # Облачный лимит вывода: уменьшаем пакет до одного ID и повторяем,
            # не поднимая лимит выше заданного пользователем.
            if len(group_ids) > 1 and "ответ обрезан по лимиту токенов" in str(exc):
                groups[index : index + 1] = [[item_id] for item_id in group_ids]
                continue
            raise
        batches += 1
        total_attempts += 1
        elapsed_total += elapsed
        prompt_tokens_total += int(getattr(runner, "last_prompt_tokens", 0) or 0)
        max_item_attempts = max(max_item_attempts, 1)
        accepted_group: dict[str, dict[str, Any]] = {}
        group_errors: list[str] = []
        parsed_data: dict[str, Any] | None = None
        try:
            data = _stage_object(raw, stage)
        except ValidationError as exc:
            group_errors.append(f"группа {group_index}: {exc}")
        else:
            parsed_data = data
            accepted_group, parse_errors = parse_partial(data, group_ids)
            group_errors.extend(f"группа {group_index}: {error}" for error in parse_errors)
        errors.extend(group_errors)
        for item_id in group_ids:
            if item_id in accepted_group:
                accepted[item_id] = accepted_group[item_id]
                if on_item_accepted is not None:
                    raw_item = (
                        _extract_raw_item(
                            parsed_data,
                            list_key=raw_list_key,
                            normalizer=normalizer,
                            expected_ids=group_ids,
                            item_id=item_id,
                        )
                        if parsed_data is not None and raw_list_key is not None
                        else None
                    )
                    on_item_accepted(item_id, raw_item)
        missing = [item_id for item_id in group_ids if item_id not in accepted_group]
        for retry_index, item_id in enumerate(missing, start=1):
            emit(
                {
                    "stage": stage,
                    "phase": "retry",
                    "group": group_index,
                    "groups": total_groups,
                    "items": len(group_ids),
                    "retry": retry_index,
                    "retries": len(missing),
                }
            )
            retry_started = time.monotonic()
            try:
                raw_retry, retry_elapsed = _run_stage_attempt(
                    stage=stage,
                    prompt=build_retry_prompt(item_id),
                    runner=runner,
                    run_dir=run_dir,
                    artifact_prefix=f"group-{group_index}-item-{retry_index}",
                    attempt=MAX_ITEM_ATTEMPTS,
                )
            except StageError as exc:
                if not (allow_partial and accepted and isinstance(exc.__cause__, LLMTimeout)):
                    raise
                errors.append(str(exc))
                elapsed_total += time.monotonic() - retry_started
                total_attempts += 1
                max_item_attempts = MAX_ITEM_ATTEMPTS
                break
            total_attempts += 1
            elapsed_total += retry_elapsed
            prompt_tokens_total += int(getattr(runner, "last_prompt_tokens", 0) or 0)
            max_item_attempts = max(max_item_attempts, MAX_ITEM_ATTEMPTS)
            try:
                retry_data = _stage_object(raw_retry, stage)
                normalized = normalizer(retry_data, [item_id])
                parsed_item = validate_single(normalized, [item_id])
            except ValidationError as exc:
                errors.append(f"группа {group_index}, одиночный повтор: {exc}")
            else:
                accepted[item_id] = parsed_item
                if on_item_accepted is not None:
                    raw_item = (
                        _extract_raw_item(
                            retry_data,
                            list_key=raw_list_key,
                            normalizer=normalizer,
                            expected_ids=[item_id],
                            item_id=item_id,
                        )
                        if raw_list_key is not None
                        else None
                    )
                    on_item_accepted(item_id, raw_item)
        group_passed = sum(1 for item_id in group_ids if item_id in accepted)
        emit(
            {
                "stage": stage,
                "phase": "done",
                "group": group_index,
                "groups": total_groups,
                "items": len(group_ids),
                "passed": group_passed,
            }
        )
        index += 1

    failed = [item_id for item_id in selected_ids if item_id not in accepted]
    if failed and not allow_partial:
        missing_error = missing_label + ", ".join(failed)
        detail = "; ".join(errors[:20])
        message = (
            f"формат не прошёл проверку после {max_item_attempts or 1} попыток: "
            f"{missing_error}"
        )
        if detail:
            message += f"; {detail}"
        raise StageError(
            stage,
            message,
            attempts=max_item_attempts or 1,
            validation_errors=[*errors, missing_error],
        )
    meta = {
        "stage": stage,
        "attempts": max_item_attempts or 1,
        "retries": max(0, (max_item_attempts or 1) - 1),
        "elapsed_seconds": round(elapsed_total, 3),
        "validation_errors": errors,
        "total_attempts": total_attempts,
        "batches": batches,
        "items_total": len(selected_ids),
        "items_passed": len(accepted),
        "failed_ids": failed,
        "prompt_tokens": prompt_tokens_total,
    }
    return accepted, meta


def run_application_stage(
    effective_task: str,
    analysis: dict[str, Any],
    selected_cards: list[dict[str, Any]],
    selection: dict[str, Any],
    cards_by_id: dict[str, dict[str, Any]],
    runner: RunnerProtocol,
    run_dir: Path,
    *,
    selection_fallback: bool = False,
    allow_partial: bool = False,
    progress_callback: Callable[[dict[str, Any]], None] | None = None,
) -> tuple[dict[str, Any], dict[str, Any]]:
    """Этап 4: применение выбранных карточек мини-пакетами по 2 решения."""
    selected_ids = [str(item["id"]) for item in selection["selected"]]
    card_lookup = {str(card["id"]): card for card in selected_cards}
    enrich_lookup = {str(card_id): card for card_id, card in cards_by_id.items()}
    for card_id, card in card_lookup.items():
        enrich_lookup.setdefault(card_id, card)

    def build_batch(group_ids: list[str]) -> str:
        group_cards = [card_lookup[item_id] for item_id in group_ids]
        return build_application_prompt(
            effective_task,
            analysis,
            group_cards,
            _filter_selection(selection, group_ids),
            selection_fallback=selection_fallback,
        )

    def build_retry(item_id: str) -> str:
        return build_application_retry_prompt(
            effective_task,
            analysis,
            card_lookup[item_id],
            _filter_selection(selection, [item_id]),
            item_id,
            selection_fallback=selection_fallback,
        )

    def validate_single(data: dict[str, Any], ids: list[str]) -> dict[str, Any]:
        validated = validate_applications(data, ids)
        items: list[dict[str, Any]] = validated["applications"]
        return items[0]

    accepted, meta = _run_batched_stage(
        stage="application",
        selected_ids=selected_ids,
        runner=runner,
        run_dir=run_dir,
        batch_size=APPLICATION_BATCH_SIZE,
        allow_partial=allow_partial,
        missing_label="applications: нет применения для ID ",
        progress_callback=progress_callback,
        build_batch_prompt=build_batch,
        build_retry_prompt=build_retry,
        normalizer=normalize_application_payload,
        parse_partial=parse_applications_partial,
        validate_single=validate_single,
    )
    ordered = [
        {"id": item_id, **accepted[item_id]}
        for item_id in selected_ids
        if item_id in accepted
    ]
    applications = {
        "applications": _enrich_items(ordered, enrich_lookup, key="applications")
        if ordered
        else []
    }
    if ordered:
        _write_json(run_dir / "stage-4-application.json", applications)
    return applications, meta


def _build_feasibility_contexts(
    *,
    effective_task: str,
    analysis: dict[str, Any],
    selection: dict[str, Any],
    applications: dict[str, Any],
    cards_by_id: dict[str, dict[str, Any]],
    original_task: str | None,
    task_card: Mapping[str, Any] | None,
    edits: Mapping[str, Any] | None,
    answers: Sequence[tuple[str, str]] | None,
    answers_text: str | None,
) -> dict[str, FeasibilityContext]:
    task_text = _clean_str(original_task) or effective_task
    raw_card = task_card if isinstance(task_card, Mapping) else analysis.get("task_card")
    card_data = raw_card if isinstance(raw_card, Mapping) else {}
    edits_data = edits if isinstance(edits, Mapping) else {}
    selection_items = {
        str(item.get("id", "")): item
        for item in selection.get("selected", [])
        if isinstance(item, Mapping)
    }
    application_items = {
        str(item.get("id", "")): item
        for item in applications.get("applications", [])
        if isinstance(item, Mapping)
    }
    contexts: dict[str, FeasibilityContext] = {}
    for item_id, item in selection_items.items():
        application = application_items.get(item_id)
        if not item_id or application is None:
            continue
        contexts[item_id] = build_feasibility_context(
            method_id=item_id,
            selection_item=item,
            application=application,
            catalog_card=cards_by_id.get(item_id),
            task_text=task_text,
            task_card=card_data,
            edits=edits_data,
            answer_pairs=tuple(answers or ()),
            answers_text=_clean_str(answers_text),
        )
    return contexts


def _pending_method_questions(audit: Mapping[str, Any]) -> list[str]:
    """Уточнять только неизвестные условия самого метода из последнего аудита."""
    questions = []
    for check in audit.get("requirements", []):
        if check["status"] != "unknown" or check["origin"] not in {
            "catalog_condition", "catalog_contraindication", "model_prerequisite",
        }:
            continue
        text = check["text"].rstrip(" .?")
        actions = re.fullmatch(
            r"Есть возможность (\w+ть .+?) и (\w+ть .+)", text, re.IGNORECASE
        )
        if actions:
            questions.extend(f"Есть ли возможность {action}?" for action in actions.groups())
        else:
            questions.append(text + "?")
    for step in audit.get("steps", []):
        if step["status"] == "unknown":
            action = step["text"].rstrip(" .?")
            questions.append(f"Выполним ли шаг «{action}» в ваших условиях?")
    questions.extend([
        "Доступны ли ресурсы для выполнения этого метода?",
        "Можно ли независимо проверить результат этого метода?",
        "Возможна ли пробная проверка метода на объекте?",
        "Можно ли провести проверку в штатном режиме работы объекта?",
    ])
    return questions


def run_critique_stage(
    effective_task: str,
    analysis: dict[str, Any],
    selected_cards: list[dict[str, Any]],
    selection: dict[str, Any],
    applications: dict[str, Any],
    cards_by_id: dict[str, dict[str, Any]],
    runner: RunnerProtocol,
    run_dir: Path,
    *,
    selection_fallback: bool = False,
    rescore: bool = False,
    allow_partial: bool = False,
    progress_callback: Callable[[dict[str, Any]], None] | None = None,
    original_task: str | None = None,
    task_card: Mapping[str, Any] | None = None,
    edits: Mapping[str, Any] | None = None,
    answers: Sequence[tuple[str, str]] | None = None,
    answers_text: str | None = None,
) -> tuple[dict[str, Any], dict[str, Any]]:
    """Этап 5: критика и аудит ограничений по прошедшим применение решениям."""
    selected_ids = [str(item["id"]) for item in selection["selected"]]
    card_lookup = {str(card["id"]): card for card in selected_cards}
    enrich_lookup = {str(card_id): card for card_id, card in cards_by_id.items()}
    for card_id, card in card_lookup.items():
        enrich_lookup.setdefault(card_id, card)
    contexts = _build_feasibility_contexts(
        effective_task=effective_task,
        analysis=analysis,
        selection=selection,
        applications=applications,
        cards_by_id=cards_by_id,
        original_task=original_task,
        task_card=task_card,
        edits=edits,
        answers=answers,
        answers_text=answers_text,
    )
    raw_audits: dict[str, Any] = {}

    def on_item_accepted(item_id: str, raw_item: dict[str, Any] | None) -> None:
        if isinstance(raw_item, dict):
            if "feasibility" in raw_item:
                raw_audits[item_id] = raw_item.get("feasibility")
            elif "audit" in raw_item:
                raw_audits[item_id] = raw_item.get("audit")
            else:
                raw_audits[item_id] = None
        else:
            raw_audits[item_id] = None

    local_compact = bool(getattr(runner, "local_context_limited", False))
    critique_batch_size = 1 if local_compact else CRITIQUE_BATCH_SIZE

    # Если применение не дало ни одного числа, запросить оценки при аудите.
    unscored = {
        item["id"] for item in applications["applications"]
        if not any(
            estimate.get("value") is not None
            for estimate in (item.get("preliminary_estimates") or {}).values()
        )
    }

    def local_prompt(item_id: str, *, retry: bool) -> str:
        levels = [1] if retry else [0, 1]
        preflight = getattr(runner, "preflight_prompt", None)
        last_decision: BudgetDecision | None = None
        last_overflow: Exception | None = None
        prompt = ""
        for level in levels:
            prompt = build_local_critique_prompt(
                effective_task,
                analysis,
                card_lookup[item_id],
                _filter_selection(selection, [item_id]),
                _filter_applications(applications, [item_id]),
                item_id,
                feasibility_context=contexts.get(item_id),
                selection_fallback=selection_fallback,
                rescore=rescore or item_id in unscored,
                level=level,
                retry=retry,
            )
            if not callable(preflight):
                return prompt
            try:
                decision = preflight(prompt, "critique")
            except (ContextOverflowError, _BudgetContextOverflowError) as exc:
                last_overflow = exc
                continue
            if getattr(decision, "fits", True):
                return prompt
            last_decision = decision
            last_overflow = None
        if last_overflow is not None:
            raise last_overflow
        if last_decision is not None:
            raise ContextOverflowError(
                format_overflow_message(last_decision),
                stage="critique",
                prompt_tokens=last_decision.prompt_tokens,
                output_tokens=last_decision.output_tokens,
                template_reserve=last_decision.template_reserve,
                context_size=last_decision.context_size,
                tokenizer_used=last_decision.tokenizer_used,
                tokenizer_status=last_decision.tokenizer_status,
            )
        return prompt

    def build_batch(group_ids: list[str]) -> str:
        if local_compact:
            return local_prompt(group_ids[0], retry=False)
        group_cards = [card_lookup[item_id] for item_id in group_ids]
        group_contexts = [
            contexts[item_id] for item_id in group_ids if item_id in contexts
        ]
        return build_critique_prompt(
            effective_task,
            analysis,
            group_cards,
            _filter_selection(selection, group_ids),
            _filter_applications(applications, group_ids),
            selection_fallback=selection_fallback,
            rescore=rescore or not unscored.isdisjoint(group_ids),
            feasibility_contexts=group_contexts,
        )

    def build_retry(item_id: str) -> str:
        if local_compact:
            return local_prompt(item_id, retry=True)
        return build_critique_retry_prompt(
            effective_task,
            analysis,
            card_lookup[item_id],
            _filter_selection(selection, [item_id]),
            _filter_applications(applications, [item_id]),
            item_id,
            selection_fallback=selection_fallback,
            rescore=rescore or item_id in unscored,
            feasibility_context=contexts.get(item_id),
        )

    def validate_single(data: dict[str, Any], ids: list[str]) -> dict[str, Any]:
        validated = validate_critiques(data, ids, rescore=rescore)
        items: list[dict[str, Any]] = validated["critiques"]
        return items[0]

    accepted, meta = _run_batched_stage(
        stage="critique",
        selected_ids=selected_ids,
        runner=runner,
        run_dir=run_dir,
        batch_size=critique_batch_size,
        allow_partial=allow_partial,
        missing_label="critiques: нет критики для ID ",
        progress_callback=progress_callback,
        build_batch_prompt=build_batch,
        build_retry_prompt=build_retry,
        normalizer=normalize_critique_payload,
        parse_partial=partial(parse_critiques_partial, rescore=rescore),
        validate_single=validate_single,
        raw_list_key="critiques",
        on_item_accepted=on_item_accepted,
    )
    ordered: list[dict[str, Any]] = []
    for item_id in selected_ids:
        if item_id not in accepted:
            continue
        fields = accepted[item_id]
        audit_data: dict[str, Any] | None = None
        context = contexts.get(item_id)
        if context is not None:
            audit = resolve_feasibility_audit(
                context,
                raw_audits.get(item_id),
                verdict=str(fields.get("verdict") or "conditional"),
                conditions_unclear=list(fields.get("conditions_unclear") or []),
                contraindications=list(fields.get("contraindications_triggered") or []),
                critique_text=str(fields.get("critique") or ""),
            )
            if audit.status.value == "conditional" and (
                fields["verdict"] == "not_applicable" or fields.get("contraindications_triggered")
            ):
                # Итоговая карточка и рейтинг не должны повторно отклонить
                # вариант на основании необоснованного ответа критика.
                fields = {
                    **fields,
                    "verdict": "conditional",
                    "contraindications_triggered": [],
                    "critique": audit.main_reason,
                }
            audit_data = audit.model_dump(mode="json")
        ordered.append({"id": item_id, **fields, "feasibility": audit_data})
    critiques = {
        "critiques": _enrich_items(ordered, enrich_lookup, key="critiques")
        if ordered
        else []
    }
    if ordered:
        _write_json(run_dir / "stage-5-critique.json", critiques)
    return critiques, meta


def _bullets(values: list[str]) -> list[str]:
    if not values:
        return ["- —"]
    return [f"- {value}" for value in values]


def render_report(
    *,
    task_text: str,
    answers_text: str | None,
    analysis: dict[str, Any],
    retrieval: dict[str, Any],
    selection: dict[str, Any],
    applications: dict[str, Any],
    critiques: dict[str, Any],
    meta: dict[str, Any],
) -> str:
    lines: list[str] = [
        "# Локальный RAG-пилот TRIZ DSS: отчёт",
        "",
        f"- Режим поиска: `{meta.get('retrieval_mode')}`",
        f"- Карточек выдано модели: {len(retrieval.get('issued_ids', []))}",
        f"- Выбрано карточек: {len(selection['selected'])}",
        f"- Офлайн: {meta.get('offline')}",
        "",
        "## Задача",
        "",
        task_text.strip(),
        "",
    ]
    if answers_text:
        lines.extend(["## Уточнения пользователя", "", answers_text.strip(), ""])
    lines.extend(
        [
            "## 1. Разбор задачи",
            "",
            f"**Цель:** {analysis['goal']}",
            "",
            "**Факты из условия:**",
            *_bullets(analysis["facts"]),
            "",
            "**Неизвестно:**",
            *_bullets(analysis["unknowns"]),
            "",
            "**Поисковые формулировки:**",
            *_bullets(analysis["search_queries"]),
            "",
            "## 2. Поиск по карточкам",
            "",
            f"Запросы: {'; '.join(retrieval['queries'])}",
            "",
            "| Место | ID | Тип | Название | Оценка | Лекс. ранг | Сем. ранг |",
            "| ---: | --- | --- | --- | ---: | ---: | ---: |",
        ]
    )
    for item in retrieval.get("top", []):
        kind = triz_catalog.KIND_LABELS.get(item["kind"], item["kind"])
        lexical_rank = item.get("lexical_rank")
        semantic_rank = item.get("semantic_rank")
        lines.append(
            f"| {item['rank']} | {item['id']} | {kind} | {item['name']} | "
            f"{item['score']} | {lexical_rank if lexical_rank is not None else '—'} | "
            f"{semantic_rank if semantic_rank is not None else '—'} |"
        )
    lines.extend(["", "## 3. Выбранные методы и обоснование", ""])
    for item in selection["selected"]:
        kind = triz_catalog.KIND_LABELS.get(item["kind"], item["kind"])
        lines.extend(
            [
                f"### {item['id']} — {item['name']}",
                "",
                f"- Тип: {kind}; статус: {item['status']}; источник: `{item['source']}`",
                f"- Обоснование: {item['reason']}",
                "- Вопросы:",
                *[f"  - {question}" for question in item["questions"]],
                "",
            ]
        )
    lines.extend(["## 4. Применение по шагам и гипотезы", ""])
    for item in applications["applications"]:
        lines.extend(
            [
                f"### {item['id']} — {item['name']}",
                "",
                "**Шаги применения:**",
                *_bullets(item["steps"]),
                "",
                "**Подтверждено фактами задачи:**",
                *_bullets(item["confirmed"]),
                "",
                "**Гипотезы (не подтверждено, требует проверки):**",
                *_bullets(item["hypotheses"]),
                "",
                "**Нехватка данных:**",
                *_bullets(item["data_gaps"]),
                "",
            ]
        )
    verdict_labels = {
        "supported": "supported (условия подтверждены)",
        "conditional": "conditional (условно, нужны данные/проверка)",
        "not_applicable": "not_applicable (неприменимо)",
    }
    lines.extend(["## 5. Критика и проверка условий", ""])
    for item in critiques["critiques"]:
        lines.extend(
            [
                f"### {item['id']} — {item['name']}",
                "",
                f"- Вердикт: {verdict_labels.get(item['verdict'], item['verdict'])}",
                "- Условия выполнены:",
                *[f"  {line}" for line in _bullets(item["conditions_met"])],
                "- Условия неясны:",
                *[f"  {line}" for line in _bullets(item["conditions_unclear"])],
                "- Сработавшие противопоказания:",
                *[f"  {line}" for line in _bullets(item["contraindications_triggered"])],
                f"- Критика: {item['critique']}",
                "- Проверка:",
                *[f"  {line}" for line in _bullets(item["verification"])],
                "",
            ]
        )
    lines.extend(
        [
            "## 6. Ограничения",
            "",
            ("- Это локальный экспериментальный пилот вне TRIZ DSS; результат не является "
            "готовым инженерным решением и требует экспертной проверки."),
            ("- Карточки и результаты поиска — кандидаты, а не подтверждение применимости; "
            "названия карточек подставлены программой по ID из выданных карточек."),
            ("- Числовые оценки, вероятности и баллы не запрашивались; неподтверждённые идеи "
            "вынесены в раздел гипотез отдельно от фактов."),
            ("- Модель — исходная Qwen3-8B-Q4_K_M без LoRA-адаптера; llama-cli запускается "
            "локально без серверов, но в одноразовом режиме `-st` использует внутреннюю "
            "loopback-точку, закрываемую при выходе."),
            "",
        ]
    )
    return "\n".join(lines)


def _timestamp_run_id() -> str:
    return datetime.now().strftime("%Y%m%d-%H%M%S")


def _prepare_run_dir(runs_dir: Path, run_id: str | None) -> Path:
    runs_dir.mkdir(parents=True, exist_ok=True)
    if run_id:
        path = runs_dir / run_id
        path.mkdir(parents=True, exist_ok=True)
        return path
    base = _timestamp_run_id()
    candidate = runs_dir / base
    suffix = 1
    while candidate.exists():
        suffix += 1
        candidate = runs_dir / f"{base}-{suffix}"
    candidate.mkdir(parents=True)
    return candidate


def run_pipeline(
    task: str,
    *,
    answers_text: str | None = None,
    retrieval_mode: str = "hybrid",
    max_cards: int = 10,
    max_methods: int = 4,
    runner: RunnerProtocol | None = None,
    embedder: Any = None,
    cards: list[dict[str, Any]] | None = None,
    cache_dir: Path = DEFAULT_CACHE_DIR,
    use_cache: bool = True,
    runs_dir: Path = DEFAULT_RUNS_DIR,
    run_id: str | None = None,
    offline: bool = True,
    rrf_k: int = triz_search.RRF_K,
    llama_meta: dict[str, Any] | None = None,
) -> dict[str, Any]:
    task = task.strip()
    if not task:
        raise PipelineError("Текст задачи пуст")
    if retrieval_mode not in triz_search.SUPPORTED_MODES:
        raise PipelineError(f"Неизвестный режим поиска: {retrieval_mode}")
    if max_cards < 1 or max_methods < 1:
        raise PipelineError("max_cards и max_methods должны быть положительными")
    if runner is None:
        runner = LlamaCliRunner()
    answers = answers_text.strip() if answers_text and answers_text.strip() else None
    effective_task = task
    if answers:
        effective_task = f"{task}\n\nУточнения пользователя:\n{answers}"

    run_dir = _prepare_run_dir(Path(runs_dir), run_id)
    if hasattr(runner, "work_root"):
        runner.work_root = run_dir
    _write_text(run_dir / "task.txt", effective_task + "\n")
    if answers:
        _write_text(run_dir / "answers.txt", answers + "\n")
    started_at = datetime.now().isoformat(timespec="seconds")
    started_monotonic = time.monotonic()
    stage_meta: dict[str, Any] = {}
    metrics: dict[str, Any] = {
        "run_id": run_dir.name,
        "started_at": started_at,
        "offline": bool(offline),
        "retrieval_mode": retrieval_mode,
        "max_cards": max_cards,
        "max_methods": max_methods,
        "task_file": str(run_dir / "task.txt"),
        "task_sha256": _sha256_text(effective_task),
        "answers_file": str(run_dir / "answers.txt") if answers else None,
        "stages": stage_meta,
        "error": None,
    }
    if llama_meta:
        metrics["llama"] = llama_meta
    try:
        cards = cards if cards is not None else triz_catalog.build_cards()
        cards_by_id = triz_catalog.cards_by_id(cards)

        # Этап 1: разбор задачи.
        analysis, stage_meta["analysis"] = run_analysis_stage(effective_task, runner, run_dir)

        # Этап 2: поиск по сформулированным запросам и исходной задаче.
        issued_cards, retrieval_public, retrieval_full = retrieve_cards(
            task,
            analysis,
            cards=cards,
            cards_by_id=cards_by_id,
            retrieval_mode=retrieval_mode,
            embedder=embedder,
            cache_dir=Path(cache_dir),
            use_cache=use_cache,
            rrf_k=rrf_k,
            max_cards=max_cards,
            run_dir=run_dir,
        )
        issued_ids = retrieval_public["issued_ids"]

        # Этап 3: выбор карточек по ID.
        selection, stage_meta["selection"], selected_cards = run_selection_stage(
            effective_task,
            analysis,
            issued_cards,
            cards_by_id,
            max_methods,
            runner,
            run_dir,
            answers_text=answers,
            repeated=bool(answers),
        )
        for card in selected_cards:
            cards_by_id.setdefault(card["id"], card)
        selected_ids = [item["id"] for item in selection["selected"]]

        # Этап 4: применение по шагам и гипотезы.
        applications, stage_meta["application"] = run_application_stage(
            effective_task, analysis, selected_cards, selection, cards_by_id, runner, run_dir
        )

        # Этап 5: критика и проверка условий.
        critiques, stage_meta["critique"] = run_critique_stage(
            effective_task,
            analysis,
            selected_cards,
            selection,
            applications,
            cards_by_id,
            runner,
            run_dir,
            original_task=task,
            answers_text=answers,
        )

        meta = {
            "retrieval_mode": retrieval_mode,
            "offline": bool(offline),
        }
        report = render_report(
            task_text=effective_task,
            answers_text=answers,
            analysis=analysis,
            retrieval=retrieval_public,
            selection=selection,
            applications=applications,
            critiques=critiques,
            meta=meta,
        )
        report_path = run_dir / "report.md"
        _write_text(report_path, report)

        metrics.update(
            {
                "finished_at": datetime.now().isoformat(timespec="seconds"),
                "duration_seconds": round(time.monotonic() - started_monotonic, 3),
                "retrieval_meta": retrieval_full["meta"],
                "issued_ids": issued_ids,
                "selected_ids": selected_ids,
                "verdicts": {
                    item["id"]: item["verdict"] for item in critiques["critiques"]
                },
                "report_file": str(report_path),
                "stage_files": {
                    "analysis": str(run_dir / "stage-1-analysis.json"),
                    "retrieval": str(run_dir / STAGE_RETRIEVAL_FILE),
                    "selection": str(run_dir / "stage-3-selection.json"),
                    "application": str(run_dir / "stage-4-application.json"),
                    "critique": str(run_dir / "stage-5-critique.json"),
                },
                "llm_calls": list(getattr(runner, "calls", [])),
            }
        )
        _write_json(run_dir / "metrics.json", metrics)
        return {
            "run_dir": run_dir,
            "report_path": report_path,
            "metrics_path": run_dir / "metrics.json",
            "analysis": analysis,
            "retrieval": retrieval_public,
            "selection": selection,
            "applications": applications,
            "critiques": critiques,
            "metrics": metrics,
        }
    except (PipelineError, triz_search.SearchError, OSError) as exc:
        metrics.update(
            {
                "finished_at": datetime.now().isoformat(timespec="seconds"),
                "duration_seconds": round(time.monotonic() - started_monotonic, 3),
                "error": str(exc),
                "llm_calls": list(getattr(runner, "calls", [])),
            }
        )
        _write_json(run_dir / "metrics.json", metrics)
        if isinstance(exc, PipelineError):
            raise
        raise PipelineError(str(exc)) from exc


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Многоэтапный локальный RAG-пилот на Qwen3-8B (llama-cli CUDA)"
    )
    parser.add_argument("--task", required=True, help="Текст задачи")
    parser.add_argument("--answers-file", default=None, help="Файл уточнений для повторного анализа")
    parser.add_argument(
        "--retrieval-mode",
        choices=list(triz_search.SUPPORTED_MODES),
        default="hybrid",
    )
    parser.add_argument("--max-cards", type=int, default=10)
    parser.add_argument("--max-methods", type=int, default=4)
    parser.add_argument("--model", default=str(DEFAULT_MODEL_PATH))
    parser.add_argument("--llama-cli", default=str(DEFAULT_LLAMA_CLI))
    parser.add_argument("--model-dir", default=str(DEFAULT_MODEL_DIR))
    parser.add_argument("--cache-dir", default=str(DEFAULT_CACHE_DIR))
    parser.add_argument("--runs-dir", default=str(DEFAULT_RUNS_DIR))
    parser.add_argument("--run-id", default=None)
    parser.add_argument("--context-size", type=int, default=8192)
    parser.add_argument("--max-tokens", type=int, default=0)
    parser.add_argument("--timeout", type=int, default=300)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--threads", type=int, default=0)
    parser.add_argument("--temperature", type=float, default=0.2)
    parser.add_argument("--rrf-k", type=int, default=triz_search.RRF_K)
    parser.add_argument("--no-cache", action="store_true")
    parser.add_argument("--offline", action="store_true", default=True)
    args = parser.parse_args(argv)

    answers_text = None
    if args.answers_file:
        answers_path = Path(args.answers_file)
        if not answers_path.is_file():
            print(f"Ошибка: файл уточнений не найден: {answers_path}", file=sys.stderr)
            return 2
        try:
            answers_text = answers_path.read_text(encoding="utf-8")
        except (OSError, UnicodeError) as exc:
            print(f"Ошибка чтения файла уточнений: {exc}", file=sys.stderr)
            return 2

    runner = LlamaCliRunner(
        llama_cli=Path(args.llama_cli),
        model_path=Path(args.model),
        threads=args.threads,
        context_size=args.context_size,
        max_tokens=args.max_tokens if args.max_tokens > 0 else None,
        seed=args.seed,
        temperature=args.temperature,
        timeout=args.timeout,
    )
    llama_meta = {
        "llama_cli": str(runner.llama_cli),
        "model_path": str(runner.model_path),
        "gpu_layers": 99,
        "context_size": runner.context_size,
        "threads": runner.threads,
        "seed": runner.seed,
        "temperature": runner.temperature,
        "timeout_seconds": runner.timeout,
        "adapter": None,
    }
    try:
        result = run_pipeline(
            args.task,
            answers_text=answers_text,
            retrieval_mode=args.retrieval_mode,
            max_cards=args.max_cards,
            max_methods=args.max_methods,
            runner=runner,
            cache_dir=Path(args.cache_dir),
            use_cache=not args.no_cache,
            runs_dir=Path(args.runs_dir),
            run_id=args.run_id,
            offline=bool(args.offline),
            rrf_k=args.rrf_k,
            llama_meta=llama_meta,
        )
    except (PipelineError, triz_search.SearchError) as exc:
        print(f"Ошибка пилота: {exc}", file=sys.stderr)
        return 1
    print(f"RUN_DIR={result['run_dir']}")
    print(f"REPORT={result['report_path']}")
    print(f"METRICS={result['metrics_path']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

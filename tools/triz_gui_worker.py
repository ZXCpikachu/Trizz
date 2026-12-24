#!/usr/bin/env python3
"""Контролируемый worker опционального локального ИИ для TRIZ DSS.

Обмен с GUI — только UTF8 JSON lines через stdio; пользовательский текст не
передаётся аргументами командной строки. Worker ничего не скачивает и не
устанавливает: используются только локальные проверенные llama-cli CUDA,
Qwen3-8B-Q4_K_M.gguf (без LoRA) и e5-small ONNX из ``.local-ai/rag``.
Промпты, ответы, transcript и stderr пишутся только во временный каталог
``.local-ai/rag/tmp/<уникальный>``, который удаляет родитель (и worker в
``finally`` как страховка). Постоянные логи и история задач не ведутся.
"""

from __future__ import annotations

import json
import re
import shutil
import sys
import threading
import time
from collections.abc import Callable
from pathlib import Path
from typing import Any, cast

TOOLS_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = TOOLS_DIR.parent
SRC_DIR = PROJECT_ROOT / "src"
DEPS_DIR = PROJECT_ROOT / ".deps"
for _path in (str(SRC_DIR), str(TOOLS_DIR)):
    if _path not in sys.path:
        sys.path.insert(0, _path)
if DEPS_DIR.is_dir() and str(DEPS_DIR) not in sys.path:
    sys.path.append(str(DEPS_DIR))

import triz_api_runner
import triz_catalog
import triz_pipeline
import triz_search
from pydantic import BaseModel, ValidationError

from triz_dss.application.clarification import (
    ClarificationState,
    is_design_detail,
)
from triz_dss.application.context_manager import ContextManager
from triz_dss.application.feasibility import FeasibilityAudit, heat_permission
from triz_dss.application.local_ai import (
    CRITERIA,
    MAX_AI_ROUNDS,
    MAX_ANSWER_CHARS,
    PROVIDER_LABELS,
    AnalysisPayload,
    AnalyzeRequest,
    AnswerGroup,
    AnswersRequest,
    CancelledMessage,
    CancelRequest,
    ClarificationMessage,
    ClarificationMethod,
    ContinueRequest,
    ErrorCode,
    ErrorMessage,
    LLMProvider,
    LocalAIResult,
    LocalAIStage,
    MethodResult,
    ModelInfo,
    ModelsMessage,
    ModelsRequest,
    PreliminaryEstimate,
    ProgressMessage,
    ProviderCheckMessage,
    ProviderCheckRequest,
    ResultMessage,
    RetrievalItem,
    RetrievalPayload,
    StageMeta,
    StageState,
    TaskCard,
    TaskCardMessage,
    TaskContextEdits,
    apply_task_edits,
    edits_prompt_text,
    question_key,
    task_digest,
    validate_catalog_references,
)

RAG_ROOT = PROJECT_ROOT / ".local-ai" / "rag"
TMP_ROOT = RAG_ROOT / "tmp"
LLAMA_CLI = triz_pipeline.DEFAULT_LLAMA_CLI
MODEL_PATH = triz_pipeline.DEFAULT_MODEL_PATH
MODEL_SIZE = 5_027_783_488
EMBED_MODEL_DIR = triz_search.DEFAULT_MODEL_DIR
CACHE_DIR = triz_search.DEFAULT_CACHE_DIR
MAX_ANSWERS_TOTAL = 8000
MAX_ERROR_CHARS = 3000
_MAX_PROMPT_TASK_CHARS = 6000
_CONTEXT_MANAGER = ContextManager()

_OUTPUT_LOCK = threading.Lock()


class ResourcesUnavailable(RuntimeError):
    """Локальные компоненты отсутствуют или не прошли проверку."""


def emit_model(message: BaseModel) -> None:
    """Записать одно валидированное сообщение в stdout как UTF8 JSON-строку."""
    line = json.dumps(message.model_dump(mode="json"), ensure_ascii=False, separators=(",", ":"))
    with _OUTPUT_LOCK:
        sys.stdout.write(line + "\n")
        sys.stdout.flush()


def _heat_permission_state(text: str) -> bool | None:
    """Явный допуск/запрет нагрева в тексте; неизвестное не угадывается."""
    value = heat_permission(text)
    if value is not None:
        return value
    allowed = False
    for clause in re.split(r"(?<=[.!?;])\s+|\n+|,\s*", str(text or "").casefold()):
        if "?" in clause or re.search(
            r"\b(?:если|неизвест\w*|ли|возможно|вероятно)\b", clause
        ):
            continue
        if not re.search(r"\b(?:нагрев\w*|нагреть|подогрев\w*|греть)\b", clause):
            continue
        if re.search(
            r"\b(?:нельзя|запрещ\w*|недопустим\w*|без|не разреш\w*|не допуска\w*|"
            r"не нагрев\w*|не греть|недоступ\w*|невозмож\w*|нет\s+возможност\w*|"
            r"отсутству\w*)\b",
            clause,
        ):
            return False
        if re.search(
            r"\b(?:можно|разреш\w*|допустим\w*|допускается|доступ\w*|есть\s+возможность)\b",
            clause,
        ):
            allowed = True
    return True if allowed else None


def _short(text: str, limit: int) -> str:
    cleaned = " ".join(str(text).split())
    return cleaned if len(cleaned) <= limit else cleaned[: limit - 1] + "…"


def _tokens_suffix(meta: dict[str, Any]) -> str:
    tokens = int(meta.get("prompt_tokens", 0) or 0)
    return f"; токенов промпта: {tokens}" if tokens > 0 else ""


def _limit_list(values: Any, limit: int, *, text_limit: int = 4000) -> list[str]:
    if not isinstance(values, list):
        return []
    result: list[str] = []
    for value in values[:limit]:
        cleaned = _short(str(value), text_limit)
        if cleaned:
            result.append(cleaned)
    return result


def _merge_batch_metas(
    old: dict[str, Any], new: dict[str, Any]
) -> dict[str, Any]:
    """Агрегировать метаданные двух пакетных проходов одной стадии."""
    attempts = max(int(old.get("attempts", 1)), int(new.get("attempts", 1)))
    return {
        **old,
        "attempts": attempts,
        "retries": max(0, attempts - 1),
        "elapsed_seconds": round(
            float(old.get("elapsed_seconds", 0.0))
            + float(new.get("elapsed_seconds", 0.0)),
            3,
        ),
        "total_attempts": int(
            old.get("total_attempts", old.get("attempts", 1))
        )
        + int(new.get("total_attempts", new.get("attempts", 1))),
        "batches": int(old.get("batches", 1)) + int(new.get("batches", 1)),
        "items_total": int(old.get("items_total", 0))
        + int(new.get("items_total", 0)),
        "items_passed": int(old.get("items_passed", 0))
        + int(new.get("items_passed", 0)),
        "prompt_tokens": int(old.get("prompt_tokens", 0))
        + int(new.get("prompt_tokens", 0)),
        "failed_ids": [
            *list(old.get("failed_ids", [])),
            *list(new.get("failed_ids", [])),
        ],
        "validation_errors": [
            *list(old.get("validation_errors", [])),
            *list(new.get("validation_errors", [])),
        ],
    }


def check_resources(provider: str = "local", retrieval_mode: str = "hybrid") -> list[str]:
    """Проверить наличие локальных компонентов без сети.

    Облачным режимам не нужны llama-cli, GGUF-модель и CUDA; локальный поиск
    (e5-small) проверяется, когда он действительно используется.
    """
    provider_value = provider.value if isinstance(provider, LLMProvider) else provider
    missing: list[str] = []
    if provider_value == "local":
        if not LLAMA_CLI.is_file():
            missing.append(f"llama-cli не найден: {LLAMA_CLI}")
        if not MODEL_PATH.is_file():
            missing.append(f"модель GGUF не найдена: {MODEL_PATH}")
        else:
            size = MODEL_PATH.stat().st_size
            if size != MODEL_SIZE:
                missing.append(
                    f"размер модели {size} не совпадает с проверенным ({MODEL_SIZE}): {MODEL_PATH}"
                )
    return missing


def catalog_extras(card: dict[str, Any]) -> dict[str, list[str]]:
    """Условия, противопоказания, шаги и проверки карточки из каталога."""
    raw_record = card.get("record")
    record: dict[str, Any] = raw_record if isinstance(raw_record, dict) else {}
    kind = card.get("kind")
    if kind in {"method", "mechanism"}:
        return {
            "card_conditions": _limit_list(record.get("conditions"), 30),
            "card_contraindications": _limit_list(record.get("contraindications"), 30),
            "card_steps": _limit_list(record.get("steps"), 30),
            "card_checks": _limit_list(record.get("check"), 30),
        }
    if kind == "rule":
        checks: list[str] = []
        metric = _short(str(record.get("metric") or ""), 500)
        criterion = _short(str(record.get("criterion") or ""), 500)
        if metric or criterion:
            checks.append(": ".join(part for part in (metric, criterion) if part))
        steps = record.get("steps")
        return {
            "card_conditions": _limit_list([record.get("question")], 1)
            if record.get("question")
            else [],
            "card_contraindications": [],
            "card_steps": _limit_list([steps] if isinstance(steps, str) else steps, 30),
            "card_checks": checks,
        }
    if kind == "effect":
        return {
            "card_conditions": _limit_list([record.get("question")], 1)
            if record.get("question")
            else [],
            "card_contraindications": [],
            "card_steps": [],
            "card_checks": [],
        }
    return {
        "card_conditions": [],
        "card_contraindications": [],
        "card_steps": [],
        "card_checks": [],
    }


def has_user_answers(groups: list[AnswerGroup] | None) -> bool:
    """Есть ли хотя бы один непустой ответ пользователя (Да/Нет/текст)."""
    if not groups:
        return False
    return any(
        " ".join(item.answer.split())
        for group in groups
        for item in group.answers
    )


def format_answers(groups: list[AnswerGroup] | None) -> str:
    """Собрать уточнения пользователя с явным смыслом Да/Нет/пропуск.

    Каждый вопрос получает явную интерпретацию: «Да» — подтверждение
    условия пользователем, «Нет» — отрицание, пустой ответ — неизвестно.
    Решение о повторном пересчёте принимает вызывающий код по
    ``has_user_answers``: если пользователь пропустил все вопросы, повторный
    анализ не запускается.
    """
    if not groups:
        return ""
    lines: list[str] = []
    for group in groups:
        for item in group.answers:
            answer = " ".join(item.answer.split())
            normalized = answer.casefold().rstrip(".!")
            if normalized == "да":
                meaning = "Да — пользователь подтвердил это условие"
            elif normalized == "нет":
                meaning = "Нет — пользователь опроверг это условие"
            elif not normalized:
                meaning = "пропуск — неизвестно"
            else:
                meaning = f"{answer} — ответ пользователя (текст)"
            lines.append(f"- {group.id} | {_short(item.question, 500)}: {meaning}")
    return "\n".join(lines)


ANSWERS_RULES_TEXT = (
    "Правила интерпретации уточнений пользователя: «Да» — пользователь подтвердил условие "
    "(считай условие установленным фактом); «Нет» — пользователь опроверг условие "
    "(исключай или адаптируй несовместимые решения); пропуск или пустой ответ — неизвестно "
    "(не считай ни подтверждением, ни отрицанием)."
)


class WorkerSession:
    """Один запуск анализа: пауза за уточнениями, затем применение и критика."""

    def __init__(
        self,
        request: AnalyzeRequest,
        *,
        runner_factory: Callable[[Path], Any] | None = None,
        cards: list[dict[str, Any]] | None = None,
        embedder: Any = None,
        cache_dir: Path = CACHE_DIR,
        tmp_root: Path = TMP_ROOT,
        check_local_resources: bool = True,
    ) -> None:
        self.request = request
        self._runner_factory = runner_factory or self._default_runner
        self.cards = cards
        self.embedder = embedder
        self.cache_dir = Path(cache_dir)
        self.tmp_root = Path(tmp_root)
        self.check_local_resources = check_local_resources
        self.cancel_event = threading.Event()
        self.answers_event = threading.Event()
        self._lock = threading.Lock()
        self._answers: list[AnswerGroup] | None = None
        self._expected: dict[str, set[str]] = {}
        self._current_round = 0
        self._finish_requested = False
        self._pending_edits: TaskContextEdits | None = None
        self._edits: TaskContextEdits | None = request.user_edits
        self._all_answer_groups: list[AnswerGroup] = []
        self._asked_questions: set[str] = set()
        self._clarification_state = ClarificationState(task_key=task_digest(self.request.task))
        self._pending_questions: list[ClarificationMethod] = []
        self.runner: Any = None
        self.finished = threading.Event()
        self.prepare_error: Exception | None = None

    def prepare_search_dependencies(self) -> None:
        """Подготовить e5/тяжёлые импорты поиска в главном потоке worker.

        На Windows ленивый импорт numpy/onnxruntime/tokenizers в фоновом потоке
        может блокироваться, пока главный поток ждёт строку stdin. Embedder
        создаётся до запуска рабочего потока и переиспользуется стадиями поиска
        (включая повтор после уточнений); ошибка сохраняется для штатной
        обработки в ``WorkerSession.run``.
        """
        if self.request.retrieval_mode not in {"hybrid", "semantic"}:
            return
        if self.embedder is not None:
            return
        try:
            self.embedder = triz_search.build_default_embedder(EMBED_MODEL_DIR)
        except Exception as exc:  # noqa: BLE001 — ошибка передаётся в run()
            self.prepare_error = exc

    def _default_runner(self, tmp_dir: Path) -> triz_pipeline.RunnerProtocol:
        provider = self.request.provider
        if provider is LLMProvider.local:
            return triz_pipeline.LlamaCliRunner(
                llama_cli=LLAMA_CLI,
                model_path=MODEL_PATH,
                work_root=tmp_dir,
                cancel_event=self.cancel_event,
                gpu_layers=0 if self.request.cpu_only else 99,
            )
        key = (
            self.request.api_key.get_secret_value().strip()
            if self.request.api_key is not None
            else ""
        )
        if not key:
            raise triz_pipeline.LLMError(
                f"{PROVIDER_LABELS[provider]}: не задан ключ API."
            )
        return triz_api_runner.ApiChatRunner(
            provider=provider.value,
            api_key=key,
            model=self.request.model,
            work_root=tmp_dir,
            cancel_event=self.cancel_event,
            session_id=self.request.id,
        )

    @property
    def awaiting_answers(self) -> bool:
        with self._lock:
            return bool(self._expected) and not self.answers_event.is_set()

    def provide_answers(
        self,
        groups: list[AnswerGroup],
        *,
        round_no: int | None = None,
        finish: bool = False,
        user_edits: TaskContextEdits | None = None,
    ) -> bool:
        """Принять ответы только на заданные вопросы текущего раунда."""
        with self._lock:
            if not self._expected or self.answers_event.is_set() or self._answers is not None:
                return False
            if round_no is not None and round_no != self._current_round:
                return False
            total = 0
            for group in groups:
                allowed = self._expected.get(group.id)
                if allowed is None:
                    return False
                for item in group.answers:
                    if item.question not in allowed:
                        return False
                    if len(item.answer) > MAX_ANSWER_CHARS:
                        return False
                    total += len(item.answer)
            if total > MAX_ANSWERS_TOTAL:
                return False
            self._answers = groups
            self._finish_requested = finish
            self._pending_edits = user_edits
            self.answers_event.set()
            return True

    def provide_continue(
        self,
        *,
        round_no: int | None = None,
        finish: bool = False,
        user_edits: TaskContextEdits | None = None,
    ) -> bool:
        """Продолжить/досрочно завершить уточнения без новых ответов (например, правки полей)."""
        with self._lock:
            if not self._expected or self.answers_event.is_set() or self._answers is not None:
                return False
            if round_no is not None and round_no != self._current_round:
                return False
            self._answers = []
            self._finish_requested = finish
            self._pending_edits = user_edits
            self.answers_event.set()
            return True

    def cancel(self) -> None:
        self.cancel_event.set()
        self.answers_event.set()
        runner = self.runner
        if runner is not None and hasattr(runner, "cancel"):
            runner.cancel()

    def _emit_progress(
        self,
        stage: str,
        state: StageState,
        message: str,
        *,
        attempts: int | None = None,
        elapsed_seconds: float | None = None,
    ) -> None:
        emit_model(
            ProgressMessage(
                id=self.request.id,
                stage=LocalAIStage(stage),
                state=state,
                message=message,
                attempts=attempts,
                elapsed_seconds=elapsed_seconds,
            )
        )

    def _emit_error(self, code: str, message: str, stage: str | None = None) -> None:
        emit_model(
            ErrorMessage(
                id=self.request.id,
                stage=stage,
                code=cast(ErrorCode, code),
                message=_short(message, MAX_ERROR_CHARS) or "Неизвестная ошибка",
            )
        )

    def _emit_cancelled(self) -> None:
        emit_model(CancelledMessage(id=self.request.id))

    def _prepare_tmp(self) -> Path:
        root = self.tmp_root.resolve()
        target = Path(self.request.tmp_dir).resolve()
        if target == root or not target.is_relative_to(root):
            raise triz_pipeline.PipelineError(
                "Временный каталог должен находиться внутри .local-ai/rag/tmp"
            )
        target.mkdir(parents=True, exist_ok=True)
        return target

    def _arm_answers(self, expected: dict[str, set[str]], round_no: int) -> None:
        """Зарегистрировать ожидаемые ответы раунда до показа вопроса."""
        with self._lock:
            self._expected = expected
            self._current_round = round_no
            self._answers = None
            self._finish_requested = False
            self._pending_edits = None
            self.answers_event.clear()

    def _await_answers(
        self,
    ) -> tuple[list[AnswerGroup], bool, TaskContextEdits | None]:
        while not self.answers_event.wait(0.1):
            if self.cancel_event.is_set():
                raise triz_pipeline.PipelineCancelled("Запуск остановлен пользователем")
        if self.cancel_event.is_set():
            raise triz_pipeline.PipelineCancelled("Запуск остановлен пользователем")
        with self._lock:
            groups: list[AnswerGroup] = list(self._answers or [])
            finish = self._finish_requested
            edits = self._pending_edits
            self._expected = {}
            return groups, finish, edits

    def _pause_for_answers(
        self, expected: dict[str, set[str]], round_no: int
    ) -> tuple[list[AnswerGroup], bool, TaskContextEdits | None]:
        self._arm_answers(expected, round_no)
        return self._await_answers()

    def run(self) -> None:
        started = time.monotonic()
        tmp_dir: Path | None = None
        try:
            if self.check_local_resources:
                missing = check_resources(
                    self.request.provider, self.request.retrieval_mode
                )
                if missing:
                    raise ResourcesUnavailable("; ".join(missing))
            if self.prepare_error is not None and not isinstance(
                self.prepare_error, triz_search.SearchError
            ):
                if self.cancel_event.is_set():
                    raise triz_pipeline.PipelineCancelled(
                        "Запуск остановлен пользователем"
                    )
                raise self.prepare_error
            if isinstance(self.prepare_error, triz_search.SearchError):
                # e5-small необязателен: поиск перейдёт на лексический/без контекста.
                self.embedder = None
            if self.cancel_event.is_set():
                raise triz_pipeline.PipelineCancelled("Запуск остановлен пользователем")
            tmp_dir = self._prepare_tmp()
            self._execute(tmp_dir, started)
        except triz_pipeline.PipelineCancelled:
            self._emit_cancelled()
        except ResourcesUnavailable as exc:
            if self.request.provider is LLMProvider.local:
                prefix = "Локальный ИИ недоступен"
            else:
                prefix = f"Режим {PROVIDER_LABELS[self.request.provider]} недоступен"
            self._emit_error("availability", f"{prefix}: {exc}")
        except triz_pipeline.ContextOverflowError as exc:
            self._emit_error("pipeline", str(exc), stage=exc.stage or None)
        except triz_pipeline.StageError as exc:
            self._emit_error("pipeline", str(exc), stage=exc.stage)
        except triz_pipeline.LLMError as exc:
            self._emit_error("llm", str(exc))
        except triz_pipeline.PipelineError as exc:
            self._emit_error("pipeline", str(exc))
        except triz_search.SearchError as exc:
            self._emit_error("pipeline", f"Поиск не выполнен: {exc}", stage="retrieval")
        except ValidationError as exc:
            first = exc.errors()[0].get("msg", str(exc)) if exc.errors() else str(exc)
            self._emit_error("validation", f"Ответ модели не прошёл проверку: {first}")
        except Exception as exc:  # noqa: BLE001 — граница процесса: ошибка передаётся в GUI
            self._emit_error("internal", f"Внутренняя ошибка worker: {type(exc).__name__}: {exc}")
        finally:
            if tmp_dir is not None:
                shutil.rmtree(tmp_dir, ignore_errors=True)
            self.finished.set()

    def _analysis_payload(
        self, analysis: dict[str, Any], card: TaskCard
    ) -> AnalysisPayload:
        return AnalysisPayload(
            facts=_limit_list(analysis["facts"], 40, text_limit=2000),
            unknowns=_limit_list(analysis["unknowns"], 40, text_limit=2000),
            goal=_short(analysis["goal"], 2000),
            search_queries=_limit_list(analysis["search_queries"], 8, text_limit=500),
            task_card=card,
        )

    def _merge_analysis(
        self, analysis: dict[str, Any], edits: TaskContextEdits | None
    ) -> tuple[dict[str, Any], TaskCard]:
        raw_card = analysis.get("task_card")
        card = apply_task_edits(
            TaskCard.model_validate(raw_card if isinstance(raw_card, dict) else {}),
            edits,
        )
        data = dict(analysis)
        data["task_card"] = card.model_dump()
        suppressed = set(edits.suppressed) if edits is not None else set()
        if suppressed:
            data["facts"] = [
                item for item in data.get("facts", []) if str(item) not in suppressed
            ]
            data["unknowns"] = [
                item for item in data.get("unknowns", []) if str(item) not in suppressed
            ]
        if not data.get("facts"):
            data["facts"] = ["условия задачи и правки пользователя"]
        return data, card

    def _emit_task_card(
        self, analysis: dict[str, Any], card: TaskCard
    ) -> None:
        emit_model(
            TaskCardMessage(
                id=self.request.id,
                task_card=card,
                analysis=self._analysis_payload(analysis, card),
            )
        )

    @staticmethod
    def _clarification_method(
        item: dict[str, Any], question: str
    ) -> ClarificationMethod:
        return ClarificationMethod(
            id=str(item["id"]),
            name=_short(str(item["name"]), 500),
            kind=_short(str(item["kind"]), 40),
            source=_short(str(item["source"]), 500),
            status=_short(str(item["status"]), 40),
            reason=_short(str(item["reason"]), 4000),
            questions=[question[:2000]],
        )

    def _question_key(self, question: str) -> str:
        return question_key(question, task=self.request.task)

    def _clarification(self) -> ClarificationState:
        state = getattr(self, "_clarification_state", None)
        if state is None:
            state = ClarificationState(task_key="")
            self._clarification_state = state
        return state

    def _question_methods(
        self,
        selection: dict[str, Any],
        asked: set[str] | None = None,
    ) -> list[ClarificationMethod]:
        """Уникальные вопросы текущего выбора без повторов между методами/раундами.

        При равном приоритете и охвате сохраняет порядок выбора (приоритет блокирующих
        сохраняется), по одному вопросу на снимок метода. Фактически заданным
        считается только выбранный worker-ом вопрос.
        """
        excluded = set(self._asked_questions if asked is None else asked)
        seen = set(excluded)
        owners: dict[str, set[str]] = {}
        candidates: list[ClarificationMethod] = []
        for item in selection.get("selected", []):
            if not isinstance(item, dict):
                continue
            for index, raw_question in enumerate(item.get("questions", [])):
                question = str(raw_question).strip()
                key = self._question_key(question)
                if not key or key in excluded:
                    continue
                if is_design_detail(question) or self._clarification().should_skip(question):
                    continue
                if index == 0:
                    owners.setdefault(key, set()).add(str(item["id"]))
                if key in seen:
                    continue
                seen.add(key)
                candidates.append(self._clarification_method(item, question))
        # Первый вопрос каждого метода касается блокирующего условия.
        # При равенстве предпочитаем вопрос, общий для нескольких методов.
        def order(method: ClarificationMethod) -> int:
            key = self._question_key(method.questions[0])
            return -max(1, len(owners.get(key, set())))

        return sorted(candidates, key=order)

    def _catalog_questions(
        self,
        issued: list[dict[str, Any]],
        selection: dict[str, Any],
        task: str,
        *,
        explicit_text: str | None = None,
    ) -> None:
        """Сначала разрешение на действие, затем проверка физических условий."""
        selected = {item["id"] for item in selection["selected"]}
        permission_source = explicit_text if explicit_text is not None else task
        priority: list[ClarificationMethod] = []
        checks: list[ClarificationMethod] = []
        for card in issued:
            record = card.get("record", {})
            permission = record.get("permission_question")
            if card["id"] not in selected and not record.get("clarification_priority"):
                continue
            if permission and card["id"] not in selected:
                from triz_strategy import matches_purpose

                if not matches_purpose(task, card):
                    continue
            item = {**card, "reason": card.get("summary") or card["name"]}
            if permission and (
                "нагрев" not in permission.casefold()
                or _heat_permission_state(permission_source) is None
            ) and not is_design_detail(permission) and not self._clarification().should_skip(permission):
                priority.append(self._clarification_method(item, permission))
            if card["id"] in selected:
                for q in record.get("check_questions", []):
                    if is_design_detail(q) or self._clarification().should_skip(q):
                        continue
                    checks.append(self._clarification_method(item, q))
        seen = set(self._asked_questions)
        ordered = []
        for candidate in [*priority, *self._pending_questions, *checks]:
            q = candidate.questions[0]
            key = self._question_key(q)
            if key and key not in seen:
                ordered.append(candidate)
                seen.add(key)
        self._pending_questions = ordered

    def _refresh_pending_questions(self, selection: dict[str, Any]) -> None:
        """Слить новые уникальные вопросы с ещё не показанными старыми."""
        fresh = self._question_methods(selection, self._asked_questions)
        fresh_keys = {
            self._question_key(method.questions[0])
            for method in fresh
            if method.questions
        }
        kept = [
            method
            for method in self._pending_questions
            if method.questions
            and self._question_key(method.questions[0]) not in self._asked_questions
            and self._question_key(method.questions[0]) not in fresh_keys
        ]
        self._pending_questions = [*fresh, *kept]

    def _take_question_batch(self, round_no: int | None = None) -> list[ClarificationMethod]:
        """Взять ограниченный пакет вопросов раунда, сгруппированный по методам.

        Первый раунд — не более 5 вопросов, второй — не более 2; параметры
        дедуплицируются по каноническому ключу, проектные детали не задаются.
        Остаток сохраняется только до исчерпания двух автоматических раундов.
        """
        state = self._clarification()
        current_round = state.round_no + 1 if round_no is None else round_no
        limit = state.round_limit(current_round)
        if limit <= 0:
            return []
        grouped: dict[str, ClarificationMethod] = {}
        order: list[str] = []
        remaining: list[ClarificationMethod] = []
        used_parameters: set[str] = set()
        used_keys: set[str] = set(self._asked_questions)
        total_questions = 0
        for candidate in self._pending_questions:
            if not candidate.questions:
                continue
            question = candidate.questions[0]
            key = self._question_key(question)
            parameter = state.parameter_for(question)
            if (
                not key
                or is_design_detail(question)
                or state.should_skip(question)
                or key in used_keys
                or (parameter and parameter in used_parameters)
            ):
                continue
            if total_questions >= limit:
                remaining.append(candidate)
                continue
            method_id = candidate.id
            if method_id in grouped:
                target = grouped[method_id]
                if len(target.questions) < 5:
                    target.questions.append(question)
                else:
                    remaining.append(candidate)
                    continue
            elif len(order) >= 6:
                remaining.append(candidate)
                continue
            else:
                grouped[method_id] = candidate.model_copy(update={"questions": [question]})
                order.append(method_id)
            total_questions += 1
            if key:
                used_keys.add(key)
            if parameter:
                used_parameters.add(parameter)
        self._pending_questions = remaining
        return [grouped[method_id] for method_id in order]

    def _execute(self, tmp_dir: Path, started: float) -> None:
        if self.cards is not None:
            cards = self.cards
        elif self.request.knowledge_db:
            try:
                cards = triz_catalog.build_cards(
                    db_path=Path(self.request.knowledge_db)
                )
            except Exception:  # noqa: BLE001 — повреждённая БД не должна скрывать базовый каталог
                cards = triz_catalog.build_cards()
        else:
            cards = triz_catalog.build_cards()
        cards_by_id = triz_catalog.cards_by_id(cards)
        runner = self._runner_factory(tmp_dir)
        self.runner = runner
        local = isinstance(runner, triz_pipeline.LlamaCliRunner)
        method_limit = self.request.max_methods
        task = self.request.task
        request_id = self.request.id

        def analysis_stage(text: str, message: str) -> tuple[dict[str, Any], dict[str, Any]]:
            self._emit_progress("analysis", StageState.running, message)
            t0 = time.monotonic()
            analysis_value, meta = triz_pipeline.run_analysis_stage(text, runner, tmp_dir)
            self._emit_progress(
                "analysis",
                StageState.done,
                "Разбор задачи завершён" + _tokens_suffix(meta),
                attempts=int(meta["attempts"]),
                elapsed_seconds=round(time.monotonic() - t0, 3),
            )
            return analysis_value, meta

        def retrieval_stage(
            text: str, analysis_value: dict[str, Any]
        ) -> tuple[list[dict[str, Any]], dict[str, Any]]:
            self._emit_progress("retrieval", StageState.running, "Поиск карточек по каталогу")
            t0 = time.monotonic()
            issued, public, _full = triz_pipeline.retrieve_cards(
                text,
                analysis_value,
                cards=cards,
                cards_by_id=cards_by_id,
                retrieval_mode=self.request.retrieval_mode,
                embedder=self.embedder,
                cache_dir=self.cache_dir,
                use_cache=True,
                rrf_k=triz_search.RRF_K,
                max_cards=self.request.max_cards,
                run_dir=tmp_dir,
                allow_empty=True,
            )
            if local and issued:
                from triz_strategy import shortlist

                issued = shortlist(text, analysis_value, issued, cards_by_id, self.request.max_cards)
                public["issued_ids"] = [c["id"] for c in issued]
                public["top"] = [
                    {"rank": i, "id": c["id"], "name": c["name"], "kind": c["kind"]}
                    for i, c in enumerate(issued, 1)
                ]
            status = str(public.get("status") or "")
            message = f"Карточек выдано: {len(issued)}"
            if status:
                message = f"{message}. {status}"
            self._emit_progress(
                "retrieval",
                StageState.done,
                message,
                elapsed_seconds=round(time.monotonic() - t0, 3),
            )
            return issued, public

        def selection_stage(
            text: str,
            analysis_value: dict[str, Any],
            issued: list[dict[str, Any]],
            *,
            answers_text: str | None = None,
            repeated: bool = False,
        ) -> tuple[dict[str, Any], dict[str, Any], list[dict[str, Any]]]:
            self._emit_progress(
                "selection",
                StageState.running,
                "Повторный выбор методов моделью с учётом ответов"
                if repeated
                else "Выбор методов моделью и независимых идей",
            )
            t0 = time.monotonic()
            selection_value, meta, selected = triz_pipeline.run_selection_stage(
                text,
                analysis_value,
                issued,
                cards_by_id,
                method_limit,
                runner,
                tmp_dir,
                answers_text=answers_text,
                repeated=repeated,
            )
            self._emit_progress(
                "selection",
                StageState.done,
                f"Выбрано карточек/идей: {len(selected)}" + _tokens_suffix(meta),
                attempts=int(meta["attempts"]),
                elapsed_seconds=round(time.monotonic() - t0, 3),
            )
            return selection_value, meta, selected

        edits = self._edits
        edits_signature = edits.model_dump_json() if edits is not None else ""

        def build_effective_task(
            answers_text: str,
            edits_value: TaskContextEdits | None,
            task_card_value: TaskCard | None = None,
        ) -> str:
            parts = [task]
            if answers_text:
                parts.append(
                    "Уточнения пользователя:\n"
                    f"{ANSWERS_RULES_TEXT}\n{answers_text}"
                )
            edits_text = edits_prompt_text(edits_value)
            if edits_text:
                parts.append(edits_text)
            combined = "\n\n".join(parts)
            if len(combined) <= _MAX_PROMPT_TASK_CHARS:
                return combined
            # При переполнении истории передаём только актуальное
            # структурированное состояние, а не весь накопленный текст.
            answer_pairs = [
                (item.question, item.answer)
                for group in self._all_answer_groups
                for item in group.answers
            ]
            compact, _diag = _CONTEXT_MANAGER.build_task_text(
                original_task=task,
                task_card=task_card_value.model_dump()
                if task_card_value is not None
                else None,
                answers=answer_pairs,
                edits=edits_value.values if edits_value is not None else {},
                clarification_round=self._clarification_state.round_no,
                max_chars=_MAX_PROMPT_TASK_CHARS,
            )
            return compact

        effective_task = build_effective_task("", edits)
        analysis, meta_analysis = analysis_stage(effective_task, "Разбор задачи моделью")
        analysis, task_card = self._merge_analysis(analysis, edits)
        self._emit_task_card(analysis, task_card)
        issued_cards, retrieval_public = retrieval_stage(effective_task, analysis)
        selection_started = time.monotonic()
        try:
            selection, meta_selection, selected_cards = selection_stage(
                effective_task, analysis, issued_cards
            )
        except triz_pipeline.PipelineCancelled:
            raise
        except triz_pipeline.StageError as exc:
            if not triz_pipeline.is_empty_selection_failure(exc):
                raise
            # Два точных пустых валидных ответа первичного выбора: один ограниченный
            # запрос одной независимой идеи по плоской схеме без selected.
            self._emit_progress(
                "selection",
                StageState.running,
                "Выбор не дал решений: запрос одной независимой идеи",
            )
            try:
                ideas, _recovery_meta = triz_pipeline.run_idea_recovery_stage(
                    effective_task,
                    analysis,
                    runner,
                    tmp_dir,
                    attempt=int(exc.attempts) + 1,
                )
            except triz_pipeline.PipelineCancelled:
                raise
            except triz_pipeline.StageError as rec_exc:
                if "ошибка вызова LLM" in str(rec_exc):
                    raise
                self._emit_error(
                    "pipeline",
                    triz_pipeline.NO_SOLUTIONS_MESSAGE,
                    stage="selection",
                )
                return
            selection, selected_cards = triz_pipeline.build_idea_selection(
                ideas, cards_by_id
            )
            total_attempts = int(exc.attempts) + 1
            total_elapsed = round(time.monotonic() - selection_started, 3)
            meta_selection = {
                "stage": "selection",
                "attempts": total_attempts,
                "retries": max(0, total_attempts - 1),
                "elapsed_seconds": total_elapsed,
                "validation_errors": list(exc.validation_errors),
                "recovery_attempts": 1,
                "idea_recovery": True,
            }
            self._emit_progress(
                "selection",
                StageState.done,
                "После пустого выбора предложена независимая идея",
                attempts=total_attempts,
                elapsed_seconds=total_elapsed,
            )
        prior_selection = selection
        prior_selected_cards = selected_cards
        prior_retrieval_public = retrieval_public
        clarification_skipped = False
        selection_fallback = False
        stop_clarification = False

        for round_no in range(1, MAX_AI_ROUNDS + 1):
            self._refresh_pending_questions(selection)
            if local or self.request.provider is not LLMProvider.local:
                self._catalog_questions(
                    issued_cards, selection, task, explicit_text=effective_task
                )
                from triz_strategy import permission_question

                # Уточнение назначения разрешённого ресурса менее приоритетно,
                # чем новый вопрос. Не теряем специфические условия применения.
                self._pending_questions.sort(
                    key=lambda m: permission_question(
                        m.questions[0].partition(" для ")[0], effective_task
                    )
                )
                self._pending_questions = [
                    m for m in self._pending_questions
                    if not permission_question(m.questions[0], effective_task)
                ]
            if not self._pending_questions:
                if round_no == 1:
                    clarification_skipped = True
                    self._emit_progress(
                        "clarification",
                        StageState.done,
                        "Пригодных закрытых вопросов нет: ожидание уточнений пропущено, "
                        "анализ продолжается с пометкой",
                    )
                else:
                    self._emit_progress(
                        "clarification",
                        StageState.done,
                        "Уточнений больше не требуется: анализ продолжается",
                    )
                break
            clarification_methods = self._take_question_batch(round_no)
            if not clarification_methods:
                self._emit_progress(
                    "clarification",
                    StageState.done,
                    "Уточнений больше не требуется: анализ продолжается",
                )
                break
            expected = {
                method.id: set(method.questions)
                for method in clarification_methods
            }
            self._arm_answers(expected, round_no)
            self._emit_progress(
                "clarification",
                StageState.waiting,
                f"Ожидание ответов пользователя (раунд {round_no} из {MAX_AI_ROUNDS})",
            )
            emit_model(
                ClarificationMessage(
                    id=request_id,
                    goal=_short(analysis["goal"], 2000),
                    analysis=self._analysis_payload(analysis, task_card),
                    methods=clarification_methods,
                    round=round_no,
                    max_rounds=MAX_AI_ROUNDS,
                    sufficient=False,
                )
            )
            self._clarification_state.round_no = round_no
            for method in clarification_methods:
                for question in method.questions:
                    key = self._question_key(question)
                    if key:
                        self._asked_questions.add(key)
                    self._clarification_state.mark_asked(question, round_no)
            groups, finish, pending_edits = self._await_answers()
            if groups:
                self._all_answer_groups.extend(groups)
                self._clarification_state.apply_answers(
                    (item.question, item.answer)
                    for group in groups
                    for item in group.answers
                )
            edits_changed = False
            if pending_edits is not None:
                new_signature = pending_edits.model_dump_json()
                edits_changed = new_signature != edits_signature
                if edits_changed:
                    edits = pending_edits
                    edits_signature = new_signature
            answers_text = (
                format_answers(self._all_answer_groups)
                if has_user_answers(self._all_answer_groups)
                else ""
            )
            has_new_info = has_user_answers(groups) or edits_changed
            if not has_new_info:
                if finish:
                    self._emit_progress(
                        "clarification",
                        StageState.done,
                        "Уточнения завершены досрочно по выбору пользователя",
                    )
                    break
                if not self._pending_questions:
                    self._emit_progress(
                        "clarification",
                        StageState.done,
                        "Все ответы пропущены, новых правок нет: анализ продолжается без повтора",
                    )
                    break
                if round_no >= MAX_AI_ROUNDS:
                    self._emit_progress(
                        "clarification",
                        StageState.done,
                        f"Достигнут предел раундов уточнений ({MAX_AI_ROUNDS}): анализ продолжается",
                    )
                    break
                # Ответ «Неизвестно»/пропуск не требует вызова модели: показываем
                # следующий уже известный уникальный вопрос.
                continue

            effective_task = build_effective_task(answers_text, edits, task_card)
            analysis, meta_analysis = analysis_stage(
                effective_task, "Повторный разбор с уточнениями и правками"
            )
            analysis, task_card = self._merge_analysis(analysis, edits)
            self._emit_task_card(analysis, task_card)
            issued_cards, retrieval_public = retrieval_stage(effective_task, analysis)
            prior_catalog_cards = [
                cards_by_id[item["id"]]
                for item in prior_selection["selected"]
                if item["id"] in cards_by_id
            ]
            issued_cards, retrieval_public = triz_pipeline.merge_repeated_retrieval_pool(
                issued_cards,
                retrieval_public,
                prior_cards=prior_catalog_cards,
                prior_retrieval_public=prior_retrieval_public,
                max_cards=self.request.max_cards,
            )
            selection_started = time.monotonic()
            try:
                selection, meta_selection, selected_cards = selection_stage(
                    effective_task,
                    analysis,
                    issued_cards,
                    answers_text=answers_text,
                    repeated=True,
                )
            except triz_pipeline.PipelineCancelled:
                raise
            except triz_pipeline.StageError as exc:
                if not triz_pipeline.is_empty_selection_failure(exc):
                    raise
                selection_fallback = True
                selection = {
                    "selected": [dict(item) for item in prior_selection["selected"]]
                }
                selected_cards = list(prior_selected_cards)
                elapsed = round(time.monotonic() - selection_started, 3)
                meta_selection = {
                    "stage": "selection",
                    "attempts": int(exc.attempts),
                    "retries": max(0, int(exc.attempts) - 1),
                    "elapsed_seconds": elapsed,
                    "validation_errors": list(exc.validation_errors),
                    "fallback": True,
                }
                self._emit_progress(
                    "selection",
                    StageState.error,
                    "Повторный выбор не дал непустого списка: используются исходные карточки "
                    "как предварительные кандидаты; требуется перепроверка применимости "
                    "с учётом ответов",
                    attempts=int(exc.attempts),
                    elapsed_seconds=elapsed,
                )
            prior_selection = selection
            prior_selected_cards = selected_cards
            prior_retrieval_public = retrieval_public
            if finish:
                self._emit_progress(
                    "clarification",
                    StageState.done,
                    "Уточнения завершены досрочно по выбору пользователя",
                )
                stop_clarification = True
            elif round_no >= MAX_AI_ROUNDS:
                self._emit_progress(
                    "clarification",
                    StageState.done,
                    f"Достигнут предел раундов уточнений ({MAX_AI_ROUNDS}): анализ продолжается",
                )
                stop_clarification = True
            if stop_clarification:
                break
        else:
            self._emit_progress(
                "clarification",
                StageState.done,
                f"Достигнут предел раундов уточнений ({MAX_AI_ROUNDS}): анализ продолжается",
            )

        final_answers_text = (
            format_answers(self._all_answer_groups)
            if has_user_answers(self._all_answer_groups)
            else ""
        )
        # Даже если последний ответ был «Неизвестно» и повторный подбор не
        # запускался, актуальные накопленные ответы/правки доходят до стадий.
        effective_task = build_effective_task(final_answers_text, edits, task_card)
        alternatives_status = ""
        max_methods = method_limit
        target_variants = min(triz_pipeline.TARGET_ALTERNATIVE_PRINCIPLES, max_methods)
        card_lookup = dict(cards_by_id)
        for card in selected_cards:
            card_lookup.setdefault(str(card["id"]), card)
        unique_indices = triz_pipeline.unique_solution_indices(
            selection["selected"], card_lookup
        )
        unique_count = len(unique_indices)
        if 1 <= unique_count < target_variants:
            capacity = max(0, max_methods - len(selection["selected"]))
            wanted = min(target_variants - unique_count, capacity)
            if wanted <= 0:
                alternatives_status = (
                    f"Недостаточно разных вариантов: {unique_count} из ориентира "
                    f"{target_variants}; лимит max_methods={max_methods} не позволяет "
                    "добавить ещё без удаления уже выбранных."
                )
            else:
                summaries = triz_pipeline.solution_summaries(
                    selection["selected"], card_lookup, unique_only=True
                )
                try:
                    new_ideas, _alternatives_meta = (
                        triz_pipeline.run_alternatives_recovery_stage(
                            task,
                            analysis,
                            summaries,
                            runner,
                            tmp_dir,
                            answers_text=final_answers_text,
                            edits_text=edits_prompt_text(edits),
                            max_new=wanted,
                            total_limit=max_methods,
                            attempt=int(meta_selection.get("attempts", 1)) + 1,
                        )
                    )
                except triz_pipeline.PipelineCancelled:
                    raise
                except Exception:  # noqa: BLE001 — необязательное расширение не роняет результат
                    alternatives_status = (
                        f"Недостаточно разных вариантов: {unique_count} из ориентира "
                        f"{target_variants}; дополнительный запрос независимых идей не удался."
                    )
                else:
                    selection, selected_cards, added = (
                        triz_pipeline.merge_alternative_ideas(
                            selection,
                            selected_cards,
                            new_ideas,
                            cards_by_id,
                            max_total=max_methods,
                        )
                    )
                    updated_lookup = dict(cards_by_id)
                    for card in selected_cards:
                        updated_lookup.setdefault(str(card["id"]), card)
                    unique_after = triz_pipeline.count_unique_solutions(
                        selection["selected"], updated_lookup
                    )
                    if unique_after < target_variants:
                        alternatives_status = (
                            f"Недостаточно разных вариантов: {unique_after} из ориентира "
                            f"{target_variants} (добавлено идей: {added})."
                        )

        answers_used = has_user_answers(self._all_answer_groups)
        stage_cards_by_id = dict(cards_by_id)
        for card in selected_cards:
            stage_cards_by_id.setdefault(str(card["id"]), card)

        self._emit_progress("application", StageState.running, "Применение методов по шагам")
        total_selected = len(selection["selected"])
        t0 = time.monotonic()
        applications, meta_application = triz_pipeline.run_application_stage(
            effective_task,
            analysis,
            selected_cards,
            selection,
            stage_cards_by_id,
            runner,
            tmp_dir,
            selection_fallback=selection_fallback,
            allow_partial=True,
            progress_callback=lambda event: self._emit_group_progress(
                "application", event
            ),
        )
        app_items = applications["applications"]
        app_ids = [str(item["id"]) for item in app_items]
        app_total_requests = int(
            meta_application.get("total_attempts", meta_application["attempts"])
        )
        self._emit_progress(
            "application",
            StageState.done,
            f"Применение методов завершено: применено {len(app_ids)} из {total_selected}; "
            f"запросов: {app_total_requests}" + _tokens_suffix(meta_application),
            attempts=int(meta_application["attempts"]),
            elapsed_seconds=round(time.monotonic() - t0, 3),
        )
        if not app_ids:
            self._emit_error(
                "pipeline",
                "Не удалось получить применимые решения: этап применения не дал "
                f"валидного результата ни для одного из {total_selected} выбранных "
                "вариантов. Уточните задачу или повторите запуск.",
                stage="application",
            )
            return

        app_id_set = set(app_ids)
        app_selection = {
            "selected": [
                item
                for item in selection["selected"]
                if str(item["id"]) in app_id_set
            ]
        }
        app_selected_cards = [
            card for card in selected_cards if str(card["id"]) in app_id_set
        ]
        self._emit_progress("critique", StageState.running, "Критика и проверка условий")
        t0 = time.monotonic()
        answer_pairs = [
            (item.question, item.answer)
            for group in self._all_answer_groups
            for item in group.answers
        ]
        critiques, meta_critique = triz_pipeline.run_critique_stage(
            effective_task,
            analysis,
            app_selected_cards,
            app_selection,
            applications,
            stage_cards_by_id,
            runner,
            tmp_dir,
            selection_fallback=selection_fallback,
            allow_partial=True,
            progress_callback=lambda event: self._emit_group_progress(
                "critique", event
            ),
            original_task=task,
            task_card=task_card.model_dump(),
            edits=edits.model_dump() if edits is not None else {},
            answers=answer_pairs,
            answers_text=final_answers_text,
        )
        crit_items = critiques["critiques"]
        crit_ids = [str(item["id"]) for item in crit_items]
        crit_total_requests = int(
            meta_critique.get("total_attempts", meta_critique["attempts"])
        )
        self._emit_progress(
            "critique",
            StageState.done,
            f"Критика завершена: проверено {len(crit_ids)} из {len(app_ids)}; "
            f"запросов: {crit_total_requests}" + _tokens_suffix(meta_critique),
            attempts=int(meta_critique["attempts"]),
            elapsed_seconds=round(time.monotonic() - t0, 3),
        )
        if not crit_ids:
            self._emit_error(
                "pipeline",
                "Не удалось получить проверенные решения: этап критики не дал "
                f"валидного результата ни для одного из {len(app_ids)} вариантов, "
                "прошедших применение. Уточните задачу или повторите запуск.",
                stage="critique",
            )
            return

        def audit_status(item: dict[str, Any]) -> str:
            raw = item.get("feasibility")
            if isinstance(raw, dict):
                return str(raw.get("status") or "conditional")
            return "conditional"

        crit_id_set = set(crit_ids)
        final_selection_items: list[dict[str, Any]] = [
            item
            for item in app_selection["selected"]
            if str(item["id"]) in crit_id_set
        ]
        final_applications: list[dict[str, Any]] = list(app_items)
        final_critiques: list[dict[str, Any]] = list(crit_items)
        final_app_ids = list(app_ids)
        final_crit_ids = list(crit_ids)
        total_candidates = total_selected
        rejected_items = [
            item for item in crit_items if audit_status(item) == "not_applicable"
        ]
        admissible_count = len(crit_items) - len(rejected_items)
        target_variants = min(triz_pipeline.TARGET_ALTERNATIVE_PRINCIPLES, max_methods)
        targeted_note = ""
        targeted_attempted = False
        if rejected_items and admissible_count < target_variants:
            capacity = max(0, max_methods - len(selection["selected"]))
            wanted = min(target_variants - admissible_count, capacity)
            if wanted <= 0:
                targeted_note = (
                    f"Недостаточно допустимых вариантов после аудита: "
                    f"{admissible_count} из ориентира {target_variants}; "
                    f"лимит max_methods={max_methods} не позволяет добавить альтернативы."
                )
            else:
                selection_by_id = {
                    str(item["id"]): item for item in selection["selected"]
                }
                rejected_names: list[str] = []
                hard_prohibitions: list[str] = []
                for item in rejected_items:
                    raw_audit = item.get("feasibility")
                    audit_data = raw_audit if isinstance(raw_audit, dict) else {}
                    sel_item = selection_by_id.get(str(item["id"]), {})
                    name = str(item.get("name") or sel_item.get("name") or "решение")
                    reason = str(
                        audit_data.get("main_reason")
                        or "не прошло проверку ограничений."
                    )
                    violated_texts: list[str] = []
                    requirements = audit_data.get("requirements")
                    if isinstance(requirements, list):
                        for check in requirements:
                            if not isinstance(check, dict):
                                continue
                            text = str(check.get("text") or "").strip()
                            if (
                                check.get("kind") == "prohibition"
                                and text
                                and text not in hard_prohibitions
                            ):
                                hard_prohibitions.append(text)
                            if check.get("status") == "violated" and text:
                                violated_texts.append(text)
                    rejected_names.append(
                        f"- {name}: {reason}"
                        + (
                            " Нарушено: " + "; ".join(violated_texts[:3])
                            if violated_texts
                            else ""
                        )
                    )
                kept_ids = {
                    str(item["id"])
                    for item in crit_items
                    if audit_status(item) != "not_applicable"
                }
                kept_selection = {
                    "selected": [
                        item
                        for item in app_selection["selected"]
                        if str(item["id"]) in kept_ids
                    ]
                }
                summaries = triz_pipeline.solution_summaries(
                    kept_selection["selected"],
                    stage_cards_by_id,
                    unique_only=True,
                )
                targeted_attempted = True
                try:
                    new_ideas, _alt_meta = triz_pipeline.run_alternatives_recovery_stage(
                        task,
                        analysis,
                        summaries,
                        runner,
                        tmp_dir,
                        answers_text=final_answers_text,
                        edits_text=edits_prompt_text(edits),
                        max_new=wanted,
                        total_limit=max_methods,
                        attempt=max(2, int(meta_selection.get("attempts", 1)) + 1),
                        rejected_summaries=rejected_names,
                        hard_prohibitions=hard_prohibitions[:12],
                        artifact_tag="audit-alternatives",
                    )
                except triz_pipeline.PipelineCancelled:
                    raise
                except Exception:  # noqa: BLE001 — необязательный допоиск не роняет результат
                    targeted_note = (
                        "Целевой поиск альтернатив после аудита не удался; "
                        "ранее прошедшие решения сохранены."
                    )
                else:
                    merged_selection, merged_cards, added = (
                        triz_pipeline.merge_alternative_ideas(
                            selection,
                            selected_cards,
                            new_ideas,
                            cards_by_id,
                            max_total=max_methods,
                        )
                    )
                    if added <= 0:
                        targeted_note = (
                            "Целевой поиск альтернатив после аудита не добавил "
                            f"новых идей; допустимых вариантов: {admissible_count} "
                            f"из ориентира {target_variants}."
                        )
                    else:
                        old_ids = {str(item["id"]) for item in selection["selected"]}
                        new_items = [
                            item
                            for item in merged_selection["selected"]
                            if str(item["id"]) not in old_ids
                        ]
                        new_ids = {str(item["id"]) for item in new_items}
                        new_cards = [
                            card for card in merged_cards if str(card["id"]) in new_ids
                        ]
                        augmented_cards_by_id = dict(stage_cards_by_id)
                        for card in new_cards:
                            augmented_cards_by_id.setdefault(str(card["id"]), card)
                        new_selection = {"selected": new_items}
                        total_candidates += len(new_items)
                        apps_new, meta_app_new = triz_pipeline.run_application_stage(
                            effective_task,
                            analysis,
                            new_cards,
                            new_selection,
                            augmented_cards_by_id,
                            runner,
                            tmp_dir,
                            selection_fallback=selection_fallback,
                            allow_partial=True,
                            progress_callback=lambda event: self._emit_group_progress(
                                "application", event
                            ),
                        )
                        meta_application = _merge_batch_metas(
                            meta_application, meta_app_new
                        )
                        apps_new_items = apps_new["applications"]
                        new_app_ids = [str(item["id"]) for item in apps_new_items]
                        final_applications.extend(apps_new_items)
                        final_app_ids.extend(new_app_ids)
                        new_app_set = set(new_app_ids)
                        new_app_selection = {
                            "selected": [
                                item
                                for item in new_items
                                if str(item["id"]) in new_app_set
                            ]
                        }
                        new_app_cards = [
                            card for card in new_cards if str(card["id"]) in new_app_set
                        ]
                        if new_app_ids:
                            crits_new, meta_crit_new = triz_pipeline.run_critique_stage(
                                effective_task,
                                analysis,
                                new_app_cards,
                                new_app_selection,
                                apps_new,
                                augmented_cards_by_id,
                                runner,
                                tmp_dir,
                                selection_fallback=selection_fallback,
                                allow_partial=True,
                                progress_callback=lambda event: self._emit_group_progress(
                                    "critique", event
                                ),
                                original_task=task,
                                task_card=task_card.model_dump(),
                                edits=edits.model_dump() if edits is not None else {},
                                answers=answer_pairs,
                                answers_text=final_answers_text,
                            )
                            meta_critique = _merge_batch_metas(
                                meta_critique, meta_crit_new
                            )
                            crits_new_items = crits_new["critiques"]
                            new_crit_ids = [
                                str(item["id"]) for item in crits_new_items
                            ]
                            final_critiques.extend(crits_new_items)
                            final_crit_ids.extend(new_crit_ids)
                            new_crit_set = set(new_crit_ids)
                            final_selection_items.extend(
                                item
                                for item in new_app_selection["selected"]
                                if str(item["id"]) in new_crit_set
                            )
                        new_admissible = sum(
                            1
                            for item in final_critiques
                            if audit_status(item) != "not_applicable"
                        )
                        if new_admissible < target_variants:
                            targeted_note = (
                                f"После аудита допустимых вариантов: "
                                f"{new_admissible} из ориентира {target_variants}; "
                                "дополнительный поиск выполнен один раз."
                            )
                        elif targeted_attempted and alternatives_status.startswith(
                            "Недостаточно разных вариантов"
                        ):
                            alternatives_status = ""
        if targeted_note:
            alternatives_status = (
                f"{alternatives_status} {targeted_note}".strip()
                if alternatives_status
                else targeted_note
            )
        final_selection = {"selected": final_selection_items}
        applications_final = {"applications": final_applications}
        critiques_final = {"critiques": final_critiques}
        result = self._build_result(
            cards_by_id=cards_by_id,
            analysis=analysis,
            task_card=task_card,
            retrieval_public=retrieval_public,
            selection=final_selection,
            applications=applications_final,
            critiques=critiques_final,
            metas={
                "analysis": meta_analysis,
                "selection": meta_selection,
                "application": meta_application,
                "critique": meta_critique,
            },
            answers_used=answers_used,
            selection_fallback=selection_fallback,
            clarification_skipped=clarification_skipped,
            alternatives_status=alternatives_status,
            selected_total=total_candidates,
            application_dropped=total_candidates - len(final_app_ids),
            critique_dropped=len(final_app_ids) - len(final_crit_ids),
            elapsed_seconds=round(time.monotonic() - started, 3),
        )
        validate_catalog_references(result, cards_by_id)
        emit_model(ResultMessage(id=request_id, result=result))

    def _emit_group_progress(self, stage: str, event: dict[str, Any]) -> None:
        group = int(event["group"])
        groups = int(event["groups"])
        items = int(event["items"])
        if stage == "application":
            title = "Применение методов"
        else:
            title = "Критика и проверка условий"
        phase = str(event.get("phase") or "")
        if phase == "start":
            message = f"{title}: группа {group} из {groups} ({items} реш.)"
        elif phase == "retry":
            message = (
                f"{title}: группа {group} из {groups} — уточняющий запрос "
                f"{event['retry']} из {event['retries']}"
            )
        elif phase == "done":
            message = (
                f"{title}: группа {group} из {groups} — принято "
                f"{event['passed']} из {items}"
            )
        else:
            message = f"{title}: группа {group} из {groups}"
        self._emit_progress(stage, StageState.running, message)

    def _build_result(
        self,
        *,
        cards_by_id: dict[str, dict[str, Any]],
        analysis: dict[str, Any],
        task_card: TaskCard,
        retrieval_public: dict[str, Any],
        selection: dict[str, Any],
        applications: dict[str, Any],
        critiques: dict[str, Any],
        metas: dict[str, dict[str, Any]],
        answers_used: bool,
        elapsed_seconds: float,
        selection_fallback: bool = False,
        clarification_skipped: bool = False,
        alternatives_status: str = "",
        selected_total: int | None = None,
        application_dropped: int = 0,
        critique_dropped: int = 0,
    ) -> LocalAIResult:
        apps_by_id = {item["id"]: item for item in applications["applications"]}
        crits_by_id = {item["id"]: item for item in critiques["critiques"]}
        methods: list[MethodResult] = []
        for item in selection["selected"]:
            card_id = item["id"]
            origin = str(item.get("origin", "catalog"))
            if origin == "model":
                card: dict[str, Any] = {
                    "id": card_id,
                    "name": str(item["name"]),
                    "kind": str(item["kind"]),
                    "source": str(item["source"]),
                    "status": str(item["status"]),
                    "record": {},
                }
            else:
                card = cards_by_id[card_id]
            app = apps_by_id[card_id]
            crit = crits_by_id[card_id]
            extras = catalog_extras(card) if origin == "catalog" else {
                "card_conditions": [],
                "card_contraindications": [],
                "card_steps": [],
                "card_checks": [],
            }
            preliminary: dict[str, PreliminaryEstimate] = {}
            estimates = dict(app.get("preliminary_estimates") or {})
            for key, value in crit.get("preliminary_scores", {}).items():
                if estimates.get(key, {}).get("value") is None:
                    estimates[key] = value
            for criterion, estimate in estimates.items():
                if criterion not in CRITERIA or not isinstance(estimate, dict):
                    continue
                preliminary[criterion] = PreliminaryEstimate(
                    value=estimate.get("value"),
                    rationale=_short(str(estimate.get("rationale") or ""), 2000),
                )
            raw_audit = crit.get("feasibility")
            feasibility = (
                FeasibilityAudit.model_validate(raw_audit)
                if isinstance(raw_audit, dict)
                else None
            )
            methods.append(
                MethodResult(
                    id=card_id,
                    origin=origin,  # type: ignore[arg-type]
                    name=str(card["name"]),
                    kind=str(card["kind"]),
                    source=str(card["source"]),
                    status=str(card["status"]),
                    reason=_short(item["reason"], 4000),
                    questions=_limit_list(item.get("questions", []), 5),
                    triz_principles=_limit_list(app.get("triz_principles", []), 3),
                    essence=_short(str(app.get("essence") or ""), 4000),
                    steps=_limit_list(app["steps"], 30),
                    confirmed=_limit_list(app.get("confirmed", []), 30),
                    hypotheses=_limit_list(app["hypotheses"], 30),
                    data_gaps=_limit_list(app.get("data_gaps", []), 30),
                    resources=_limit_list(app.get("resources", []), 30),
                    calculations=_limit_list(app.get("calculations", []), 30),
                    pros=_limit_list(app.get("pros", []), 30),
                    cons=_limit_list(app.get("cons", []), 30),
                    risks=_limit_list(app.get("risks", []), 30),
                    limitations=_limit_list(app.get("limitations", []), 30),
                    verdict=crit["verdict"],
                    conditions_met=_limit_list(crit.get("conditions_met", []), 30),
                    conditions_unclear=_limit_list(crit.get("conditions_unclear", []), 30),
                    contraindications_triggered=_limit_list(
                        crit.get("contraindications_triggered", []), 30
                    ),
                    critique=_short(crit["critique"], 4000),
                    verification=_limit_list(crit["verification"], 30),
                    preliminary_scores=preliminary,
                    feasibility=feasibility,
                    **extras,
                )
            )
        issued_ids = [str(card_id) for card_id in retrieval_public["issued_ids"]]
        issued_set = set(issued_ids)
        top: list[RetrievalItem] = []
        for entry in retrieval_public.get("top", []):
            if entry["id"] not in issued_set:
                continue
            top.append(
                RetrievalItem(
                    rank=int(entry["rank"]),
                    id=str(entry["id"]),
                    kind=str(entry["kind"]),
                    name=_short(str(entry["name"]), 500),
                )
            )
            if len(top) >= self.request.max_cards:
                break
        stage_meta: dict[str, StageMeta] = {}
        for stage_name in ("analysis", "selection", "application", "critique"):
            meta = metas[stage_name]
            stage_meta[stage_name] = StageMeta(
                attempts=int(meta["attempts"]),
                retries=int(meta.get("retries", int(meta["attempts"]) - 1)),
                elapsed_seconds=float(meta["elapsed_seconds"]),
                recovery_attempts=int(meta.get("recovery_attempts", 0)),
                total_attempts=int(
                    meta.get("total_attempts", int(meta["attempts"]))
                ),
                batches=int(meta.get("batches", 1)),
                items_total=int(meta.get("items_total", 0)),
                items_passed=int(meta.get("items_passed", 0)),
            )
        retrieval_mode = str(retrieval_public.get("mode") or self.request.retrieval_mode)
        if retrieval_mode not in {"hybrid", "lexical", "semantic"}:
            retrieval_mode = "lexical"
        return LocalAIResult(
            task_sha256=task_digest(self.request.task),
            provider=self.request.provider,
            offline=self.request.provider is LLMProvider.local,
            answers_used=answers_used,
            analysis=self._analysis_payload(analysis, task_card),
            retrieval=RetrievalPayload(
                mode=retrieval_mode,  # type: ignore[arg-type]
                queries=_limit_list(retrieval_public["queries"], 40, text_limit=1000),
                issued_ids=issued_ids[: self.request.max_cards],
                top=top,
            ),
            methods=methods,
            stage_meta=stage_meta,  # type: ignore[arg-type]
            elapsed_seconds=elapsed_seconds,
            selection_fallback=selection_fallback,
            clarification_skipped=clarification_skipped,
            retrieval_status=_short(str(retrieval_public.get("status") or ""), 1000),
            alternatives_status=_short(alternatives_status, 1000),
            selected_total=selected_total,
            application_dropped=application_dropped,
            critique_dropped=critique_dropped,
        )

class ProviderCheckSession:
    """Минимальная проверка подключения к облачному провайдеру без данных пользователя."""

    def __init__(
        self,
        request: ProviderCheckRequest,
        *,
        runner_factory: Callable[[str, str, threading.Event], Any] | None = None,
    ) -> None:
        self.request = request
        self._runner_factory = runner_factory
        self.cancel_event = threading.Event()
        self.finished = threading.Event()
        self.runner: Any = None

    def cancel(self) -> None:
        self.cancel_event.set()
        runner = self.runner
        if runner is not None and hasattr(runner, "cancel"):
            try:
                runner.cancel()
            except Exception:  # noqa: BLE001, S110 — отмена не должна падать
                pass

    def run(self) -> None:
        try:
            key = (
                self.request.api_key.get_secret_value().strip()
                if self.request.api_key is not None
                else ""
            )
            if not key:
                raise triz_pipeline.LLMError(
                    f"{PROVIDER_LABELS[self.request.provider]}: не задан ключ API."
                )
            if self._runner_factory is not None:
                runner = self._runner_factory(
                    self.request.provider.value, key, self.cancel_event
                )
            else:
                runner = triz_api_runner.ApiChatRunner(
                    provider=self.request.provider.value,
                    api_key=key,
                    model=self.request.model,
                    timeout=triz_api_runner.CHECK_TIMEOUT,
                    cancel_event=self.cancel_event,
                    session_id=f"check-{self.request.id}",
                )
            self.runner = runner
            message = runner.check_connection()
            emit_model(
                ProviderCheckMessage(
                    id=self.request.id,
                    provider=self.request.provider,
                    ok=True,
                    message=_short(str(message), 1000) or "Подключение подтверждено.",
                )
            )
        except triz_pipeline.PipelineCancelled:
            emit_model(CancelledMessage(id=self.request.id))
        except triz_pipeline.LLMError as exc:
            emit_model(
                ProviderCheckMessage(
                    id=self.request.id,
                    provider=self.request.provider,
                    ok=False,
                    message=_short(str(exc), 1000) or "Подключение не подтверждено.",
                )
            )
        except ValueError as exc:
            emit_model(
                ProviderCheckMessage(
                    id=self.request.id,
                    provider=self.request.provider,
                    ok=False,
                    message=_short(
                        f"Некорректные параметры проверки подключения: {exc}", 1000
                    ),
                )
            )
        except Exception as exc:  # noqa: BLE001 — граница процесса: без эха секрета
            emit_model(
                ProviderCheckMessage(
                    id=self.request.id,
                    provider=self.request.provider,
                    ok=False,
                    message=_short(
                        f"Внутренняя ошибка проверки подключения: {type(exc).__name__}", 1000
                    ),
                )
            )
        finally:
            self.finished.set()


class ModelListSession:
    """Загрузка списка доступных моделей облачного провайдера по ключу."""

    def __init__(
        self,
        request: ModelsRequest,
        *,
        runner_factory: Callable[[str, str, threading.Event], Any] | None = None,
    ) -> None:
        self.request = request
        self._runner_factory = runner_factory
        self.cancel_event = threading.Event()
        self.finished = threading.Event()
        self.runner: Any = None

    def cancel(self) -> None:
        self.cancel_event.set()
        runner = self.runner
        if runner is not None and hasattr(runner, "cancel"):
            try:
                runner.cancel()
            except Exception:  # noqa: BLE001, S110 — отмена не должна падать
                pass

    def run(self) -> None:
        key = ""
        try:
            key = (
                self.request.api_key.get_secret_value().strip()
                if self.request.api_key is not None
                else ""
            )
            if not key:
                raise triz_pipeline.LLMError(
                    f"{PROVIDER_LABELS[self.request.provider]}: не задан ключ API."
                )
            if self._runner_factory is not None:
                runner = self._runner_factory(
                    self.request.provider.value, key, self.cancel_event
                )
            else:
                runner = triz_api_runner.ApiChatRunner(
                    provider=self.request.provider.value,
                    api_key=key,
                    timeout=triz_api_runner.CHECK_TIMEOUT,
                    cancel_event=self.cancel_event,
                    session_id=f"models-{self.request.id}",
                )
            self.runner = runner
            raw_models = runner.list_models()
            models = [
                ModelInfo(
                    id=str(entry.get("id", "")),
                    name=str(entry.get("name") or ""),
                )
                for entry in raw_models
                if isinstance(entry, dict)
            ]
            emit_model(
                ModelsMessage(
                    id=self.request.id,
                    provider=self.request.provider,
                    ok=True,
                    message=f"Доступно моделей: {len(models)}.",
                    models=models,
                )
            )
        except triz_pipeline.PipelineCancelled:
            emit_model(CancelledMessage(id=self.request.id))
        except triz_pipeline.LLMError as exc:
            text = str(exc)
            if key:
                text = text.replace(key, "***")
            emit_model(
                ModelsMessage(
                    id=self.request.id,
                    provider=self.request.provider,
                    ok=False,
                    message=_short(text, 1000) or "Не удалось загрузить модели.",
                )
            )
        except ValueError as exc:
            text = str(exc)
            if key:
                text = text.replace(key, "***")
            emit_model(
                ModelsMessage(
                    id=self.request.id,
                    provider=self.request.provider,
                    ok=False,
                    message=_short(
                        f"Некорректный ответ списка моделей: {text}", 1000
                    ),
                )
            )
        except Exception as exc:  # noqa: BLE001 — граница процесса: без эха секрета
            emit_model(
                ModelsMessage(
                    id=self.request.id,
                    provider=self.request.provider,
                    ok=False,
                    message=_short(
                        f"Внутренняя ошибка загрузки моделей: {type(exc).__name__}", 1000
                    ),
                )
            )
        finally:
            self.finished.set()


def parse_client_message(
    line: str,
) -> (
    AnalyzeRequest
    | AnswersRequest
    | ContinueRequest
    | CancelRequest
    | ProviderCheckRequest
    | ModelsRequest
):
    data = json.loads(line)
    if not isinstance(data, dict):
        raise TypeError("ожидался JSON-объект")
    message_type = data.get("type")
    if message_type == "analyze":
        return AnalyzeRequest.model_validate(data)
    if message_type == "answers":
        return AnswersRequest.model_validate(data)
    if message_type == "continue":
        return ContinueRequest.model_validate(data)
    if message_type == "cancel":
        return CancelRequest.model_validate(data)
    if message_type == "check":
        return ProviderCheckRequest.model_validate(data)
    if message_type == "models":
        return ModelsRequest.model_validate(data)
    raise ValueError(f"неизвестный тип сообщения: {message_type!r}")


def _redact_secrets(line: str, text: str) -> str:
    """Не допустить эхо ключа API в сообщении об ошибке валидации."""
    try:
        data = json.loads(line)
    except (json.JSONDecodeError, ValueError):
        return text
    if isinstance(data, dict):
        secret = data.get("api_key")
        if isinstance(secret, str) and secret:
            text = text.replace(secret, "***")
    return text


def _parse_error_detail(line: str, exc: Exception) -> str:
    """Безопасное описание ошибки разбора без input_value (там мог быть ключ)."""
    if isinstance(exc, ValidationError):
        parts: list[str] = []
        for error in exc.errors(include_input=False, include_url=False):
            loc = ".".join(str(item) for item in error.get("loc", ()))
            msg = str(error.get("msg", "ошибка проверки"))
            parts.append(f"{loc}: {msg}" if loc else msg)
        text = "; ".join(parts) or "ошибка проверки"
    else:
        text = str(exc)
    return _redact_secrets(line, text)


def _message_id(line: str) -> str:
    try:
        data = json.loads(line)
    except (json.JSONDecodeError, ValueError):
        return "unknown"
    if isinstance(data, dict) and data.get("id"):
        return _short(str(data["id"]), 80)
    return "unknown"


def _configure_stdio() -> None:
    if hasattr(sys.stdin, "reconfigure"):
        sys.stdin.reconfigure(encoding="utf-8", errors="replace")
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace", newline="\n")
    if hasattr(sys.stderr, "reconfigure"):
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")


def main() -> int:
    _configure_stdio()
    session: WorkerSession | ProviderCheckSession | ModelListSession | None = None
    thread: threading.Thread | None = None
    for raw in sys.stdin:
        line = raw.strip()
        if not line:
            continue
        try:
            message = parse_client_message(line)
        except (json.JSONDecodeError, ValidationError, ValueError, TypeError) as exc:
            detail = _parse_error_detail(line, exc)
            emit_model(
                ErrorMessage(
                    id=_message_id(line),
                    code="validation",
                    message=_short(f"Некорректное сообщение: {detail}", MAX_ERROR_CHARS),
                )
            )
            continue
        if isinstance(message, AnalyzeRequest):
            if session is not None and not session.finished.is_set():
                emit_model(
                    ErrorMessage(
                        id=message.id,
                        code="busy",
                        message=(
                            "Уже выполняется запрос (анализ или проверка подключения); "
                            "параллельный запуск запрещён"
                        ),
                    )
                )
                continue
            session = WorkerSession(message)
            # До старта потока и возврата к блокирующему чтению stdin готовим
            # e5/импорты поиска в главном потоке (только для hybrid/semantic).
            session.prepare_search_dependencies()
            thread = threading.Thread(target=session.run, name="local-ai-job", daemon=True)
            thread.start()
        elif isinstance(message, ProviderCheckRequest):
            if session is not None and not session.finished.is_set():
                emit_model(
                    ErrorMessage(
                        id=message.id,
                        code="busy",
                        message=(
                            "Уже выполняется запрос (анализ или проверка подключения); "
                            "параллельный запуск запрещён"
                        ),
                    )
                )
                continue
            session = ProviderCheckSession(message)
            thread = threading.Thread(
                target=session.run, name="provider-check-job", daemon=True
            )
            thread.start()
        elif isinstance(message, ModelsRequest):
            if session is not None and not session.finished.is_set():
                emit_model(
                    ErrorMessage(
                        id=message.id,
                        code="busy",
                        message=(
                            "Уже выполняется запрос (анализ, проверка или загрузка моделей); "
                            "параллельный запуск запрещён"
                        ),
                    )
                )
                continue
            session = ModelListSession(message)
            thread = threading.Thread(target=session.run, name="model-list-job", daemon=True)
            thread.start()
        elif isinstance(message, AnswersRequest):
            if (
                not isinstance(session, WorkerSession)
                or session.finished.is_set()
                or message.id != session.request.id
            ):
                emit_model(
                    ErrorMessage(
                        id=message.id,
                        code="validation",
                        message="Уточнения не ожидаются для этого запуска",
                    )
                )
            elif not session.provide_answers(
                message.answers,
                round_no=message.round,
                finish=message.finish,
                user_edits=message.user_edits,
            ):
                emit_model(
                    ErrorMessage(
                        id=message.id,
                        code="validation",
                        message="Ответы не соответствуют заданным вопросам, раунду или слишком велики",
                    )
                )
        elif isinstance(message, ContinueRequest):
            if (
                not isinstance(session, WorkerSession)
                or session.finished.is_set()
                or message.id != session.request.id
            ):
                emit_model(
                    ErrorMessage(
                        id=message.id,
                        code="validation",
                        message="Продолжение не ожидается для этого запуска",
                    )
                )
            elif not session.provide_continue(
                round_no=message.round,
                finish=message.finish,
                user_edits=message.user_edits,
            ):
                emit_model(
                    ErrorMessage(
                        id=message.id,
                        code="validation",
                        message="Продолжение относится к другому раунду или запуск уже завершён",
                    )
                )
        elif isinstance(message, CancelRequest):
            if session is None or session.finished.is_set():
                emit_model(CancelledMessage(id=message.id))
            elif message.id != session.request.id:
                emit_model(
                    ErrorMessage(
                        id=message.id,
                        code="validation",
                        message="Отмена относится к другому запуску",
                    )
                )
            else:
                session.cancel()
    if session is not None and not session.finished.is_set():
        session.cancel()
    if thread is not None:
        thread.join(timeout=10)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

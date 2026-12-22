#!/usr/bin/env python3
"""Безdependency-бюджетирование контекста локальной llama.cpp/Qwen.

Модуль не импортирует проектные пакеты и нужен для preflight-проверки
промпта до запуска llama-cli. Он считает токены через llama-tokenize.exe
(если доступен), оставляет запас на chat template и max_tokens стадии, а при
отсутствии/ошибке токенизатора использует консервативную оценку по символам.
"""

from __future__ import annotations

import math
import re
from dataclasses import dataclass
from pathlib import Path

DEFAULT_CONTEXT_SIZE = 8192
CHAT_TEMPLATE_RESERVE_TOKENS = 256
TOKENIZER_TIMEOUT_SECONDS = 30.0
FALLBACK_CHARS_PER_TOKEN = 2.0
TOKENIZER_NAME = "llama-tokenize.exe"

_TOKEN_COUNT_RE = re.compile(r"Total number of tokens:\s*(\d+)", re.IGNORECASE)
_OVERFLOW_RE = re.compile(
    r"(?:request\s*\(\s*(\d+)\s*tokens?\s*\)\s*exceeds\s+the\s+available\s+context\s+size\s*\(\s*(\d+)\s*tokens?\s*\)"
    r"|exceeds?\s+the\s+available\s+context\s+size"
    r"|context\s+(?:size|window)\s+(?:is\s+)?exceed(?:ed)?"
    r"|prompt\s+(?:is\s+)?too\s+long"
    r"|n_ctx\s*=\s*\d+.*exceed)",
    re.IGNORECASE,
)


@dataclass(frozen=True)
class TokenCount:
    tokens: int
    method: str  # "tokenizer" | "conservative"
    tokenizer_used: bool
    tokenizer_status: str = "ok"


@dataclass(frozen=True)
class BudgetDecision:
    stage: str
    prompt_tokens: int
    output_tokens: int
    template_reserve: int
    context_size: int
    total_tokens: int
    available_prompt_tokens: int
    fits: bool
    tokenizer_used: bool
    method: str
    tokenizer_status: str = "ok"


class ContextOverflowError(RuntimeError):
    """Типизированное переполнение контекста локальной модели (безопасный текст)."""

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
        super().__init__(message)
        self.stage = stage
        self.prompt_tokens = int(prompt_tokens)
        self.output_tokens = int(output_tokens)
        self.template_reserve = int(template_reserve)
        self.context_size = int(context_size)
        self.tokenizer_used = bool(tokenizer_used)
        self.tokenizer_status = tokenizer_status
        self.total_tokens = int(prompt_tokens) + int(output_tokens) + int(template_reserve)
        self.available_prompt_tokens = max(
            0, int(context_size) - int(output_tokens) - int(template_reserve)
        )


def tokenizer_path_for(
    llama_cli: Path | str, explicit: Path | str | None = None
) -> Path:
    """Соседний llama-tokenize.exe рядом с llama-cli.exe или явный путь."""
    if explicit is not None:
        return Path(explicit)
    return Path(llama_cli).with_name(TOKENIZER_NAME)


def estimate_tokens_conservative(text: str) -> int:
    """Консервативная оценка без токенизатора: не меньше реального числа токенов.

    Для русского/JSON-текста берётся заведомо низкая плотность 2 символа на
    токен; это может завышать оценку, но не пропускает переполнение молча.
    """
    return max(1, math.ceil(len(str(text or "")) / FALLBACK_CHARS_PER_TOKEN))


def parse_token_count(output: str) -> int | None:
    """Извлечь число токенов из вывода llama-tokenize --show-count."""
    matches = _TOKEN_COUNT_RE.findall(str(output or ""))
    if not matches:
        return None
    try:
        value = int(matches[-1])
    except ValueError:
        return None
    return value if value >= 0 else None


def tokenize_command(
    tokenizer_path: Path | str,
    model_path: Path | str,
    prompt_file: Path | str,
) -> list[str]:
    """Команда llama-tokenize: промпт передаётся файлом, без текста в argv."""
    return [
        str(tokenizer_path),
        "-m",
        str(model_path),
        "-f",
        str(prompt_file),
        "--ids",
        "--show-count",
        "--log-disable",
    ]


def detect_context_overflow_output(stdout: str, stderr: str) -> tuple[int, int] | None:
    """Найти в stdout/stderr llama-cli сообщение о переполнении контекста.

    Возвращает (request_tokens, context_size) при явном совпадении или (0, 0)
    при общем сообщении о переполнении; None, если признаков нет.
    """
    text = f"{stdout or ''}\n{stderr or ''}"
    match = _OVERFLOW_RE.search(text)
    if match is None:
        return None
    if match.group(1) and match.group(2):
        try:
            return int(match.group(1)), int(match.group(2))
        except ValueError:
            return 0, 0
    return 0, 0


def build_budget_decision(
    *,
    stage: str,
    prompt_tokens: int,
    output_tokens: int,
    context_size: int = DEFAULT_CONTEXT_SIZE,
    template_reserve: int = CHAT_TEMPLATE_RESERVE_TOKENS,
    tokenizer_used: bool = False,
    method: str = "",
    tokenizer_status: str = "ok",
) -> BudgetDecision:
    prompt_value = max(0, int(prompt_tokens))
    output_value = max(0, int(output_tokens))
    context_value = max(1, int(context_size))
    reserve_value = max(0, int(template_reserve))
    available = context_value - output_value - reserve_value
    total = prompt_value + output_value + reserve_value
    return BudgetDecision(
        stage=stage,
        prompt_tokens=prompt_value,
        output_tokens=output_value,
        template_reserve=reserve_value,
        context_size=context_value,
        total_tokens=total,
        available_prompt_tokens=max(0, available),
        fits=available >= 0 and prompt_value <= available,
        tokenizer_used=bool(tokenizer_used),
        method=method or ("tokenizer" if tokenizer_used else "conservative"),
        tokenizer_status=tokenizer_status,
    )


def format_overflow_message(decision: BudgetDecision) -> str:
    """Понятная русская диагностика без путей, текста задачи и сырого вывода."""
    tokenizer_note = ""
    if not decision.tokenizer_used:
        status = decision.tokenizer_status or "недоступен"
        if status == "missing":
            tokenizer_note = " (токенизатор недоступен; использована консервативная оценка)"
        else:
            tokenizer_note = (
                " (токенизатор недоступен или завершился ошибкой; "
                "использована консервативная оценка)"
            )
    return (
        f"Запрос стадии {decision.stage or 'llm'} не помещается в контекст локальной модели: "
        f"нужно не менее {decision.total_tokens} токенов "
        f"(промпт {decision.prompt_tokens} + резерв ответа {decision.output_tokens} "
        f"+ запас шаблона {decision.template_reserve}), доступно {decision.context_size}; "
        f"для промпта остаётся {decision.available_prompt_tokens} токенов. "
        "Сократите текст задачи/уточнений или число методов; контекст модели не увеличивается."
        f"{tokenizer_note}"
    )


def overflow_error_for(decision: BudgetDecision) -> ContextOverflowError:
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

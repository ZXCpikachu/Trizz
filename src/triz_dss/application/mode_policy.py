"""Логика выбора режима анализа по аппаратным возможностям.

Правило (23.12.2026): локальная модель выбирается по умолчанию только при
доступной и совместимой CUDA и достаточных ресурсах; иначе — облачный режим,
только если он уже явно выбран/настроен пользователем, а без него —
детерминированный режим «Без ИИ». Молчаливая подмена и отправка данных в
облако без согласия запрещены; сохранённый явный выбор пользователя
сохраняется, а при недоступности показывается предупреждение.
"""

from __future__ import annotations

from dataclasses import dataclass

from triz_dss.application.local_ai import LLMProvider
from triz_dss.infrastructure.hardware import HardwareReport, HardwareStatus

MODE_AI = "ai"
MODE_NO_AI = "no_ai"


@dataclass(frozen=True)
class ModeDecision:
    mode: str
    provider: LLMProvider | None
    reason: str
    warning: str = ""
    applied_default: bool = False

    @property
    def uses_cloud(self) -> bool:
        return self.mode == MODE_AI and self.provider not in {
            None,
            LLMProvider.local,
        }


def cloud_provider_configured(
    provider: LLMProvider | str | None,
    *,
    key_available: bool = False,
) -> bool:
    """Настроен ли облачный провайдер (выбран провайдер и есть ключ)."""
    try:
        value = LLMProvider(provider) if provider is not None else None
    except ValueError:
        return False
    return value in {LLMProvider.opencode_go, LLMProvider.deepseek} and key_available


def choose_default_mode(
    report: HardwareReport,
    *,
    saved_mode: str | None = None,
    saved_provider: LLMProvider | None = None,
    cloud_provider: LLMProvider | None = None,
    cloud_configured: bool = False,
    cloud_allowed: bool = False,
) -> ModeDecision:
    """Выбрать режим с учётом явного выбора пользователя и оборудования."""
    if saved_mode == MODE_NO_AI:
        return ModeDecision(
            MODE_NO_AI,
            None,
            "Сохранён явный выбор пользователя: детерминированный режим «Без ИИ».",
            applied_default=False,
        )
    if saved_mode == MODE_AI:
        provider = saved_provider or LLMProvider.local
        warning = ""
        if provider is LLMProvider.local:
            if not report.local_available:
                warning = (
                    f"Сохранён локальный режим, но он недоступен: "
                    f"{report.status_text}. Доступны «Без ИИ» и настройка облачного "
                    "провайдера; автоматическая подмена не выполняется."
                )
            else:
                warning = report.local_cpu_warning()
        elif not cloud_configured:
            warning = (
                "Сохранён облачный режим, но ключ API не настроен; "
                "автоматическая смена провайдера не выполняется."
            )
        if provider is LLMProvider.local:
            reason = "Сохранён явный выбор пользователя: локальный режим."
        else:
            reason = "Сохранён явный выбор пользователя: облачный режим."
        return ModeDecision(
            MODE_AI,
            provider,
            reason,
            warning,
            applied_default=False,
        )

    if report.default_local_allowed:
        return ModeDecision(
            MODE_AI,
            LLMProvider.local,
            "CUDA доступна, оборудование совместимо, локальная модель установлена.",
            applied_default=True,
        )
    if cloud_allowed and cloud_configured and cloud_provider in {
        LLMProvider.opencode_go,
        LLMProvider.deepseek,
    }:
        return ModeDecision(
            MODE_AI,
            cloud_provider,
            "Локальная модель по умолчанию недоступна; выбран разрешённый "
            "пользователем настроенный облачный провайдер.",
            applied_default=True,
        )
    if report.status is HardwareStatus.CUDA_AVAILABLE and not report.model_size_ok:
        reason = (
            "CUDA доступна, но файл модели не прошёл проверку размера; "
            "выбран детерминированный режим «Без ИИ»."
        )
    else:
        reason = (
            f"Локальная модель по умолчанию недоступна ({report.status_text}); "
            "облачный провайдер не настроен или не разрешён — выбран "
            "детерминированный режим «Без ИИ»."
        )
    return ModeDecision(
        MODE_NO_AI,
        None,
        reason,
        applied_default=True,
    )

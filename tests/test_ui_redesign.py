"""Регрессионные проверки переработанного интерфейса и аппаратного выбора режима."""

from __future__ import annotations

from typing import Any

import pytest
from local_ai_helpers import (
    PH1_NAME,
    TASK,
    make_clarification,
    make_result,
)
from PySide6.QtCore import QObject, Signal
from PySide6.QtWidgets import QFrame, QGroupBox, QTabWidget, QToolButton, QWidget

from triz_dss.application.local_ai import (
    LLMProvider,
    LocalAIStage,
    ProgressMessage,
    ResultMessage,
    RuntimeStatus,
    StageState,
)
from triz_dss.infrastructure.credentials import CredentialStore
from triz_dss.infrastructure.hardware import HardwareReport, HardwareStatus
from triz_dss.infrastructure.preferences import load_preferences, save_analysis_mode
from triz_dss.main import MainWindow
from triz_dss.ui.local_ai import LocalAITab


class FakeBackend(QObject):
    progress = Signal(object)
    task_card = Signal(object)
    clarification = Signal(object)
    result = Signal(object)
    error = Signal(object)
    cancelled = Signal(object)
    provider_check = Signal(object)
    finished = Signal()

    def __init__(self, report: HardwareReport | None = None) -> None:
        super().__init__()
        self.busy = False
        self.started: list[tuple[str, str, dict[str, Any]]] = []
        self.report = report
        self.cancel_calls = 0

    def availability(self, provider: LLMProvider = LLMProvider.local, retrieval_mode: str = "hybrid") -> RuntimeStatus:
        return RuntimeStatus(available=True, message="Локальный ИИ доступен (фейк).")

    def refresh_availability(self, provider: LLMProvider = LLMProvider.local, retrieval_mode: str = "hybrid") -> RuntimeStatus:
        return self.availability(provider, retrieval_mode)

    def hardware_report(self, *, refresh: bool = False) -> HardwareReport | None:
        return self.report

    def start_analysis(self, request_id: str, task: str, **kwargs: Any) -> None:
        self.busy = True
        self.started.append((request_id, task, kwargs))

    def cancel(self) -> None:
        self.cancel_calls += 1
        self.busy = False

    def shutdown(self) -> None:
        pass


def _report(
    status: HardwareStatus,
    *,
    cuda: bool,
    local_available: bool = True,
) -> HardwareReport:
    return HardwareReport(
        system="linux",
        cpu_count=8,
        ram_mb=16384,
        backend_available=True,
        model_present=True,
        model_size_ok=True,
        cuda_available=cuda,
        status=status,
        status_text={
            HardwareStatus.CUDA_AVAILABLE: "GPU-ускорение CUDA доступно",
            HardwareStatus.CPU_ONLY: "Доступен только CPU",
            HardwareStatus.INSUFFICIENT_VRAM: "Недостаточно видеопамяти",
            HardwareStatus.MODEL_MISSING: "Локальная модель не установлена",
            HardwareStatus.BACKEND_UNAVAILABLE: "Бэкенд недоступен",
        }[status],
        cuda_reason="" if cuda else "CUDA недоступна",
        gpu_name="NVIDIA GeForce RTX 4060" if cuda else "",
        vram_mb=8188 if cuda else None,
        driver_version="560.94" if cuda else "",
    )


def test_ai_result_summary_cards_table_and_technical_toggle(qtbot: Any) -> None:
    backend = FakeBackend()
    holder = {"text": TASK}
    tab = LocalAITab(lambda: holder["text"], backend=backend)
    qtbot.addWidget(tab)
    tab.start_analysis()
    request_id = backend.started[-1][0]
    tab._on_progress(
        ProgressMessage(
            id=request_id,
            stage=LocalAIStage.analysis,
            state=StageState.running,
            message="Разбор задачи",
        )
    )
    assert "Завершено этапов:" in tab.progress_steps.text()
    assert "текущая операция" in tab.progress_steps.text()
    result = make_result(task=TASK)
    backend.result.emit(ResultMessage(id=request_id, result=result))

    assert tab._current_result is result
    assert not tab.summary_strip.isHidden()
    assert tab.summary_values["total"].text() == "2"
    assert tab.summary_values["status"].text() == "Завершён"
    assert result.analysis.goal[:20] in tab.summary_values["goal"].text()

    table = tab.comparison_table
    assert table.columnCount() == 10
    assert table.rowCount() == 2
    headers = [table.horizontalHeaderItem(i).text() for i in range(10)]
    assert headers == [
        "Метод решения",
        "Статус применимости",
        "Соответствие цели",
        "Реализуемость",
        "Эффективность",
        "Ресурсоёмкость",
        "Сложность",
        "Риски",
        "Итоговая оценка",
        "Полнота оценки",
    ]
    # Неизвестные значения показываются прочерком, а не нулём.
    assert table.item(0, 8).text() == "—"
    assert table.item(0, 2).text() == "—"
    assert "неполная" in table.item(0, 9).text()

    tab.comparison_search.setText(PH1_NAME[:18])
    hidden = {
        table.item(row, 0).text()
        for row in range(table.rowCount())
        if table.isRowHidden(row)
    }
    assert len(hidden) == 1
    tab.comparison_search.clear()

    assert tab.analysis_label.isHidden()
    assert not tab.technical_toggle.isHidden()
    tab.technical_toggle.click()
    assert not tab.analysis_label.isHidden()
    assert tab.technical_toggle.text() == "Скрыть технические сведения"
    tab.technical_toggle.click()
    assert tab.analysis_label.isHidden()

    for method_id in ("PH-001", "PH-002"):
        badge = tab._status_badges[method_id]
        assert "Статус применимости" in badge.text()
        assert not badge.isHidden()
        brief = tab._method_briefs[method_id].text()
        assert "Принцип действия" in brief
        assert "Обоснование выбора" in brief
        assert "Способ проверки" in brief
    card = tab._method_cards["PH-001"]
    detail_tabs = card.findChild(QTabWidget, "methodDetailsTabs")
    assert detail_tabs is not None
    assert detail_tabs.count() == 4
    assert [detail_tabs.tabText(i) for i in range(4)] == [
        "Решение",
        "Условия и ресурсы",
        "Проверка",
        "Оценки",
    ]
    assert detail_tabs.currentIndex() == 0
    assert len(card.findChildren(QFrame, "detailCard")) >= 3
    # Служебный аудит и критика модели по умолчанию свёрнуты, а не стеной текста.
    toggles = [
        button
        for button in card.findChildren(QToolButton)
        if button.objectName() == "detailToggle"
    ]
    assert toggles and not toggles[0].isChecked()


def test_ai_settings_are_grouped_and_show_hardware_warning(
    qtbot: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.delenv("OPENCODE_GO_API_KEY", raising=False)
    monkeypatch.delenv("DEEPSEEK_API_KEY", raising=False)
    report = _report(HardwareStatus.CPU_ONLY, cuda=False)
    backend = FakeBackend(report)
    tab = LocalAITab(lambda: TASK, backend=backend)
    qtbot.addWidget(tab)
    tab._on_hardware_report(report)
    assert "Доступен только CPU" in tab.hardware_summary.text()
    assert "Облачный провайдер не настроен" in tab.hardware_details.text()
    assert not tab.local_cpu_warning.isHidden()
    assert "GPU-ускорение CUDA недоступно" in tab.local_cpu_warning.text()
    assert "При запуске модели на процессоре время анализа может значительно увеличиться" in tab.local_cpu_warning.text()
    titles = {box.title() for box in tab.settings_widget.findChildren(QGroupBox)}
    assert {
        "Режим работы",
        "Облачные провайдеры",
        "Локальные модели и аппаратная совместимость",
        "Дополнительные параметры",
        "Проверка компонентов",
    } <= titles
    index = tab.provider_combo.findData(LLMProvider.opencode_go.value)
    tab.provider_combo.setCurrentIndex(index)
    assert not tab.cloud_box.isHidden()
    assert not tab.cloud_group.isHidden()


def test_main_window_sidebar_toggle_and_settings_groups(qtbot: Any) -> None:
    window = MainWindow()
    qtbot.addWidget(window)
    window.show()
    assert not window.left_panel.isHidden()
    window.sidebar_toggle.click()
    assert window.left_panel.isHidden()
    assert window.sidebar_toggle.text() == "Показать панель"
    assert window.splitter.count() == 2
    window.sidebar_toggle.click()
    assert not window.left_panel.isHidden()
    assert window.sidebar_toggle.text() == "Скрыть панель"

    titles = {box.title() for box in window.findChildren(QGroupBox)}
    assert {
        "Параметры противоречия ТРИЗ",
        "Режим оценки и веса критериев",
        "Пороги применимости и сопоставления",
        "Сохранение настроек",
    } <= titles
    assert "Сумма весов критериев" in window.weights_sum_label.text()
    for field in window.weight_fields.values():
        field.setValue(0)
    assert "Некорректно" in window.weights_sum_label.text()
    window.reset_all_settings()
    assert "Сумма весов критериев" in window.weights_sum_label.text()
    assert "Некорректно" not in window.weights_sum_label.text()
    assert window.threshold_field.value() == pytest.approx(0.5)
    assert window.fuzzy_threshold_field.value() == pytest.approx(0.85)


def test_embedded_result_hides_status_strip_and_progress(qtbot: Any) -> None:
    from PySide6.QtWidgets import QLabel

    backend = FakeBackend()
    holder = {"text": TASK}
    notice = QLabel("")
    tab = LocalAITab(
        lambda: holder["text"],
        backend=backend,
        embedded=True,
        notice_label=notice,
    )
    qtbot.addWidget(tab)
    tab.start_analysis()
    request_id = backend.started[-1][0]
    assert not tab.progress_widget.isHidden()
    backend.result.emit(ResultMessage(id=request_id, result=make_result(task=TASK)))
    assert tab.result_box.isHidden() is False
    assert tab.progress_widget.isHidden()
    assert tab.notice.isHidden()
    assert tab.notice.text() == ""
    # Новый запуск снова показывает прогресс и служебные сообщения.
    backend.busy = False
    backend.finished.emit()
    tab.start_analysis()
    assert not tab.progress_widget.isHidden()


def test_main_window_has_no_top_banner(qtbot: Any) -> None:
    window = MainWindow()
    qtbot.addWidget(window)
    window.show()
    assert window.findChild(QWidget, "banner") is None
    labels = [label.text() for label in window.findChildren(type(window.db_badge))]
    assert "ТРИЗ  /  DSS" not in labels
    assert window.sidebar_toggle.objectName() == "sidebarToggle"
    assert window.db_badge.text() in {"Локальная база", "Демо-режим"}


def test_clarification_questions_are_grouped_into_readable_cards(qtbot: Any) -> None:
    backend = FakeBackend()
    holder = {"text": TASK}
    tab = LocalAITab(lambda: holder["text"], backend=backend)
    qtbot.addWidget(tab)
    tab.show()
    tab.start_analysis()
    request_id = backend.started[-1][0]
    tab._on_clarification(make_clarification(request_id))
    assert not tab.clarification_box.isHidden()
    cards = tab.clarification_methods.findChildren(QFrame, "clarificationCard")
    assert len(cards) == 2
    assert len(cards[0].findChildren(QFrame, "clarificationQuestionRow")) == 2
    assert len(cards[1].findChildren(QFrame, "clarificationQuestionRow")) == 1
    method_labels = [
        label.text()
        for label in tab.clarification_methods.findChildren(
            type(tab.question_label), "clarificationMethod"
        )
    ]
    assert PH1_NAME in method_labels
    question_labels = [
        label.text()
        for label in tab.clarification_methods.findChildren(
            type(tab.question_label), "clarificationQuestion"
        )
    ]
    assert len(question_labels) == 3
    assert question_labels[0].startswith("1. ") and "Труба стальная?" in question_labels[0]
    assert not any("Вопрос модели:" in text for text in question_labels)
    radios = tab.clarification_methods.findChildren(
        type(tab._answer_choices[0][3]), "answerRadio"
    )
    assert len(radios) == 9
    assert all(choice[5].isChecked() for choice in tab._answer_choices)
    assert tab.question_progress.objectName() == "clarificationMeta"
    assert tab.continue_button.objectName() == "primary"
    assert tab.finish_button.property("variant") == "secondary"
    notes = tab.clarification_box.findChildren(type(tab.question_label), "clarificationNote")
    assert notes and "сразу все" in notes[0].text()


def test_design_system_is_centralized_and_cross_platform() -> None:
    from triz_dss.style import COLORS, FONT_FAMILIES, STYLE

    assert "Segoe UI" in FONT_FAMILIES
    assert "DejaVu Sans" in FONT_FAMILIES and "Noto Sans" in FONT_FAMILIES
    for family in FONT_FAMILIES:
        assert family in STYLE
    for selector in (
        "#summaryStrip",
        "#statCard",
        "#comparisonTable",
        "#statusBadge",
        "#hardwareSummary",
        "#methodBrief",
        "QPushButton#primary",
        "QCheckBox::indicator",
        "QCheckBox::indicator:checked",
        "QRadioButton::indicator:checked",
    ):
        assert selector in STYLE
    assert "check.svg" in STYLE
    assert "radio-checked.svg" in STYLE
    assert COLORS["primary"] in STYLE
    assert COLORS["green"] in STYLE and COLORS["yellow"] in STYLE and COLORS["red"] in STYLE


def test_hardware_report_selects_default_mode_without_silent_cloud(
    qtbot: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.delenv("OPENCODE_GO_API_KEY", raising=False)
    monkeypatch.delenv("DEEPSEEK_API_KEY", raising=False)
    window = MainWindow()
    qtbot.addWidget(window)
    window._apply_hardware_report(_report(HardwareStatus.CPU_ONLY, cuda=False))
    assert window.mode_combo.currentData() == "no_ai"
    assert "Без ИИ" in window.notice.text()
    assert load_preferences().analysis_mode is None

    ready = MainWindow()
    qtbot.addWidget(ready)
    ready._apply_hardware_report(_report(HardwareStatus.CUDA_AVAILABLE, cuda=True))
    assert ready.mode_combo.currentData() == "ai"
    assert ready.local_ai.provider_combo.currentData() == LLMProvider.local.value


def test_saved_choice_is_preserved_and_warned(
    qtbot: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.delenv("OPENCODE_GO_API_KEY", raising=False)
    monkeypatch.delenv("DEEPSEEK_API_KEY", raising=False)
    save_analysis_mode("ai")
    window = MainWindow()
    qtbot.addWidget(window)
    window._apply_hardware_report(_report(HardwareStatus.CPU_ONLY, cuda=False))
    assert window.mode_combo.currentData() == "ai"
    assert window.local_ai.provider_combo.currentData() == LLMProvider.local.value
    assert "при запуске модели на процессоре" in window.notice.text().lower()


def test_saved_cloud_preference_without_key_warns_instead_of_silent_switch(
    qtbot: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.delenv("OPENCODE_GO_API_KEY", raising=False)
    monkeypatch.delenv("DEEPSEEK_API_KEY", raising=False)
    store = CredentialStore()
    store.save_selected_provider(LLMProvider.deepseek)
    window = MainWindow()
    qtbot.addWidget(window)
    window._apply_hardware_report(_report(HardwareStatus.CPU_ONLY, cuda=False))
    assert window.mode_combo.currentData() == "ai"
    assert window.local_ai.provider_combo.currentData() == LLMProvider.deepseek.value
    assert "ключ API" in window.notice.text()


def test_configured_cloud_is_used_when_user_already_selected_it(
    qtbot: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.delenv("OPENCODE_GO_API_KEY", raising=False)
    monkeypatch.delenv("DEEPSEEK_API_KEY", raising=False)
    store = CredentialStore()
    store.save(LLMProvider.opencode_go, "GO_TEST_KEY_1")
    store.save_selected_provider(LLMProvider.opencode_go)
    window = MainWindow()
    qtbot.addWidget(window)
    window._apply_hardware_report(_report(HardwareStatus.CPU_ONLY, cuda=False))
    assert window.mode_combo.currentData() == "ai"
    assert window.local_ai.provider_combo.currentData() == LLMProvider.opencode_go.value
    assert "облачный" in window.notice.text().lower() or "OpenCode" in window.notice.text()
    assert load_preferences().analysis_mode is None

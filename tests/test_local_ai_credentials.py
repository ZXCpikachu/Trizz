"""Сохранение и автоподстановка ключей облачных провайдеров."""

from __future__ import annotations

import os
import stat
from pathlib import Path
from typing import Any

import pytest
from PySide6.QtCore import QObject, Signal

from triz_dss.application.local_ai import LLMProvider, RuntimeStatus
from triz_dss.infrastructure.credentials import CredentialStore
from triz_dss.ui.local_ai import LocalAITab

TASK = "Как определить направление воды в трубе, не вскрывая её?"


class FakeBackend(QObject):
    progress = Signal(object)
    clarification = Signal(object)
    result = Signal(object)
    error = Signal(object)
    cancelled = Signal(object)
    provider_check = Signal(object)
    finished = Signal()

    def __init__(self) -> None:
        super().__init__()
        self.busy = False
        self.starts: list[tuple[str, str, dict[str, Any]]] = []
        self.checks: list[tuple[str, dict[str, Any]]] = []
        self.shutdown_calls = 0

    def availability(
        self,
        provider: LLMProvider = LLMProvider.local,
        retrieval_mode: str = "hybrid",
    ) -> RuntimeStatus:
        return RuntimeStatus(
            available=True,
            message=f"{provider.value}: доступен ({retrieval_mode}).",
        )

    def refresh_availability(
        self,
        provider: LLMProvider = LLMProvider.local,
        retrieval_mode: str = "hybrid",
    ) -> RuntimeStatus:
        return self.availability(provider, retrieval_mode)

    def start_analysis(self, request_id: str, task: str, **kwargs: Any) -> None:
        self.starts.append((request_id, task, kwargs))

    def start_check(self, request_id: str, **kwargs: Any) -> None:
        self.checks.append((request_id, kwargs))

    def cancel(self) -> None:
        pass

    def shutdown(self) -> None:
        self.shutdown_calls += 1


def _select_provider(tab: LocalAITab, provider: LLMProvider) -> None:
    index = tab.provider_combo.findData(provider.value)
    assert index >= 0
    tab.provider_combo.setCurrentIndex(index)


def test_credential_store_roundtrip_permissions_and_provider_isolation(
    tmp_path: Path,
) -> None:
    path = tmp_path / "nested" / "credentials.json"
    store = CredentialStore(path)
    assert store.load(LLMProvider.opencode_go) is None
    assert store.load(LLMProvider.deepseek) is None

    store.save(LLMProvider.opencode_go, " go-key-123 ")
    store.save(LLMProvider.deepseek, "ds-key-456")
    store.save_model(LLMProvider.opencode_go, "glm-5.3")
    store.save_model(LLMProvider.deepseek, "deepseek-v4-pro")
    store.save_model(LLMProvider.opencode_go, "bad model id")
    assert store.load(LLMProvider.opencode_go) == "go-key-123"
    assert store.load(LLMProvider.deepseek) == "ds-key-456"
    assert store.load_model(LLMProvider.opencode_go) == "glm-5.3"
    assert store.load_model(LLMProvider.deepseek) == "deepseek-v4-pro"
    assert store.load_model(LLMProvider.local) is None
    assert store.load(LLMProvider.local) is None
    if os.name != "nt":
        assert stat.S_IMODE(path.stat().st_mode) == 0o600

    store.save(LLMProvider.local, "ignored")
    assert store.load(LLMProvider.opencode_go) == "go-key-123"
    store.delete(LLMProvider.opencode_go)
    assert store.load(LLMProvider.opencode_go) is None
    assert store.load(LLMProvider.deepseek) == "ds-key-456"
    store.save(LLMProvider.deepseek, "   ")
    assert path.exists()
    assert store.load(LLMProvider.deepseek) is None
    assert store.load_model(LLMProvider.opencode_go) == "glm-5.3"

    path.write_text("not json", encoding="utf-8")
    assert store.load(LLMProvider.opencode_go) is None
    store.save(LLMProvider.opencode_go, "recovered")
    assert store.load(LLMProvider.opencode_go) == "recovered"


def test_credential_store_selected_provider_and_legacy_format(tmp_path: Path) -> None:
    path = tmp_path / "credentials.json"
    store = CredentialStore(path)
    assert store.load_selected_provider() is None
    store.save_selected_provider(LLMProvider.opencode_go)
    assert store.load_selected_provider() is LLMProvider.opencode_go
    store.save(LLMProvider.opencode_go, "go-key")
    assert store.load(LLMProvider.opencode_go) == "go-key"
    assert store.load_selected_provider() is LLMProvider.opencode_go

    store.save_selected_provider(LLMProvider.local)
    assert store.load_selected_provider() is LLMProvider.local
    assert store.load(LLMProvider.opencode_go) == "go-key"
    store.delete(LLMProvider.opencode_go)
    assert not path.exists()

    path.write_text('{"opencode_go": "legacy-key"}', encoding="utf-8")
    assert store.load(LLMProvider.opencode_go) == "legacy-key"
    assert store.load_selected_provider() is None
    store.save_selected_provider(LLMProvider.deepseek)
    assert store.load(LLMProvider.opencode_go) == "legacy-key"
    assert store.load_selected_provider() is LLMProvider.deepseek
    store.delete(LLMProvider.opencode_go)
    assert store.load(LLMProvider.opencode_go) is None
    assert store.load_selected_provider() is LLMProvider.deepseek


def test_gui_saves_and_autofills_key_per_provider(
    qtbot: Any, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.delenv("OPENCODE_GO_API_KEY", raising=False)
    monkeypatch.delenv("DEEPSEEK_API_KEY", raising=False)
    store = CredentialStore(tmp_path / "credentials.json")
    backend = FakeBackend()
    tab = LocalAITab(lambda: TASK, backend=backend, key_store=store)
    qtbot.addWidget(tab)

    go_secret = "GO_SAVED_KEY_111"
    ds_secret = "DS_SAVED_KEY_222"
    _select_provider(tab, LLMProvider.opencode_go)
    assert tab.api_key_edit.text() == ""
    tab.api_key_edit.setText(go_secret)
    tab.api_key_edit.editingFinished.emit()
    assert store.load(LLMProvider.opencode_go) == go_secret
    assert go_secret not in tab.cloud_warning.text()
    assert go_secret not in tab.key_hint.text()

    _select_provider(tab, LLMProvider.deepseek)
    assert tab.api_key_edit.text() == ""
    assert store.load(LLMProvider.opencode_go) == go_secret
    tab.api_key_edit.setText(ds_secret)
    tab.api_key_edit.editingFinished.emit()
    assert store.load(LLMProvider.deepseek) == ds_secret

    _select_provider(tab, LLMProvider.opencode_go)
    assert tab.api_key_edit.text() == go_secret
    _select_provider(tab, LLMProvider.deepseek)
    assert tab.api_key_edit.text() == ds_secret

    _select_provider(tab, LLMProvider.opencode_go)
    tab.shutdown()
    assert tab.api_key_edit.text() == ""

    reopened = LocalAITab(lambda: TASK, backend=FakeBackend(), key_store=store)
    qtbot.addWidget(reopened)
    _select_provider(reopened, LLMProvider.opencode_go)
    assert reopened.api_key_edit.text() == go_secret
    assert reopened._provider_key() == go_secret
    reopened.cloud_confirm.setChecked(True)
    reopened.start_analysis()
    assert len(reopened.backend.starts) == 1
    assert reopened.backend.starts[0][2]["api_key"] == go_secret

    with qtbot.waitSignal(reopened.api_key_edit.textChanged):
        reopened.api_key_edit.clear()
    reopened.api_key_edit.editingFinished.emit()
    assert store.load(LLMProvider.opencode_go) is None
    assert store.load(LLMProvider.deepseek) == ds_secret
    reopened.shutdown()


def test_gui_save_button_and_provider_autorestore(
    qtbot: Any, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.delenv("OPENCODE_GO_API_KEY", raising=False)
    monkeypatch.delenv("DEEPSEEK_API_KEY", raising=False)
    store = CredentialStore(tmp_path / "credentials.json")
    tab = LocalAITab(lambda: TASK, backend=FakeBackend(), key_store=store)
    qtbot.addWidget(tab)
    tab.show()
    assert tab._provider() is LLMProvider.local
    assert tab.cloud_box.isHidden()

    _select_provider(tab, LLMProvider.opencode_go)
    assert not tab.cloud_box.isHidden()
    assert tab.save_key_button.isEnabled()
    secret = "GO_BUTTON_SAVED_KEY_555"
    tab.api_key_edit.setText(secret)
    tab.save_key_button.click()
    assert "Ключ сохранён" in tab.key_hint.text()
    assert secret not in tab.key_hint.text()
    assert store.load(LLMProvider.opencode_go) == secret
    assert store.load_selected_provider() is LLMProvider.opencode_go
    tab.shutdown()

    reopened = LocalAITab(lambda: TASK, backend=FakeBackend(), key_store=store)
    qtbot.addWidget(reopened)
    reopened.show()
    assert reopened._provider() is LLMProvider.opencode_go
    assert not reopened.cloud_box.isHidden()
    assert reopened.api_key_edit.text() == secret
    assert reopened._provider_key() == secret

    reopened.api_key_edit.clear()
    reopened.save_key_button.click()
    assert "удалён" in reopened.key_hint.text().lower()
    assert store.load(LLMProvider.opencode_go) is None
    assert store.load_selected_provider() is LLMProvider.opencode_go
    reopened.shutdown()


def test_gui_saves_key_before_check_and_start_without_focus_loss(
    qtbot: Any, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.delenv("OPENCODE_GO_API_KEY", raising=False)
    monkeypatch.delenv("DEEPSEEK_API_KEY", raising=False)
    store = CredentialStore(tmp_path / "credentials.json")
    backend = FakeBackend()
    tab = LocalAITab(lambda: TASK, backend=backend, key_store=store)
    qtbot.addWidget(tab)
    _select_provider(tab, LLMProvider.opencode_go)

    check_secret = "GO_CHECK_KEY_333"
    tab.api_key_edit.setText(check_secret)
    tab.check_connection_button.click()
    assert store.load(LLMProvider.opencode_go) == check_secret
    assert backend.checks[0][1]["api_key"] == check_secret
    tab._checking = False
    tab._check_request_id = None
    tab._update_controls()

    start_secret = "GO_START_KEY_444"
    tab.api_key_edit.setText(start_secret)
    tab.cloud_confirm.setChecked(True)
    tab.start_analysis()
    assert store.load(LLMProvider.opencode_go) == start_secret
    assert backend.starts[0][2]["api_key"] == start_secret
    tab.shutdown()
    assert store.load(LLMProvider.opencode_go) == start_secret

"""Локальное хранение ключей API облачных провайдеров и выбранного режима.

Файл находится в пользовательском каталоге данных приложения, создаётся с
правами только для владельца (0600) и обновляется атомарно. Ключи не пишутся
в логи, сообщения об ошибках, аргументы процессов или сохраняемые модели.
"""

from __future__ import annotations

import json
import os
import tempfile
from pathlib import Path
from typing import Any

from triz_dss.application.local_ai import LLMProvider
from triz_dss.infrastructure.database import data_directory

CREDENTIALS_FILENAME = "credentials.json"
_DOCUMENT_VERSION = 1
_CLOUD_PROVIDERS = frozenset({LLMProvider.opencode_go.value, LLMProvider.deepseek.value})
_ALL_PROVIDERS = frozenset(provider.value for provider in LLMProvider)


def credentials_path() -> Path:
    """Путь к пользовательскому файлу ключей (в каталоге данных приложения)."""
    return data_directory() / CREDENTIALS_FILENAME


def _provider_value(provider: LLMProvider | str) -> str | None:
    value = provider.value if isinstance(provider, LLMProvider) else str(provider)
    return value if value in _CLOUD_PROVIDERS else None


def _all_provider_value(provider: LLMProvider | str) -> str | None:
    value = provider.value if isinstance(provider, LLMProvider) else str(provider)
    return value if value in _ALL_PROVIDERS else None


class CredentialStore:
    """Персистентное хранилище ключей облачных провайдеров и выбора режима."""

    def __init__(self, path: Path | None = None) -> None:
        self._explicit_path = Path(path) if path is not None else None

    @property
    def path(self) -> Path:
        return self._explicit_path if self._explicit_path is not None else credentials_path()

    def load(self, provider: LLMProvider | str) -> str | None:
        value = _provider_value(provider)
        if value is None:
            return None
        keys, _selected = self._read_document()
        return keys.get(value)

    def save(self, provider: LLMProvider | str, api_key: str) -> None:
        value = _provider_value(provider)
        if value is None:
            return
        cleaned = (api_key or "").strip()
        if not cleaned:
            self.delete(provider)
            return
        keys, selected = self._read_document()
        keys[value] = cleaned
        self._write_document(keys, selected)

    def delete(self, provider: LLMProvider | str) -> None:
        value = _provider_value(provider)
        if value is None:
            return
        keys, selected = self._read_document()
        if value not in keys:
            return
        del keys[value]
        self._write_or_remove(keys, selected)

    def load_selected_provider(self) -> LLMProvider | None:
        _keys, selected = self._read_document()
        if selected is None:
            return None
        try:
            return LLMProvider(selected)
        except ValueError:
            return None

    def save_selected_provider(self, provider: LLMProvider | str) -> None:
        value = _all_provider_value(provider)
        if value is None:
            return
        keys, _selected = self._read_document()
        selected = LLMProvider(value)
        if not keys and selected is LLMProvider.local:
            self._remove_file()
            return
        self._write_document(keys, value)

    def _read_document(self) -> tuple[dict[str, str], str | None]:
        """Прочитать новый формат или прежний плоский словарь ключей."""
        try:
            raw = self.path.read_text(encoding="utf-8")
            parsed: Any = json.loads(raw)
        except (OSError, ValueError, TypeError):
            return {}, None
        if not isinstance(parsed, dict):
            return {}, None
        raw_keys: Any = parsed.get("keys") if isinstance(parsed.get("keys"), dict) else parsed
        if not isinstance(raw_keys, dict):
            return {}, None
        keys = {
            key: value.strip()
            for key, value in raw_keys.items()
            if key in _CLOUD_PROVIDERS and isinstance(value, str) and value.strip()
        }
        raw_selected = parsed.get("selected_provider")
        selected = (
            raw_selected
            if isinstance(raw_selected, str) and raw_selected in _ALL_PROVIDERS
            else None
        )
        return keys, selected

    def _write_or_remove(self, keys: dict[str, str], selected: str | None) -> None:
        if not keys and (selected is None or selected == LLMProvider.local.value):
            self._remove_file()
            return
        self._write_document(keys, selected)

    def _remove_file(self) -> None:
        try:
            self.path.unlink()
        except FileNotFoundError:
            pass

    def _write_document(self, keys: dict[str, str], selected: str | None) -> None:
        path = self.path
        path.parent.mkdir(parents=True, exist_ok=True)
        document: dict[str, Any] = {"version": _DOCUMENT_VERSION, "keys": keys}
        if selected is not None:
            document["selected_provider"] = selected
        payload = json.dumps(document, ensure_ascii=False, indent=2, sort_keys=True) + "\n"
        fd, tmp_name = tempfile.mkstemp(
            prefix=f".{path.name}.", suffix=".tmp", dir=str(path.parent)
        )
        tmp_path = Path(tmp_name)
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as handle:
                handle.write(payload)
                handle.flush()
                os.fsync(handle.fileno())
            os.chmod(tmp_path, 0o600)
            os.replace(tmp_path, path)
            os.chmod(path, 0o600)
        except BaseException:
            try:
                tmp_path.unlink(missing_ok=True)
            except OSError:
                pass
            raise

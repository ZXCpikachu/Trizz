"""Локальное хранение ключей API облачных провайдеров.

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
_CLOUD_PROVIDERS = frozenset({LLMProvider.opencode_go.value, LLMProvider.deepseek.value})


def credentials_path() -> Path:
    """Путь к пользовательскому файлу ключей (в каталоге данных приложения)."""
    return data_directory() / CREDENTIALS_FILENAME


def _provider_value(provider: LLMProvider | str) -> str | None:
    value = provider.value if isinstance(provider, LLMProvider) else str(provider)
    return value if value in _CLOUD_PROVIDERS else None


class CredentialStore:
    """Персистентное хранилище ключей только для облачных провайдеров."""

    def __init__(self, path: Path | None = None) -> None:
        self._explicit_path = Path(path) if path is not None else None

    @property
    def path(self) -> Path:
        return self._explicit_path if self._explicit_path is not None else credentials_path()

    def load(self, provider: LLMProvider | str) -> str | None:
        value = _provider_value(provider)
        if value is None:
            return None
        data = self._read_all()
        key = data.get(value)
        return key if isinstance(key, str) and key.strip() else None

    def save(self, provider: LLMProvider | str, api_key: str) -> None:
        value = _provider_value(provider)
        if value is None:
            return
        cleaned = (api_key or "").strip()
        data = self._read_all()
        if not cleaned:
            self.delete(provider)
            return
        data[value] = cleaned
        self._write_all(data)

    def delete(self, provider: LLMProvider | str) -> None:
        value = _provider_value(provider)
        if value is None:
            return
        data = self._read_all()
        if value not in data:
            return
        del data[value]
        if data:
            self._write_all(data)
            return
        try:
            self.path.unlink()
        except FileNotFoundError:
            pass

    def _read_all(self) -> dict[str, str]:
        try:
            raw = self.path.read_text(encoding="utf-8")
            parsed: Any = json.loads(raw)
        except FileNotFoundError:
            return {}
        except (OSError, ValueError, TypeError):
            return {}
        if not isinstance(parsed, dict):
            return {}
        return {
            key: value.strip()
            for key, value in parsed.items()
            if key in _CLOUD_PROVIDERS and isinstance(value, str) and value.strip()
        }

    def _write_all(self, data: dict[str, str]) -> None:
        path = self.path
        path.parent.mkdir(parents=True, exist_ok=True)
        payload = json.dumps(data, ensure_ascii=False, indent=2, sort_keys=True) + "\n"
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

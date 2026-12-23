"""Локальные prefer-настройки приложения (без ключей и текстов задач).

Файл лежит рядом с ``credentials.json`` в каталоге данных приложения и
обновляется атомарно с правами владельца 0600. Ключи API здесь не хранятся.
"""

from __future__ import annotations

import json
import os
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import Any

PREFERENCES_FILENAME = "preferences.json"
_DOCUMENT_VERSION = 1


def preferences_path() -> Path:
    from triz_dss.infrastructure import credentials

    return credentials.credentials_path().with_name(PREFERENCES_FILENAME)


@dataclass(frozen=True)
class Preferences:
    analysis_mode: str | None = None
    local_cpu_mode: bool = False


def _valid_mode(value: Any) -> str | None:
    return value if value in {"ai", "no_ai"} else None


def load_preferences(path: Path | None = None) -> Preferences:
    target = Path(path) if path is not None else preferences_path()
    try:
        parsed = json.loads(target.read_text(encoding="utf-8"))
    except (OSError, ValueError, TypeError):
        return Preferences()
    if not isinstance(parsed, dict):
        return Preferences()
    return Preferences(
        analysis_mode=_valid_mode(parsed.get("analysis_mode")),
        local_cpu_mode=bool(parsed.get("local_cpu_mode", False)),
    )


def save_preferences(preferences: Preferences, path: Path | None = None) -> None:
    target = Path(path) if path is not None else preferences_path()
    document: dict[str, Any] = {
        "version": _DOCUMENT_VERSION,
        "local_cpu_mode": bool(preferences.local_cpu_mode),
    }
    if preferences.analysis_mode in {"ai", "no_ai"}:
        document["analysis_mode"] = preferences.analysis_mode
    target.parent.mkdir(parents=True, exist_ok=True)
    payload = json.dumps(document, ensure_ascii=False, indent=2, sort_keys=True) + "\n"
    fd, tmp_name = tempfile.mkstemp(
        prefix=f".{target.name}.", suffix=".tmp", dir=str(target.parent)
    )
    tmp_path = Path(tmp_name)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            handle.write(payload)
            handle.flush()
            os.fsync(handle.fileno())
        os.chmod(tmp_path, 0o600)
        os.replace(tmp_path, target)
        os.chmod(target, 0o600)
    except BaseException:
        try:
            tmp_path.unlink(missing_ok=True)
        except OSError:
            pass
        raise


def save_analysis_mode(mode: str | None, path: Path | None = None) -> None:
    current = load_preferences(path)
    save_preferences(Preferences(mode if mode in {"ai", "no_ai"} else None, current.local_cpu_mode), path)


def save_local_cpu_mode(enabled: bool, path: Path | None = None) -> None:
    current = load_preferences(path)
    save_preferences(Preferences(current.analysis_mode, bool(enabled)), path)

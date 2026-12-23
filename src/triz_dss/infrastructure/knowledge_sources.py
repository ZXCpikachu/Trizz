"""Проверка версионируемого архива внешних источников знаний (stdlib).

Архив `data/knowledge_sources/` хранит офлайн-снимки и метаданные источников,
которые ранее были отклонены при аудите. Приложение не обращается к сети:
манифест и SHA-256 проверяются локально, а импортированные пакеты ссылаются
на сохранённые файлы.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

SOURCES_DIR = Path(__file__).resolve().parent / "data" / "knowledge_sources"
MANIFEST_NAME = "manifest.json"


class SourceArchiveError(ValueError):
    """Повреждённый или некорректный манифест архива источников."""


def sources_directory() -> Path:
    return SOURCES_DIR


def load_manifest(directory: Path | None = None) -> dict[str, Any]:
    root = Path(directory) if directory is not None else SOURCES_DIR
    path = root / MANIFEST_NAME
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise SourceArchiveError(f"Не удалось прочитать манифест источников: {exc}") from exc
    if not isinstance(data, dict):
        raise SourceArchiveError("Манифест источников должен быть JSON-объектом")
    if not isinstance(data.get("files"), list) or not isinstance(data.get("sources"), list):
        raise SourceArchiveError("Манифест должен содержать массивы files и sources")
    return data


def verify_manifest(directory: Path | None = None) -> dict[str, Any]:
    """Проверить наличие и SHA-256/размер всех файлов манифеста."""
    root = Path(directory) if directory is not None else SOURCES_DIR
    manifest = load_manifest(root)
    checked: list[str] = []
    mismatches: list[dict[str, Any]] = []
    root_resolved = root.resolve()
    for item in manifest["files"]:
        if not isinstance(item, dict):
            mismatches.append({"path": None, "reason": "invalid_manifest_entry"})
            continue
        rel = str(item.get("path") or "")
        target = (root / rel).resolve()
        if not rel or not target.is_relative_to(root_resolved) or not target.is_file():
            mismatches.append({"path": rel, "reason": "missing_or_outside_archive"})
            continue
        digest = hashlib.sha256(target.read_bytes()).hexdigest()
        expected = str(item.get("sha256") or "")
        expected_size = item.get("size")
        if digest != expected or (
            isinstance(expected_size, int) and target.stat().st_size != expected_size
        ):
            mismatches.append(
                {
                    "path": rel,
                    "reason": "checksum_or_size_mismatch",
                    "expected_sha256": expected,
                    "actual_sha256": digest,
                }
            )
        else:
            checked.append(rel)
    return {
        "ok": not mismatches and bool(checked),
        "checked_files": len(checked),
        "mismatches": mismatches,
        "sources": len(manifest["sources"]),
        "collected_at": manifest.get("collected_at", ""),
        "license_classes": license_policy_summary(manifest=manifest)["counts"],
    }


def license_policy_summary(manifest: dict[str, Any] | None = None) -> dict[str, Any]:
    """Сводка классов распространения и план разделения материалов."""
    data = manifest if manifest is not None else load_manifest()
    counts: dict[str, int] = {}
    items: list[dict[str, Any]] = []
    for raw in data.get("sources", []):
        if not isinstance(raw, dict):
            continue
        cls = str(raw.get("license_class") or "unconfirmed")
        counts[cls] = counts.get(cls, 0) + 1
        items.append(
            {
                "id": str(raw.get("id") or ""),
                "license_class": cls,
                "license": str(raw.get("license") or ""),
                "distribution_note": str(raw.get("distribution_note") or ""),
            }
        )
    raw_policy = data.get("license_policy")
    policy: dict[str, Any] = raw_policy if isinstance(raw_policy, dict) else {}
    return {
        "reviewed_at": str(policy.get("reviewed_at") or ""),
        "counts": dict(sorted(counts.items())),
        "items": items,
        "distribution_plan": list(policy.get("distribution_plan") or []),
    }


def source_summary() -> dict[str, Any]:
    manifest = load_manifest()
    sources = [
        {
            "id": str(item.get("id") or ""),
            "title": str(item.get("title") or ""),
            "url": str(item.get("url") or ""),
            "license": str(item.get("license") or ""),
            "license_class": str(item.get("license_class") or "unconfirmed"),
            "distribution_note": str(item.get("distribution_note") or ""),
            "status": str(item.get("status") or ""),
            "local_path": item.get("local_path"),
        }
        for item in manifest["sources"]
        if isinstance(item, dict)
    ]
    verification = verify_manifest()
    return {
        "ok": verification["ok"],
        "checked_files": verification["checked_files"],
        "sources_total": len(sources),
        "sources": sources,
        "license_policy": license_policy_summary(manifest=manifest),
    }

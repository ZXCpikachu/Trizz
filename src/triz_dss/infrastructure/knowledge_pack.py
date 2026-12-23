"""Формат и проверка пакетов знаний (stdlib, без записи в БД)."""

from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

from triz_dss.infrastructure import knowledge_dedup

PACK_FORMAT_VERSION = 1
ALLOWED_KINDS = frozenset({"effect", "method", "mechanism", "principle"})
ALLOWED_STATUSES = frozenset(
    {"curated_public", "source_checked", "reviewed", "verified", "hypothesis"}
)
_ID_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{1,99}$")
_PACKAGE_ID_RE = re.compile(r"^[a-z0-9][a-z0-9._-]{1,79}$")
_RELATION_RE = re.compile(r"^[a-z][a-z0-9_]{1,38}$")


class PackageError(ValueError):
    """Некорректный пакет знаний."""


@dataclass(frozen=True)
class LoadedPackage:
    package_id: str
    title: str
    version: str
    license: str
    source: str
    description: str
    checksum: str
    entries: tuple[dict[str, Any], ...]
    path: str | None = None

    def metadata(self) -> dict[str, Any]:
        return {
            "package_id": self.package_id,
            "title": self.title,
            "version": self.version,
            "license": self.license,
            "source": self.source,
            "description": self.description,
            "checksum": self.checksum,
        }


def bundled_pack_directory() -> Path:
    from importlib.resources import files

    resource = files("triz_dss.infrastructure").joinpath("data", "knowledge_packs")
    # importlib resources Traversable может быть не Path в zip-пакете; для desktop
    # приложения используется файловая установка, но предусмотрен строковый путь.
    return Path(str(resource))


def _clean(value: Any) -> str:
    return " ".join(str(value or "").split())


def _string_list(raw: Any, where: str, field_name: str, *, required: bool = False) -> list[str]:
    if raw is None:
        values: list[str] = []
    elif isinstance(raw, (list, tuple)):
        values = [_clean(item) for item in raw if _clean(item)]
    elif isinstance(raw, str):
        values = [_clean(raw)] if _clean(raw) else []
    else:
        raise PackageError(f"{where}: {field_name} должен быть списком строк")
    if required and not values:
        raise PackageError(f"{where}: {field_name} не должен быть пустым")
    return list(dict.fromkeys(values))


def _validate_sources(raw: Any, where: str) -> list[dict[str, str]]:
    if not isinstance(raw, list) or not raw:
        raise PackageError(f"{where}: sources должен быть непустым списком")
    result: list[dict[str, str]] = []
    for index, source in enumerate(raw, start=1):
        if not isinstance(source, dict):
            raise PackageError(f"{where}: источник {index} должен быть объектом")
        title = _clean(source.get("title"))
        url = _clean(source.get("url"))
        parsed = urlsplit(url)
        if not title or parsed.scheme not in {"http", "https"} or not parsed.netloc:
            raise PackageError(f"{where}: источник {index} без корректного title/URL")
        item = {"title": title, "url": url}
        license_value = _clean(source.get("license"))
        if license_value:
            item["license"] = license_value
        result.append(item)
    return result


def validate_entry(raw: Any, *, package_id: str, where: str) -> dict[str, Any]:
    if not isinstance(raw, dict):
        raise PackageError(f"{where}: карточка должна быть объектом")
    entry_id = _clean(raw.get("id"))
    if not _ID_RE.fullmatch(entry_id):
        raise PackageError(f"{where}: некорректный ID {entry_id!r}")
    kind = _clean(raw.get("kind"))
    if kind not in ALLOWED_KINDS:
        raise PackageError(f"{where}: недопустимый kind {kind!r}")
    name = _clean(raw.get("name"))
    if not name or len(name) > 300:
        raise PackageError(f"{where}: пустое или слишком длинное name")
    domain = _clean(raw.get("domain"))
    if not domain or len(domain) > 160:
        raise PackageError(f"{where}: укажите предметную область")
    status = _clean(raw.get("status"))
    if status not in ALLOWED_STATUSES:
        raise PackageError(f"{where}: недопустимый статус {status!r}")
    summary = _clean(raw.get("summary") or raw.get("purpose"))
    if not summary:
        raise PackageError(f"{where}: отсутствует summary/purpose")
    reference_only = raw.get("reference_only", False)
    if not isinstance(reference_only, bool):
        raise PackageError(f"{where}: reference_only должен быть логическим значением")
    aliases = _string_list(raw.get("aliases"), where, "aliases")
    functions = _string_list(raw.get("functions"), where, "functions")
    conditions = _string_list(raw.get("conditions"), where, "conditions")
    contraindications = _string_list(
        raw.get("contraindications"), where, "contraindications"
    )
    steps = _string_list(raw.get("steps"), where, "steps")
    check = _string_list(raw.get("check") or raw.get("checks"), where, "check")
    notes = _string_list(raw.get("notes"), where, "notes")
    source_queries = _string_list(
        raw.get("source_queries") or raw.get("queries"), where, "source_queries"
    )
    if kind in {"effect", "method", "mechanism"} and not reference_only:
        if not functions:
            raise PackageError(f"{where}: functions не должен быть пустым")
        for field_name, values in (
            ("conditions", conditions), ("contraindications", contraindications),
            ("steps", steps), ("check", check),
        ):
            if not values:
                raise PackageError(f"{where}: {field_name} не должен быть пустым")
    sources = _validate_sources(raw.get("sources"), where)
    links_raw = raw.get("links", [])
    if links_raw is None:
        links_raw = []
    if not isinstance(links_raw, list):
        raise PackageError(f"{where}: links должен быть списком")
    links: list[dict[str, str]] = []
    for link_index, link in enumerate(links_raw, start=1):
        if not isinstance(link, dict):
            raise PackageError(f"{where}: ссылка {link_index} должна быть объектом")
        to_id = _clean(link.get("to") or link.get("to_id"))
        relation = _clean(link.get("relation"))
        if not _ID_RE.fullmatch(to_id) or not _RELATION_RE.fullmatch(relation):
            raise PackageError(f"{where}: некорректная связь {link_index}: {to_id!r}/{relation!r}")
        links.append({"to": to_id, "relation": relation})
    entry: dict[str, Any] = {
        "id": entry_id,
        "kind": kind,
        "name": name,
        "aliases": aliases,
        "domain": domain,
        "summary": summary,
        "functions": functions,
        "conditions": conditions,
        "contraindications": contraindications,
        "steps": steps,
        "check": check,
        "notes": notes,
        "source_queries": source_queries,
        "reference_only": reference_only,
        "sources": sources,
        "status": status,
        "links": links,
        "package_id": package_id,
    }
    if kind in {"method", "mechanism"} and raw.get("mechanism") is not None:
        entry["mechanism"] = _clean(raw.get("mechanism"))
    return entry


def validate_package(raw: Any, *, path: str | None = None) -> LoadedPackage:
    if not isinstance(raw, dict):
        raise PackageError("Пакет должен быть JSON-объектом")
    if raw.get("format_version") != PACK_FORMAT_VERSION:
        raise PackageError("format_version пакета должен быть равен 1")
    package_id = _clean(raw.get("package_id"))
    if not _PACKAGE_ID_RE.fullmatch(package_id):
        raise PackageError("Некорректный package_id")
    title = _clean(raw.get("title"))
    version = _clean(raw.get("version"))
    license_value = _clean(raw.get("license"))
    source = _clean(raw.get("source"))
    if not title or not version or not license_value or not source:
        raise PackageError("Пакет должен содержать title, version, license и source")
    raw_entries = raw.get("entries")
    if not isinstance(raw_entries, list) or not raw_entries:
        raise PackageError("entries должен быть непустым списком")
    entries: list[dict[str, Any]] = []
    seen: set[str] = set()
    for index, item in enumerate(raw_entries, start=1):
        entry = validate_entry(item, package_id=package_id, where=f"entries[{index}]")
        if entry["id"] in seen:
            raise PackageError(f"entries[{index}]: повторный ID {entry['id']}")
        seen.add(entry["id"])
        entries.append(entry)
    canonical = json.dumps(raw, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    checksum = hashlib.sha256(canonical.encode("utf-8")).hexdigest()
    return LoadedPackage(
        package_id=package_id,
        title=title,
        version=version,
        license=license_value,
        source=source,
        description=_clean(raw.get("description")),
        checksum=checksum,
        entries=tuple(entries),
        path=path,
    )


def load_package(path: Path) -> LoadedPackage:
    try:
        raw = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise PackageError(f"Не удалось прочитать пакет {path}: {exc}") from exc
    return validate_package(raw, path=str(path))


def validate_package_data(raw: Any) -> LoadedPackage:
    return validate_package(raw)


def load_bundled_packages() -> tuple[LoadedPackage, ...]:
    directory = bundled_pack_directory()
    packages: list[LoadedPackage] = []
    if not directory.is_dir():
        return ()
    for path in sorted(directory.glob("*.json")):
        packages.append(load_package(path))
    return tuple(packages)


def entry_content_hash(entry: dict[str, Any]) -> str:
    return knowledge_dedup.content_hash(entry)


def entry_to_card(entry: dict[str, Any], package: LoadedPackage | None = None) -> dict[str, Any]:
    """Преобразовать запись пакета в RAG-карточку единого каталога."""
    kind = entry["kind"]
    record = dict(entry)
    record.setdefault("purpose", entry["summary"])
    record.setdefault("goal", entry["summary"])
    if package is not None:
        record["package_id"] = package.package_id
        record["license"] = package.license
        record["source"] = f"{package.source}#{entry['id']}"
        source = f"knowledge_packs/{package.package_id}.json#{entry['id']}"
    else:
        source = f"knowledge_entries#{entry['id']}"
    from triz_dss.infrastructure import engineering_functions

    available = set(engineering_functions.function_keys())
    function_keys = [
        key for key in (record.get("function_keys") or []) if key in available
    ]
    explicit_functions = list(entry.get("functions") or [])
    for key in engineering_functions.keys_for_tags(explicit_functions):
        if key not in function_keys:
            function_keys.append(key)
    # Для reference_only и карточек с явными тегами текстовые совпадения
    # не добавляются: описание/примечания источника не задают инженерную функцию.
    if not explicit_functions and not entry.get("reference_only", False):
        classification_text = " ".join(
            [
                entry["name"],
                entry["summary"],
                " ".join(entry.get("aliases", [])),
                " ".join(entry.get("notes", [])),
                " ".join(entry.get("source_queries", [])),
            ]
        )
        for key in engineering_functions.classify_text(classification_text):
            if key not in function_keys:
                function_keys.append(key)
    record["function_keys"] = function_keys
    function_text = engineering_functions.function_search_text(function_keys)
    alias_text = " ".join(entry.get("aliases", []))
    notes_text = " ".join(entry.get("notes", []))
    queries_text = " ".join(entry.get("source_queries", []))
    source_text = " ".join(
        f"{source_item.get('title', '')} {source_item.get('url', '')}"
        for source_item in entry.get("sources", [])
    )
    fields: list[tuple[str, int]] = [
        (entry["name"], 4),
        (alias_text, 4) if alias_text else ("", 0),
        (entry["summary"], 4),
        (function_text, 3) if function_text else ("", 0),
        (notes_text, 2) if notes_text else ("", 0),
        (queries_text, 2) if queries_text else ("", 0),
        (" ".join(entry.get("conditions", [])), 2),
        (" ".join(entry.get("contraindications", [])), 2),
        (" ".join(entry.get("steps", [])), 2),
        (" ".join(entry.get("check", [])), 1),
        (entry.get("domain", ""), 1),
        (source_text, 1),
    ]
    fields = [(text, weight) for text, weight in fields if text]
    text_parts = [
        entry.get("name", ""), entry.get("summary", ""), entry.get("domain", ""),
        " ".join(entry.get("aliases", [])), function_text,
        notes_text, queries_text,
        " ".join(entry.get("conditions", [])),
        " ".join(entry.get("contraindications", [])),
        " ".join(entry.get("steps", [])),
        " ".join(entry.get("check", [])),
    ]
    return {
        "id": entry["id"],
        "kind": kind,
        "name": entry["name"],
        "summary": entry["summary"],
        "fields": fields,
        "text": " ".join(part for part in text_parts if part),
        "source": source,
        "status": entry["status"],
        "record": record,
        "aliases": list(entry.get("aliases", [])),
        "function_keys": function_keys,
        "package_id": entry.get("package_id"),
        "reference_only": bool(entry.get("reference_only", False)),
        "license": (package.license if package else record.get("license", "")),
    }

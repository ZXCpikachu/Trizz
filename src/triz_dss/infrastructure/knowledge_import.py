"""Выборочный транзакционный импорт пакетов знаний и резервное копирование."""

from __future__ import annotations

import sqlite3
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from triz_dss.infrastructure import knowledge_catalog, knowledge_dedup, knowledge_pack
from triz_dss.infrastructure.models import (
    ImportRun,
    KnowledgeAlias,
    KnowledgeEntry,
    KnowledgeHistory,
    KnowledgeLink,
    KnowledgeOverride,
    KnowledgePackage,
)


def utc_now() -> str:
    return datetime.now(UTC).isoformat(timespec="seconds")


@dataclass
class ImportPreview:
    package: knowledge_pack.LoadedPackage
    new_entries: list[dict[str, Any]] = field(default_factory=list)
    updates: list[dict[str, Any]] = field(default_factory=list)
    unchanged: list[str] = field(default_factory=list)
    duplicates: list[dict[str, Any]] = field(default_factory=list)
    conflicts: list[dict[str, Any]] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    review_candidates: list[dict[str, Any]] = field(default_factory=list)

    def summary(self) -> dict[str, Any]:
        return {
            "package_id": self.package.package_id,
            "version": self.package.version,
            "checksum": self.package.checksum,
            "entries": len(self.package.entries),
            "new": len(self.new_entries),
            "updates": len(self.updates),
            "unchanged": len(self.unchanged),
            "duplicates": len(self.duplicates),
            "conflicts": len(self.conflicts),
            "manual_review": len(self.review_candidates),
            "warnings": list(self.warnings),
        }

    def to_dict(self) -> dict[str, Any]:
        return {
            **self.package.metadata(),
            **self.summary(),
            "new_ids": [entry["id"] for entry in self.new_entries],
            "update_ids": [entry["id"] for entry in self.updates],
            "unchanged_ids": list(self.unchanged),
            "duplicate_details": list(self.duplicates),
            "conflict_details": list(self.conflicts),
            "review_candidate_details": list(self.review_candidates),
        }


def _base_cards() -> list[dict[str, Any]]:
    return knowledge_catalog.build_static_cards(include_bundled_packs=False)


def _preview_against(
    package: knowledge_pack.LoadedPackage,
    *,
    existing_entries: dict[str, KnowledgeEntry] | None = None,
    existing_base_cards: list[dict[str, Any]] | None = None,
) -> ImportPreview:
    base_cards = existing_base_cards if existing_base_cards is not None else _base_cards()
    base_by_id = {str(card["id"]): card for card in base_cards}
    db_entries = existing_entries or {}
    existing_for_dedup: list[dict[str, Any]] = []
    for key, db_entry in db_entries.items():
        if bool(db_entry.enabled):
            payload = dict(db_entry.payload or {})
            payload.setdefault("id", key)
            payload.setdefault("kind", db_entry.kind)
            payload.setdefault("name", db_entry.name)
            payload.setdefault("summary", db_entry.summary)
            payload.setdefault("domain", db_entry.domain)
            payload.setdefault("status", db_entry.status)
            existing_for_dedup.append(payload)
    existing_for_dedup.extend(base_cards)
    hash_owner: dict[str, str] = {}
    existing_alias_index: dict[tuple[str, str], str] = {}
    for item in existing_for_dedup:
        normalized = item
        item_id = str(item.get("id") or "")
        if not item_id:
            continue
        digest = knowledge_dedup.content_hash(normalized)
        hash_owner.setdefault(digest, item_id)
        entry_view = (
            knowledge_dedup._entry_from_card(item)
            if "record" in item or "fields" in item
            else item
        )
        for alias in [entry_view.get("name", ""), *entry_view.get("aliases", [])]:
            norm = knowledge_dedup.normalize_text(alias)
            if norm:
                existing_alias_index.setdefault((str(entry_view.get("kind") or ""), norm), item_id)

    preview = ImportPreview(package=package)
    pending: list[dict[str, Any]] = []
    seen_new_hashes: dict[str, str] = {}
    seen_new_aliases: dict[tuple[str, str], str] = {}
    for entry in package.entries:
        entry_hash = knowledge_dedup.content_hash(entry)
        entry_id = entry["id"]
        if entry_id in db_entries:
            existing = db_entries[entry_id]
            if str(existing.content_hash) == entry_hash:
                preview.unchanged.append(entry_id)
                continue
            if existing.package_id == package.package_id:
                preview.updates.append(entry)
                continue
            preview.conflicts.append(
                {
                    "id": entry_id,
                    "reason": "ID уже занят записью другого пакета/происхождения",
                    "existing_package": existing.package_id,
                    "existing_origin": existing.origin,
                }
            )
            continue
        if entry_id in base_by_id:
            base_view = base_by_id[entry_id]
            base_hash = knowledge_dedup.content_hash(base_view)
            if base_hash == entry_hash:
                preview.unchanged.append(entry_id)
            else:
                preview.conflicts.append(
                    {
                        "id": entry_id,
                        "reason": "ID совпадает с базовой/лицензированной карточкой",
                        "existing_source": base_view.get("source"),
                    }
                )
            continue
        existing_match = hash_owner.get(entry_hash) or seen_new_hashes.get(entry_hash)
        classification = "exact_duplicate" if existing_match else ""
        if not existing_match:
            for variant in [entry["name"], *entry.get("aliases", [])]:
                norm = knowledge_dedup.normalize_text(variant)
                matched = existing_alias_index.get((entry["kind"], norm)) or seen_new_aliases.get(
                    (entry["kind"], norm)
                )
                if matched and matched != entry_id:
                    existing_match = matched
                    classification = "alias_duplicate"
                    break
        if existing_match:
            preview.duplicates.append(
                {
                    "id": entry_id,
                    "existing_id": existing_match,
                    "classification": classification,
                    "action": "skipped_duplicate",
                }
            )
            continue
        seen_new_hashes.setdefault(entry_hash, entry_id)
        for variant in [entry["name"], *entry.get("aliases", [])]:
            norm = knowledge_dedup.normalize_text(variant)
            if norm:
                seen_new_aliases.setdefault((entry["kind"], norm), entry_id)
        pending.append(entry)

    by_kind: dict[str, list[dict[str, Any]]] = {}
    for entry in pending:
        by_kind.setdefault(entry["kind"], []).append(entry)
    for kind, new_entries in by_kind.items():
        # Справочные снимки (reference_only) проверяются на точные/alias-дубли
        # выше; тяжёлый нечёткий разбор оставляем для курируемых карточек,
        # чтобы массовый импорт не блокировал запуск приложения.
        fuzzy_new = [
            entry for entry in new_entries if not entry.get("reference_only")
        ]
        if not fuzzy_new:
            continue
        existing_kind = [
            item
            for item in existing_for_dedup
            if str(
                item.get("kind")
                or (item.get("record") or {}).get("kind")
                or ""
            )
            == kind
        ]
        findings = knowledge_dedup.find_duplicates([*existing_kind, *fuzzy_new])
        new_ids = {entry["id"] for entry in fuzzy_new}
        for finding in findings.findings:
            involved = new_ids & {finding.id_a, finding.id_b}
            if not involved:
                continue
            detail = finding.to_dict()
            detail.update(
                {
                    "id": min(involved),
                    "action": "manual_review_not_blocking_import",
                }
            )
            preview.review_candidates.append(detail)
    preview.new_entries = pending
    return preview


def preview_package(
    package: knowledge_pack.LoadedPackage,
    session: Session | None = None,
) -> ImportPreview:
    existing_entries: dict[str, KnowledgeEntry] = {}
    if session is not None:
        existing_entries = {row.id: row for row in session.scalars(select(KnowledgeEntry))}
    return _preview_against(package, existing_entries=existing_entries)


def preview_package_file(path: Path, session: Session | None = None) -> ImportPreview:
    return preview_package(knowledge_pack.load_package(path), session)


def _add_alias(session: Session, card_id: str, alias: str, language: str = "ru") -> bool:
    cleaned = " ".join(str(alias or "").split())
    normalized = knowledge_dedup.normalize_text(cleaned)
    if not cleaned or not normalized:
        return False
    exists = session.scalar(
        select(KnowledgeAlias.id).where(
            KnowledgeAlias.card_id == card_id,
            KnowledgeAlias.normalized_alias == normalized,
        )
    )
    if exists is not None:
        return False
    session.add(
        KnowledgeAlias(
            card_id=card_id,
            alias=cleaned[:300],
            normalized_alias=normalized[:300],
            language=language if language in {"ru", "en"} else "ru",
        )
    )
    return True


def _add_link(session: Session, from_id: str, to_id: str, relation: str) -> bool:
    exists = session.scalar(
        select(KnowledgeLink.id).where(
            KnowledgeLink.from_id == from_id,
            KnowledgeLink.to_id == to_id,
            KnowledgeLink.relation == relation,
        )
    )
    if exists is not None:
        return False
    session.add(KnowledgeLink(from_id=from_id, to_id=to_id, relation=relation))
    return True


def _history(
    session: Session, entity_id: str, action: str, details: dict[str, Any] | None = None
) -> None:
    session.add(
        KnowledgeHistory(
            entity_id=entity_id, action=action, details=details or {}, created_at=utc_now()
        )
    )


def backup_database(db_path: Path, backup_dir: Path | None = None) -> Path:
    """Создать согласованную резервную копию SQLite через backup API."""
    source_path = Path(db_path)
    if not source_path.is_file():
        raise FileNotFoundError(f"База данных не найдена: {source_path}")
    directory = Path(backup_dir) if backup_dir is not None else source_path.parent / "backups"
    directory.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(UTC).strftime("%Y%m%d-%H%M%S-%f")
    target = directory / f"{source_path.stem}-{stamp}{source_path.suffix or '.sqlite3'}"
    with sqlite3.connect(str(source_path)) as source, sqlite3.connect(str(target)) as dest:
        source.backup(dest)
        result = dest.execute("PRAGMA integrity_check").fetchone()
        if result is None or str(result[0]).lower() != "ok":
            dest.close()
            try:
                target.unlink(missing_ok=True)
            except OSError:
                pass
            raise RuntimeError("Резервная копия повреждена: integrity_check не ok")
    return target


def restore_database(backup_path: Path, target_path: Path) -> None:
    """Восстановить базу из проверенной копии (вызывать при закрытом приложении)."""
    backup = Path(backup_path)
    target = Path(target_path)
    if not backup.is_file():
        raise FileNotFoundError(f"Резервная копия не найдена: {backup}")
    target.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(str(backup)) as source, sqlite3.connect(str(target)) as dest:
        result = source.execute("PRAGMA integrity_check").fetchone()
        if result is None or str(result[0]).lower() != "ok":
            raise RuntimeError("Резервная копия повреждена")
        source.backup(dest)


def apply_package(
    package: knowledge_pack.LoadedPackage,
    session: Session,
    *,
    origin: str = "imported",
    backup_db_path: Path | None = None,
    backup_dir: Path | None = None,
    preview: ImportPreview | None = None,
) -> dict[str, Any]:
    """Применить пакет транзакционно и идемпотентно; фиксацию выполняет вызывающий."""
    if backup_db_path is not None:
        backup_database(backup_db_path, backup_dir)
    plan = preview if preview is not None else preview_package(package, session)
    now = utc_now()
    package_row = session.get(KnowledgePackage, package.package_id)
    if package_row is None:
        session.add(
            KnowledgePackage(
                package_id=package.package_id,
                title=package.title,
                version=package.version,
                license=package.license,
                source=package.source,
                checksum=package.checksum,
                meta={"description": package.description},
                imported_at=now,
            )
        )
    else:
        package_row.title = package.title
        package_row.version = package.version
        package_row.license = package.license
        package_row.source = package.source
        package_row.checksum = package.checksum
        package_row.imported_at = now
    session.flush()

    added_ids: list[str] = []
    updated_ids: list[str] = []
    alias_count = 0
    link_count = 0
    seen_aliases: set[tuple[str, str]] = set()
    seen_links: set[tuple[str, str, str]] = set()
    for entry in plan.new_entries:
        payload = dict(entry)
        payload.pop("package_id", None)
        new_row = KnowledgeEntry(
            id=entry["id"],
            kind=entry["kind"],
            name=entry["name"],
            summary=entry["summary"],
            domain=entry["domain"],
            status=entry["status"],
            provenance=f"{package.title} ({package.source})",
            license=package.license,
            payload=payload,
            content_hash=knowledge_dedup.content_hash(entry),
            enabled=True,
            origin=origin,
            package_id=package.package_id,
            created_at=now,
            updated_at=now,
        )
        session.add(new_row)
        added_ids.append(entry["id"])
        for alias in entry.get("aliases", []):
            cleaned = " ".join(str(alias or "").split())
            normalized = knowledge_dedup.normalize_text(cleaned)
            alias_key = (entry["id"], normalized)
            if not cleaned or not normalized or alias_key in seen_aliases:
                continue
            seen_aliases.add(alias_key)
            session.add(
                KnowledgeAlias(
                    card_id=entry["id"],
                    alias=cleaned[:300],
                    normalized_alias=normalized[:300],
                    language="ru" if any("а" <= ch <= "я" for ch in cleaned.casefold()) else "en",
                )
            )
            alias_count += 1
        for link in entry.get("links", []):
            to_id = str(link.get("to") or "")
            relation = str(link.get("relation") or "")
            link_key = (entry["id"], to_id, relation)
            if not to_id or not relation or link_key in seen_links:
                continue
            seen_links.add(link_key)
            session.add(
                KnowledgeLink(
                    from_id=entry["id"], to_id=to_id, relation=relation
                )
            )
            link_count += 1
        session.add(
            KnowledgeHistory(
                entity_id=entry["id"],
                action="imported",
                details={
                    "package_id": package.package_id,
                    "version": package.version,
                    "origin": origin,
                },
                created_at=utc_now(),
            )
        )

    for entry in plan.updates:
        existing_row = session.get(KnowledgeEntry, entry["id"])
        if existing_row is None:
            continue
        payload = dict(entry)
        payload.pop("package_id", None)
        existing_row.kind = entry["kind"]
        existing_row.name = entry["name"]
        existing_row.summary = entry["summary"]
        existing_row.domain = entry["domain"]
        existing_row.status = entry["status"]
        existing_row.provenance = f"{package.title} ({package.source})"
        existing_row.license = package.license
        existing_row.payload = payload
        existing_row.content_hash = knowledge_dedup.content_hash(entry)
        existing_row.enabled = True
        existing_row.package_id = package.package_id
        existing_row.updated_at = now
        updated_ids.append(entry["id"])
        for alias in entry.get("aliases", []):
            if _add_alias(session, entry["id"], alias):
                alias_count += 1
        for link in entry.get("links", []):
            if _add_link(session, entry["id"], link["to"], link["relation"]):
                link_count += 1
        _history(
            session,
            entry["id"],
            "updated",
            {"package_id": package.package_id, "version": package.version},
        )

    summary = {
        **plan.summary(),
        "added_ids": added_ids,
        "updated_ids": updated_ids,
        "aliases_added": alias_count,
        "links_added": link_count,
        "origin": origin,
    }
    session.add(
        ImportRun(
            package_id=package.package_id,
            checksum=package.checksum,
            applied=True,
            summary=summary,
            created_at=now,
        )
    )
    session.flush()
    return summary


def seed_bundled_knowledge(session: Session) -> dict[str, Any]:
    """Идемпотентно загрузить встроенные пакеты знаний в SQLite при инициализации."""
    results: dict[str, Any] = {}
    for package in knowledge_pack.load_bundled_packages():
        results[package.package_id] = apply_package(
            package, session, origin="bundled"
        )
    return results


def set_card_enabled(
    session: Session, card_id: str, enabled: bool, *, note: str = ""
) -> None:
    card_id = card_id.strip()
    if not card_id:
        raise ValueError("Не указан ID карточки")
    row = session.get(KnowledgeEntry, card_id)
    if row is not None:
        if row.enabled != enabled:
            row.enabled = enabled
            row.updated_at = utc_now()
            _history(session, card_id, "enabled" if enabled else "disabled", {"note": note})
        session.flush()
        return
    override = session.get(KnowledgeOverride, card_id)
    if override is None:
        override = KnowledgeOverride(
            card_id=card_id, enabled=enabled, status=None, note=note, updated_at=utc_now()
        )
        session.add(override)
    else:
        override.enabled = enabled
        override.note = note
        override.updated_at = utc_now()
    _history(session, card_id, "enabled" if enabled else "disabled", {"note": note})
    session.flush()


def merge_db_entries(
    session: Session, primary_id: str, secondary_id: str
) -> dict[str, Any]:
    """Ручное объединение двух записей БД с сохранением истории и алиасов."""
    if primary_id == secondary_id:
        raise ValueError("Нельзя объединить запись саму с собой")
    primary = session.get(KnowledgeEntry, primary_id)
    secondary = session.get(KnowledgeEntry, secondary_id)
    if primary is None or secondary is None:
        raise ValueError("Обе объединяемые записи должны находиться в таблице knowledge_entries")
    if primary.kind != secondary.kind:
        raise ValueError("Автоматическое объединение записей разных типов запрещено")
    primary_entry = {**dict(primary.payload or {}), "id": primary.id, "kind": primary.kind,
                     "name": primary.name, "summary": primary.summary, "domain": primary.domain}
    secondary_entry = {**dict(secondary.payload or {}), "id": secondary.id, "kind": secondary.kind,
                       "name": secondary.name, "summary": secondary.summary, "domain": secondary.domain}
    merged, conflicts = knowledge_dedup.merge_missing_fields(
        knowledge_dedup._normalized_entry(primary_entry),
        knowledge_dedup._normalized_entry(secondary_entry),
    )
    if conflicts:
        return {"merged": False, "conflicts": conflicts, "primary": primary_id}
    payload = dict(primary.payload or {})
    for key in (
        "aliases", "conditions", "contraindications", "steps", "check", "functions",
        "function_keys", "sources",
    ):
        if key in merged:
            payload[key] = merged[key]
    for key in ("summary", "domain", "status"):
        if merged.get(key):
            payload[key] = merged[key]
    primary.payload = payload
    primary.summary = str(merged.get("summary") or primary.summary)
    primary.domain = str(merged.get("domain") or primary.domain)
    primary.updated_at = utc_now()
    primary.content_hash = knowledge_dedup.content_hash(
        {**payload, "id": primary.id, "kind": primary.kind, "name": primary.name}
    )
    for alias in [secondary.name, *secondary_entry.get("aliases", [])]:
        if knowledge_dedup.normalize_text(alias) != knowledge_dedup.normalize_text(primary.name):
            _add_alias(session, primary.id, alias)
    for link in session.scalars(select(KnowledgeLink).where(KnowledgeLink.from_id == secondary_id)):
        _add_link(session, primary_id, link.to_id, link.relation)
    secondary.enabled = False
    secondary.updated_at = utc_now()
    _history(
        session,
        primary_id,
        "merged",
        {"secondary_id": secondary_id, "source": "manual_confirmation"},
    )
    _history(
        session,
        secondary_id,
        "merged_into",
        {"primary_id": primary_id, "source": "manual_confirmation"},
    )
    session.flush()
    return {"merged": True, "primary": primary_id, "secondary": secondary_id, "conflicts": []}


def knowledge_statistics(session: Session) -> dict[str, Any]:
    """Компактная статистика актуальной базы для GUI/аудита."""
    from triz_dss.infrastructure.models import (
        Domain,
        DomainKeyword,
        KnowledgeSource,
        LexicalAlias,
        MatrixCell,
        Parameter,
        Principle,
        ProductionRule,
        SolutionTemplate,
    )

    base_cards = _base_cards()
    db_entries = list(session.scalars(select(KnowledgeEntry)))
    enabled_entries = [row for row in db_entries if row.enabled]
    overrides = list(session.scalars(select(KnowledgeOverride)))
    rules_enabled = session.query(ProductionRule).filter(ProductionRule.enabled.is_(True)).count()
    templates_enabled = (
        session.query(SolutionTemplate).filter(SolutionTemplate.enabled.is_(True)).count()
    )
    sources = [row.title for row in session.scalars(select(KnowledgeSource))]
    package_versions = {
        str(row.package_id): str(row.version)
        for row in session.scalars(select(KnowledgePackage))
    }
    return {
        "base_cards": len(base_cards),
        "knowledge_entries_total": len(db_entries),
        "knowledge_entries_enabled": len(enabled_entries),
        "knowledge_entries_disabled": len(db_entries) - len(enabled_entries),
        "overrides": len(overrides),
        "packages": session.query(KnowledgePackage).count(),
        "package_versions": package_versions,
        "production_rules_enabled": rules_enabled,
        "solution_templates_enabled": templates_enabled,
        "principles": session.query(Principle).count(),
        "parameters": session.query(Parameter).count(),
        "matrix_cells": session.query(MatrixCell).count(),
        "domains": session.query(Domain).count(),
        "domain_keywords": session.query(DomainKeyword).count(),
        "lexical_aliases": session.query(LexicalAlias).count(),
        "knowledge_aliases": session.query(KnowledgeAlias).count(),
        "knowledge_links": session.query(KnowledgeLink).count(),
        "history_records": session.query(KnowledgeHistory).count(),
        "sources": sources,
    }

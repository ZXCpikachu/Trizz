"""Единый актуальный каталог знаний: JSON-пакеты + SQLite-надстройка.

Модуль использует только стандартную библиотеку (включая sqlite3), поэтому
доступен GUI, детерминированному режиму и worker-процессу RAG без SQLAlchemy.
Встроенные JSON остаются версионируемыми исходными пакетами; SQLite хранит
пользовательские правила/шаблоны, импортированные пакеты, отключения, алиасы,
связи и историю. Лицензированный effects.json не изменяется.
"""

from __future__ import annotations

import copy
import hashlib
import json
import sqlite3
from collections import defaultdict
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Any

from triz_dss.infrastructure import engineering_functions, knowledge_pack

PROJECT_ROOT = Path(__file__).resolve().parents[3]
DATA_DIR = PROJECT_ROOT / "src" / "triz_dss" / "infrastructure" / "data"
WORKBOOK_PATH = DATA_DIR / "workbook_knowledge.json"
EFFECTS_PATH = DATA_DIR / "effects.json"
SUPPLEMENT_PATH = PROJECT_ROOT / "tools" / "data" / "triz_supplement.json"
SEED_PATH = PROJECT_ROOT / "src" / "triz_dss" / "infrastructure" / "seed.py"

KIND_LABELS = {
    "rule": "правило",
    "effect": "эффект",
    "principle": "приём",
    "method": "метод",
    "mechanism": "механизм",
}


def _clean(value: Any) -> str:
    return " ".join(str(value or "").split())


def _as_text_list(value: Any) -> list[str]:
    if isinstance(value, (list, tuple)):
        return [_clean(item) for item in value if _clean(item)]
    text = _clean(value)
    return [text] if text else []


def _load_json(path: Path) -> Any:
    with Path(path).open("r", encoding="utf-8") as handle:
        return json.load(handle)


def load_principles(seed_path: Path = SEED_PATH) -> tuple[str, ...]:
    import ast

    tree = ast.parse(Path(seed_path).read_text(encoding="utf-8"))
    for node in ast.walk(tree):
        if not isinstance(node, ast.Assign):
            continue
        if not any(isinstance(t, ast.Name) and t.id == "PRINCIPLES" for t in node.targets):
            continue
        value = ast.literal_eval(node.value)
        if not isinstance(value, (tuple, list)) or len(value) != 40:
            raise ValueError("PRINCIPLES должен содержать 40 названий")
        return tuple(str(item) for item in value)
    raise ValueError("PRINCIPLES не найден в seed.py")


def _effect_text(card: dict[str, Any]) -> str:
    raw_original = card.get("original")
    original: dict[str, Any] = raw_original if isinstance(raw_original, dict) else {}
    parts = [
        _clean(card.get("domain")), _clean(card.get("name")), _clean(card.get("goal")),
        _clean(card.get("summary")), _clean(card.get("question")),
        " ".join(_as_text_list(card.get("functions"))),
        " ".join(
            _clean(original.get(key))
            for key in ("name", "description", "example", "conditions", "limits", "sideEffects")
        ),
    ]
    return " ".join(part for part in parts if part)


def _supplement_text(item: dict[str, Any]) -> str:
    parts = [
        _clean(item.get("domain")), _clean(item.get("name")), _clean(item.get("purpose")),
        _clean(item.get("mechanism")), " ".join(item.get("conditions", [])),
        " ".join(item.get("contraindications", [])), " ".join(item.get("steps", [])),
        " ".join(item.get("check", [])), " ".join(item.get("aliases", [])),
    ]
    return " ".join(part for part in parts if part)


def _add_function_metadata(card: dict[str, Any], text: str) -> None:
    """Определить инженерные функции карточки без догадок из описаний.

    Явные теги ``functions``/``function_keys`` имеют приоритет. Для справочных
    записей и общих методик ТРИЗ (домен «ТРИЗ») текстовые совпадения не
    превращаются в инженерные функции: они шумят в ранжировании решений.
    """
    raw_record = card.get("record")
    record: dict[str, Any] = raw_record if isinstance(raw_record, dict) else {}
    explicit_functions = _as_text_list(record.get("functions"))
    available = set(engineering_functions.function_keys())
    keys = engineering_functions.keys_for_tags(explicit_functions)
    for raw_key in _as_text_list(record.get("function_keys")):
        if raw_key in available and raw_key not in keys:
            keys.append(raw_key)
    kind = str(card.get("kind") or "")
    domain = _clean(record.get("domain")).casefold().replace("ё", "е")
    if (
        kind in {"method", "mechanism", "effect"}
        and (
            explicit_functions
            or bool(card.get("reference_only"))
            or domain == "триз"
        )
    ):
        card["function_keys"] = list(dict.fromkeys(keys))
        return
    for key in engineering_functions.classify_text(text):
        if key not in keys:
            keys.append(key)
    card["function_keys"] = list(dict.fromkeys(keys))


def _apply_effect_enrichments(
    cards: list[dict[str, Any]], data_dir: Path
) -> None:
    """Применить выборочное структурирование справочных эффектов.

    Поля берутся из сохранённого архива Effects Database; условия, шаги и
    проверки не досочиняются, статус source_checked и reference_only остаются.
    """
    path = data_dir / "knowledge_sources" / "effect_enrichments.json"
    if not path.is_file():
        return
    try:
        data = _load_json(path)
    except (OSError, ValueError):
        return
    entries = data.get("entries") if isinstance(data, dict) else None
    if not isinstance(entries, dict):
        return
    for card in cards:
        card_id = str(card.get("id") or "")
        item = entries.get(card_id)
        if not isinstance(item, dict):
            continue
        record = card.get("record")
        if not isinstance(record, dict):
            continue
        if record.get("effect_enrichment_applied") is True:
            continue
        maturity = _clean(item.get("maturity"))
        if maturity:
            record["maturity"] = maturity
        functions = [
            _clean(value)
            for value in item.get("functions", []) or []
            if _clean(value)
        ]
        if functions:
            record["functions"] = functions
            available_keys = set(engineering_functions.function_keys())
            key_list = [key for key in functions if key in available_keys]
            if not key_list:
                key_list = engineering_functions.keys_for_tags(functions)
            card["function_keys"] = key_list
            function_text = engineering_functions.function_search_text(key_list)
            if function_text:
                card["fields"] = [
                    *card.get("fields", []),
                    (function_text, 3),
                ]
                card["text"] = (str(card.get("text", "")) + " " + function_text).strip()
        record["enrichment_basis"] = _clean(item.get("basis"))
        record["source_evidence"] = [
            dict(item_)
            for item_ in item.get("source_evidence", [])
            if isinstance(item_, dict)
        ]
        record["effect_enrichment_applied"] = True


def _apply_principle_enrichments(
    cards: list[dict[str, Any]], data_dir: Path
) -> None:
    """Дополнить базовые карточки P-01…P-40 версионируемыми источниками.

    Исходные JSON не изменяются; сведения TRIZ-bytes (CC BY-NC 4.0) и WUMM
    (Apache-2.0) добавляются только в поисковые поля и record с сохранением
    ссылок. Разные приёмы не объединяются и карточки не дублируются.
    """
    path = data_dir / "knowledge_sources" / "principle_enrichments.json"
    if not path.is_file():
        return
    try:
        data = _load_json(path)
    except (OSError, ValueError):
        return
    if not isinstance(data, dict) or not isinstance(data.get("principles"), dict):
        return
    items = data["principles"]
    for card in cards:
        if card.get("kind") != "principle":
            continue
        record = card.get("record")
        if not isinstance(record, dict):
            continue
        item = items.get(str(record.get("number")))
        if not isinstance(item, dict):
            continue
        existing_aliases = list(card.get("aliases", []))
        added_aliases: list[str] = []
        for raw_alias in item.get("aliases", []) or []:
            alias = _clean(raw_alias)
            if (
                alias
                and alias != card.get("name")
                and alias not in existing_aliases
            ):
                existing_aliases.append(alias)
                added_aliases.append(alias)
        if added_aliases:
            card["aliases"] = existing_aliases
            alias_text = " ".join(added_aliases)
            card["text"] = (str(card.get("text", "")) + " " + alias_text).strip()
            card["fields"] = [
                *card.get("fields", []),
                (alias_text, 3),
            ]
        details = [
            _clean(detail)
            for detail in item.get("details", []) or []
            if _clean(detail)
        ]
        if details:
            detail_text = " ".join(details)
            card["text"] = (
                str(card.get("text", "")) + " " + detail_text
            ).strip()
            card["fields"] = [
                *card.get("fields", []),
                (detail_text, 2),
            ]
        sources = item.get("sources")
        if isinstance(sources, list):
            normalized_sources = [
                source for source in sources if isinstance(source, dict)
            ]
            if normalized_sources:
                record["source_enrichments"] = normalized_sources
                card["source_enrichments"] = list(normalized_sources)
        _add_function_metadata(card, str(card.get("text", "")))


def _build_static_cards_impl(
    *,
    project_root: Path | None = None,
    include_bundled_packs: bool = True,
    workbook_path: Path | None = None,
    effects_path: Path | None = None,
    supplement_path: Path | None = None,
    seed_path: Path | None = None,
) -> list[dict[str, Any]]:
    root = Path(project_root) if project_root is not None else PROJECT_ROOT
    data_dir = root / "src" / "triz_dss" / "infrastructure" / "data"
    workbook_path = Path(workbook_path) if workbook_path else data_dir / "workbook_knowledge.json"
    effects_path = Path(effects_path) if effects_path else data_dir / "effects.json"
    supplement_path = (
        Path(supplement_path)
        if supplement_path
        else root / "tools" / "data" / "triz_supplement.json"
    )
    seed_path = Path(seed_path) if seed_path else data_dir.parent / "seed.py"
    workbook = _load_json(workbook_path)
    effects = _load_json(effects_path)
    supplement = _load_json(supplement_path)
    rules = workbook.get("rules")
    effect_cards = effects.get("cards")
    if not isinstance(rules, list) or not isinstance(effect_cards, list):
        raise TypeError("Неожиданная структура встроенных JSON знаний")
    principles = load_principles(seed_path)
    cards: list[dict[str, Any]] = []

    rules_by_principle: dict[int, list[dict[str, Any]]] = defaultdict(list)
    for rule in rules:
        rules_by_principle[int(rule.get("principle", 0))].append(rule)

    for rule in rules:
        number = int(rule.get("principle", 0))
        principle_name = principles[number - 1] if 1 <= number <= len(principles) else ""
        fields = [
            (_clean(rule.get("object")), 4),
            (_clean(rule.get("goal")), 4),
            (_clean(rule.get("idea")), 4),
            (principle_name, 3),
            (_clean(rule.get("rationale")), 3),
            (_clean(rule.get("question")), 2),
            (_clean(rule.get("risks")), 1),
            (_clean(rule.get("steps")), 1),
            (_clean(rule.get("metric")), 1),
            (_clean(rule.get("criterion")), 1),
            (_clean(rule.get("domain")), 1),
        ]
        text = " ".join(
            part for part in (
                _clean(rule.get("domain")), _clean(rule.get("object")),
                _clean(rule.get("goal")), principle_name, _clean(rule.get("idea")),
                _clean(rule.get("rationale")), _clean(rule.get("question")),
                _clean(rule.get("risks")), _clean(rule.get("steps")),
                _clean(rule.get("metric")), _clean(rule.get("criterion")),
            ) if part
        )
        card = {
            "id": str(rule.get("id", "")),
            "kind": "rule",
            "name": f"{_clean(rule.get('object'))} — {_clean(rule.get('goal'))}",
            "summary": _clean(rule.get("idea")),
            "fields": fields,
            "text": text,
            "source": f"{WORKBOOK_PATH.relative_to(PROJECT_ROOT).as_posix()}#{rule.get('id')}",
            "status": "base",
            "record": rule,
            "aliases": [],
        }
        _add_function_metadata(card, text)
        cards.append(card)

    for card in effect_cards:
        original = card.get("original") if isinstance(card.get("original"), dict) else {}
        functions = " ".join(_as_text_list(card.get("functions")))
        fields = [
            (_clean(card.get("name")), 4),
            (_clean(card.get("goal")), 4),
            (_clean(card.get("summary")), 4),
            (_clean(card.get("question")), 2),
            (functions, 1),
            (_clean(card.get("domain")), 1),
            (
                " ".join(
                    _clean(original.get(key))
                    for key in ("name", "description", "example", "conditions", "limits", "sideEffects")
                ),
                1,
            ),
        ]
        text = _effect_text(card)
        item = {
            "id": str(card.get("id", "")),
            "kind": "effect",
            "name": _clean(card.get("name")),
            "summary": _clean(card.get("summary")),
            "fields": fields,
            "text": text,
            "source": f"src/triz_dss/infrastructure/data/effects.json#{card.get('id')}",
            "status": _clean(card.get("status")) or "unknown",
            "record": card,
            "aliases": [],
            "license": "Open Effects Catalog 2026.12.2",
        }
        _add_function_metadata(item, text)
        cards.append(item)

    for number, name in enumerate(principles, start=1):
        linked = rules_by_principle.get(number, [])
        examples = " ".join(
            f"{_clean(rule.get('object'))}: {_clean(rule.get('goal'))}" for rule in linked
        )
        text = f"{name}. {examples}".strip()
        card = {
            "id": f"P-{number:02d}",
            "kind": "principle",
            "name": name,
            "summary": f"Приём {number} из справочника 40 приёмов: {name}",
            "fields": [(name, 4), (examples, 1)],
            "text": text,
            "source": f"src/triz_dss/infrastructure/seed.py#PRINCIPLES[P-{number:02d}]",
            "status": "base",
            "record": {
                "number": number, "name": name,
                "rule_ids": [str(rule.get("id")) for rule in linked],
            },
            "aliases": [],
        }
        _add_function_metadata(card, text)
        cards.append(card)

    for group in ("methods", "mechanisms"):
        default_kind = "method" if group == "methods" else "mechanism"
        for raw_item in supplement.get(group, []):
            item = {**raw_item, "kind": raw_item.get("kind") or default_kind}
            fields = [
                (_clean(item.get("name")), 4),
                (_clean(item.get("purpose")), 4),
                (_clean(item.get("mechanism")), 4),
                (" ".join(item.get("conditions", [])), 2),
                (" ".join(item.get("contraindications", [])), 2),
                (" ".join(item.get("steps", [])), 2),
                (" ".join(item.get("check", [])), 1),
                (_clean(item.get("domain")), 1),
                (" ".join(item.get("aliases", [])), 2),
            ]
            text = _supplement_text(item)
            card = {
                "id": item["id"],
                "kind": item["kind"],
                "name": item["name"],
                "summary": item["purpose"],
                "fields": [pair for pair in fields if pair[0]],
                "text": text,
                "source": f"tools/data/triz_supplement.json#{item['id']}",
                "status": item["status"],
                "record": item,
                "aliases": list(item.get("aliases", [])),
            }
            _add_function_metadata(card, text)
            cards.append(card)

    _apply_principle_enrichments(cards, data_dir)

    if include_bundled_packs:
        pack_dir = data_dir / "knowledge_packs"
        if pack_dir.is_dir():
            for path in sorted(pack_dir.glob("*.json")):
                try:
                    package = knowledge_pack.load_package(path)
                except ValueError:
                    continue
                for entry in package.entries:
                    cards.append(knowledge_pack.entry_to_card(entry, package))
    _apply_effect_enrichments(cards, data_dir)
    return cards


@lru_cache(maxsize=8)
def _cached_static_cards(
    project_root: Path | None,
    include_bundled_packs: bool,
    workbook_path: Path | None,
    effects_path: Path | None,
    supplement_path: Path | None,
    seed_path: Path | None,
) -> tuple[dict[str, Any], ...]:
    return tuple(
        _build_static_cards_impl(
            project_root=project_root,
            include_bundled_packs=include_bundled_packs,
            workbook_path=workbook_path,
            effects_path=effects_path,
            supplement_path=supplement_path,
            seed_path=seed_path,
        )
    )


def build_static_cards(
    *,
    project_root: Path | None = None,
    include_bundled_packs: bool = True,
    workbook_path: Path | None = None,
    effects_path: Path | None = None,
    supplement_path: Path | None = None,
    seed_path: Path | None = None,
) -> list[dict[str, Any]]:
    cached = _cached_static_cards(
        project_root, include_bundled_packs, workbook_path, effects_path,
        supplement_path, seed_path,
    )
    return [copy.deepcopy(card) for card in cached]


@dataclass(frozen=True)
class CatalogSnapshot:
    cards: tuple[dict[str, Any], ...]
    digest: str
    source: str = "static"
    db_path: str | None = None
    db_entries: int = 0
    packages: tuple[str, ...] = ()

    def stats(self) -> dict[str, Any]:
        counts: dict[str, int] = defaultdict(int)
        for card in self.cards:
            counts[str(card.get("kind"))] += 1
        return {
            "cards_total": len(self.cards),
            "kinds": dict(sorted(counts.items())),
            "digest": self.digest,
            "source": self.source,
            "db_path": self.db_path,
            "packages": list(self.packages),
        }


def cards_digest(cards: list[dict[str, Any]] | tuple[dict[str, Any], ...]) -> str:
    payload = [
        {
            "id": card.get("id"),
            "kind": card.get("kind"),
            "name": card.get("name"),
            "summary": card.get("summary"),
            "text": card.get("text"),
            "status": card.get("status"),
            "source": card.get("source"),
            "fields": card.get("fields"),
            "aliases": card.get("aliases", []),
            "function_keys": card.get("function_keys", []),
        }
        for card in cards
    ]
    raw = json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def _connect_readonly(db_path: Path) -> sqlite3.Connection | None:
    path = Path(db_path)
    if not path.is_file():
        return None
    try:
        connection = sqlite3.connect(f"file:{path}?mode=ro", uri=True, timeout=2.0)
    except sqlite3.Error:
        return None
    connection.row_factory = sqlite3.Row
    return connection


def _table_exists(connection: sqlite3.Connection, name: str) -> bool:
    try:
        row = connection.execute(
            "SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (name,)
        ).fetchone()
    except sqlite3.Error:
        return False
    return row is not None


def _safe_rows(
    connection: sqlite3.Connection, sql: str, params: tuple[Any, ...] = ()
) -> list[sqlite3.Row]:
    try:
        return list(connection.execute(sql, params))
    except sqlite3.Error:
        return []


def _template_texts(
    connection: sqlite3.Connection, enabled_only: bool = True
) -> dict[str, list[dict[str, Any]]]:
    if not _table_exists(connection, "solution_templates"):
        return {}
    where = "WHERE enabled=1" if enabled_only else ""
    rows = _safe_rows(
        connection,
        f"SELECT id, title, rule_id, recommendation, risks, enabled FROM solution_templates {where}",
    )
    by_rule: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for row in rows:
        by_rule[str(row["rule_id"])].append(dict(row))
    return by_rule


def _apply_db_overlay(
    base_cards: list[dict[str, Any]],
    db_path: Path,
    bundled_pack_ids: set[str],
) -> tuple[list[dict[str, Any]], int, tuple[str, ...]]:
    connection = _connect_readonly(db_path)
    if connection is None:
        return base_cards, 0, ()
    try:
        cards = [dict(card) for card in base_cards]
        cards_by_id = {str(card["id"]): card for card in cards}
        entries: dict[str, dict[str, Any]] = {}
        db_known_ids: set[str] = set()
        package_names: list[str] = []
        if _table_exists(connection, "knowledge_entries"):
            for row in _safe_rows(
                connection,
                "SELECT e.id, e.kind, e.name, e.summary, e.domain, e.status, e.provenance, "
                "e.license, e.payload, e.content_hash, e.enabled, e.origin, e.package_id, "
                "p.package_id AS pkg_id, p.title AS pkg_title, p.version AS pkg_version, "
                "p.license AS pkg_license, p.source AS pkg_source, p.meta AS pkg_meta "
                "FROM knowledge_entries e LEFT JOIN knowledge_packages p "
                "ON p.package_id = e.package_id ORDER BY e.id",
            ):
                card_id = str(row["id"])
                db_known_ids.add(card_id)
                if not bool(row["enabled"]):
                    entries[card_id] = {"__disabled__": True}
                    continue
                payload = json.loads(row["payload"]) if row["payload"] else {}
                if not isinstance(payload, dict):
                    payload = {}
                payload = {
                    **payload,
                    "id": card_id,
                    "kind": str(row["kind"]),
                    "name": str(row["name"]),
                    "domain": str(row["domain"]),
                    "summary": str(row["summary"]),
                    "status": str(row["status"]),
                    "sources": payload.get("sources", []),
                }
                package_meta = {
                    "package_id": row["pkg_id"] or row["package_id"],
                    "title": row["pkg_title"] or "",
                    "version": row["pkg_version"] or "",
                    "license": row["pkg_license"] or row["license"] or "",
                    "source": row["pkg_source"] or str(row["provenance"] or ""),
                    "path": None,
                }
                pseudo_package = knowledge_pack.LoadedPackage(
                    package_id=str(package_meta["package_id"] or row["origin"] or "imported"),
                    title=str(package_meta["title"] or "Импортированный пакет"),
                    version=str(package_meta["version"] or ""),
                    license=str(package_meta["license"] or ""),
                    source=str(package_meta["source"] or ""),
                    description="",
                    checksum=str(row["content_hash"] or ""),
                    entries=(),
                )
                card = knowledge_pack.entry_to_card(payload, pseudo_package)
                card["record"]["package_id"] = row["package_id"]
                card["record"]["license"] = row["license"]
                card["source"] = f"knowledge_entries#{card_id}"
                card["origin"] = str(row["origin"] or "imported")
                entries[card_id] = card
                if row["pkg_id"]:
                    package_names.append(str(row["pkg_id"]))

        # Статические пакеты не дублируют уже учтённые в БД ID (включая отключённые).
        cards = [
            card for card in cards
            if not (str(card["id"]) in bundled_pack_ids and str(card["id"]) in db_known_ids)
        ]
        cards_by_id = {str(card["id"]): card for card in cards}

        aliases: dict[str, list[str]] = defaultdict(list)
        links: dict[str, list[dict[str, str]]] = defaultdict(list)
        if _table_exists(connection, "knowledge_aliases"):
            for row in _safe_rows(
                connection,
                "SELECT card_id, alias, normalized_alias, language FROM knowledge_aliases ORDER BY id",
            ):
                aliases[str(row["card_id"])].append(str(row["alias"]))
        if _table_exists(connection, "knowledge_links"):
            for row in _safe_rows(
                connection,
                "SELECT from_id, to_id, relation FROM knowledge_links ORDER BY id",
            ):
                from_id = str(row["from_id"])
                links[from_id].append(
                    {"to": str(row["to_id"]), "relation": str(row["relation"])}
                )
                # Обратная связь для обнаружения связанных карточек.
                if from_id not in {str(x.get("to")) for x in links[str(row["to_id"])]}:
                    links[str(row["to_id"])].append(
                        {"to": from_id, "relation": f"inverse:{row['relation']}"}
                    )

        # Правила/шаблоны SQLite: отключение базовых и новые пользовательские правила.
        templates_by_rule = _template_texts(connection)
        if _table_exists(connection, "production_rules"):
            rule_rows = _safe_rows(
                connection,
                "SELECT id, conditions, conclusion, priority, enabled, provenance, flow, "
                "answer_spec, question FROM production_rules ORDER BY id",
            )
            existing_rule_ids = {str(row["id"]) for row in rule_rows}
            for row in rule_rows:
                rule_id = str(row["id"])
                if rule_id.startswith("WB_R-") and not rule_id.endswith("_ALT"):
                    base_id = rule_id.removeprefix("WB_")
                    base_card = cards_by_id.get(base_id)
                    if base_card is not None:
                        if not bool(row["enabled"]):
                            base_card["_remove"] = True
                            continue
                        templates = templates_by_rule.get(rule_id, [])
                        if templates:
                            text_parts = [
                                f"{t['title']} {t['recommendation']} {t['risks']}"
                                for t in templates
                            ]
                            extra = " ".join(text_parts)
                            base_card["text"] = (
                                str(base_card.get("text", "")) + " " + extra
                            ).strip()
                            base_record = base_card.get("record")
                            if isinstance(base_record, dict):
                                base_record["templates"] = templates
                            base_card["fields"] = [
                                *base_card.get("fields", []),
                                (extra, 2),
                            ]
                            for template in templates:
                                if template["title"] not in base_card.get("aliases", []):
                                    base_card.setdefault("aliases", []).append(str(template["title"]))
                    continue
                if rule_id.startswith("WB_R-") and rule_id.endswith("_ALT"):
                    continue
                if not bool(row["enabled"]):
                    continue
                templates = templates_by_rule.get(rule_id, [])
                first_title = str(templates[0]["title"]) if templates else ""
                question = str(row["question"] or "")
                conditions = json.loads(row["conditions"]) if row["conditions"] else {}
                conclusion = json.loads(row["conclusion"]) if row["conclusion"] else {}
                template_text = " ".join(
                    f"{t['title']} {t['recommendation']} {t['risks']}" for t in templates
                )
                name = first_title or (question[:180] if question else f"Правило {rule_id}")
                summary = str(templates[0]["recommendation"]) if templates else (
                    question or str(row["provenance"] or "Пользовательское правило")
                )
                condition_values = " ".join(
                    str(value)
                    for value in _flatten_condition_values(conditions)
                )
                text = " ".join(
                    part for part in (
                        name, summary, question, condition_values, str(row["provenance"] or ""),
                        template_text,
                    ) if part
                )
                new_rule_card: dict[str, Any] = {
                    "id": rule_id,
                    "kind": "rule",
                    "name": name,
                    "summary": summary,
                    "fields": [
                        (name, 4), (summary, 4), (question, 2),
                        (condition_values, 2), (template_text, 2),
                        (str(row["provenance"] or ""), 1),
                    ],
                    "text": text,
                    "source": f"sqlite:production_rules#{rule_id}",
                    "status": "user_rule",
                    "record": {
                        "id": rule_id,
                        "conditions": conditions,
                        "conclusion": conclusion,
                        "provenance": str(row["provenance"] or ""),
                        "question": question or None,
                        "templates": templates,
                    },
                    "aliases": [str(t["title"]) for t in templates if t.get("title")],
                }
                new_rule_card["fields"] = [
                    pair for pair in new_rule_card["fields"] if pair[0]
                ]
                _add_function_metadata(new_rule_card, text)
                cards_by_id[rule_id] = new_rule_card
            # Отключение при отсутствии строки правила не трактуется как удаление.
            del existing_rule_ids

        if _table_exists(connection, "principles"):
            for row in _safe_rows(connection, "SELECT id, name, enabled FROM triz_principles ORDER BY id"):
                principle_card = cards_by_id.get(f"P-{int(row['id']):02d}")
                if principle_card is None:
                    continue
                if not bool(row["enabled"]):
                    principle_card["_remove"] = True
                elif str(row["name"]).strip():
                    principle_name = str(row["name"]).strip()
                    principle_card["name"] = principle_name
                    principle_record = principle_card.get("record")
                    if isinstance(principle_record, dict):
                        principle_record["name"] = principle_name

        # Отключения и правки базовых карточек.
        if _table_exists(connection, "knowledge_overrides"):
            for row in _safe_rows(
                connection,
                "SELECT card_id, enabled, status, note FROM knowledge_overrides ORDER BY card_id",
            ):
                override_id = str(row["card_id"])
                override_card = cards_by_id.get(override_id)
                if override_card is None:
                    continue
                if not bool(row["enabled"]):
                    override_card["_remove"] = True
                elif row["status"]:
                    override_card["status"] = str(row["status"])

        # Импортированные/пользовательские записи.
        for card_id, entry in entries.items():
            if entry.get("__disabled__"):
                existing = cards_by_id.get(card_id)
                if existing is not None:
                    existing["_remove"] = True
                continue
            cards_by_id[card_id] = entry

        # Алиасы импортированного словаря XLSX (phrase -> canonical) обогащают
        # поисковые поля карточек соответствующей области, если каноническое
        # слово уже встречается в карточке.
        if _table_exists(connection, "lexical_aliases") and _table_exists(connection, "domains"):
            try:
                alias_rows = _safe_rows(
                    connection,
                    "SELECT d.name AS domain, a.phrase, a.canonical FROM lexical_aliases a "
                    "JOIN domains d ON d.id = a.domain_id WHERE d.enabled = 1",
                )
            except sqlite3.Error:
                alias_rows = []
            for row in alias_rows:
                domain = str(row["domain"] or "").casefold()
                phrase = str(row["phrase"] or "").strip()
                canonical = str(row["canonical"] or "").strip().casefold()
                if not domain or not phrase or not canonical:
                    continue
                for aliased_card in cards_by_id.values():
                    raw_card_record = aliased_card.get("record")
                    card_record: dict[str, Any] = (
                        raw_card_record if isinstance(raw_card_record, dict) else {}
                    )
                    card_domain = str(card_record.get("domain") or "").strip().casefold()
                    if card_domain != domain:
                        continue
                    haystack = (
                        str(aliased_card.get("text") or "") + " "
                        + str(aliased_card.get("name") or "")
                    ).casefold()
                    if canonical in haystack and phrase not in str(aliased_card.get("aliases", [])):
                        aliased_card.setdefault("aliases", []).append(phrase)
                        aliased_card["fields"] = [
                            *aliased_card.get("fields", []), (phrase, 3)
                        ]
                        aliased_card["text"] = (
                            str(aliased_card.get("text") or "") + " " + phrase
                        ).strip()

        # Алиасы и связи.
        for alias_card_id, alias_values in aliases.items():
            alias_card = cards_by_id.get(alias_card_id)
            if alias_card is None:
                continue
            existing_aliases = list(alias_card.get("aliases", []))
            for alias in alias_values:
                if alias not in existing_aliases:
                    existing_aliases.append(alias)
            alias_card["aliases"] = existing_aliases
            if alias_values:
                alias_text = " ".join(alias_values)
                alias_card["text"] = (
                    str(alias_card.get("text", "")) + " " + alias_text
                ).strip()
                alias_card["fields"] = [
                    *alias_card.get("fields", []), (alias_text, 3)
                ]
        for link_card_id, link_values in links.items():
            link_card = cards_by_id.get(link_card_id)
            if link_card is None:
                continue
            raw_link_record = link_card.get("record")
            link_record: dict[str, Any] = (
                raw_link_record if isinstance(raw_link_record, dict) else {}
            )
            current_links = list(link_record.get("links", []))
            known_links = {
                (str(x.get("to")), str(x.get("relation")))
                for x in current_links if isinstance(x, dict)
            }
            for link_entry in link_values:
                link_key = (str(link_entry["to"]), str(link_entry["relation"]))
                if link_key not in known_links:
                    current_links.append(link_entry)
                    known_links.add(link_key)
            link_record["links"] = current_links
            link_card["record"] = link_record
            link_card["links"] = link_values

        result = [card for card in cards_by_id.values() if not card.get("_remove")]
        for card in result:
            card.pop("_remove", None)
        return result, len(entries), tuple(sorted(set(package_names)))
    finally:
        connection.close()


def _flatten_condition_values(condition: Any) -> list[Any]:
    values: list[Any] = []
    if isinstance(condition, dict):
        if "value" in condition:
            values.append(condition.get("value"))
        for key, value in condition.items():
            if key not in {"value", "fact", "operator"}:
                values.extend(_flatten_condition_values(value))
    elif isinstance(condition, list):
        for item in condition:
            values.extend(_flatten_condition_values(item))
    return values


def load_catalog_snapshot(
    *,
    db_path: Path | None = None,
    include_bundled_packs: bool = True,
    project_root: Path | None = None,
) -> CatalogSnapshot:
    static = build_static_cards(
        project_root=project_root, include_bundled_packs=include_bundled_packs
    )
    cards = list(static)
    source = "static"
    db_used: str | None = None
    db_entries = 0
    packages: tuple[str, ...] = ()
    if db_path is not None:
        path = Path(db_path)
        if path.is_file():
            if include_bundled_packs:
                bundled_ids = {
                    str(card["id"]) for card in static if card.get("package_id")
                }
            else:
                bundled_ids = set()
            # При выключенных встроенных паках базовые карточки совпадают со static.
            cards, db_entries, packages = _apply_db_overlay(cards, path, bundled_ids)
            # Применить справочные обогащения и к карточкам, прочитанным из SQLite.
            data_dir = (
                Path(project_root) / "src" / "triz_dss" / "infrastructure" / "data"
                if project_root is not None
                else DATA_DIR
            )
            _apply_effect_enrichments(cards, data_dir)
            source = "sqlite"
            db_used = str(path)
    elif include_bundled_packs is False:
        cards = static
    digest = cards_digest(cards)
    return CatalogSnapshot(
        cards=tuple(cards),
        digest=digest,
        source=source,
        db_path=db_used,
        db_entries=db_entries,
        packages=packages,
    )


def build_cards(
    *,
    db_path: Path | None = None,
    include_bundled_packs: bool = True,
    project_root: Path | None = None,
) -> list[dict[str, Any]]:
    return list(
        load_catalog_snapshot(
            db_path=db_path,
            include_bundled_packs=include_bundled_packs,
            project_root=project_root,
        ).cards
    )


def cards_by_id(cards: list[dict[str, Any]]) -> dict[str, dict[str, Any]]:
    return {str(card["id"]): card for card in cards}

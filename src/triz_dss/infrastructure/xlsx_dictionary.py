"""Предпросмотр и транзакционное добавление словаря из книги XLSX."""

from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path
from typing import Any
from zipfile import ZipFile

from sqlalchemy import insert, select
from sqlalchemy.orm import Session

from triz_dss.engine.text import tokenize
from triz_dss.infrastructure.domain_repository import list_domains, parse_keywords
from triz_dss.infrastructure.models import Domain, DomainKeyword, LexicalAlias

AliasKey = tuple[str, str, str]


@dataclass
class DictionaryPlan:
    domains: set[str]
    keywords: set[tuple[str, str]]
    aliases: dict[AliasKey, str]
    skipped: int
    other_sheets: list[str]

    def summary(self) -> str:
        examples = [f"{name}: {phrase} → {canonical}"
                    for (name, _, phrase), canonical in self.aliases.items()]
        examples.extend(f"{name}: {term}" for name, term in sorted(self.keywords))
        return (
            f"Новых областей: {len(self.domains)}. Ключевых слов: {len(self.keywords)}. "
            f"Выражений для объектов и целей: {len(self.aliases)}.\n"
            f"Пропущено строк словаря: {self.skipped} "
            "(дубли, отключённые области, контекстные и неподдерживаемые термины).\n"
            "Веса не применяются. Правила и решения не загружаются.\n"
            "Необработанные листы: " + (", ".join(self.other_sheets) or "нет")
            + ("\n\nПримеры добавлений:\n" + "\n".join(examples[:4]) if examples else "")
        )


def _rows(sheet: Any, required: set[str]) -> Iterator[tuple[str, dict[str, str]]]:
    sheet.reset_dimensions()
    rows = sheet.iter_rows(max_col=64)
    header = [str(c.value or "").strip().casefold() for c in next(rows, ())]
    keys = [key for key in header if key]
    if len(set(keys)) != len(keys) or not required.issubset(keys):
        raise ValueError(f"{sheet.title}: проверьте уникальность заголовков и поля "
                         + ", ".join(sorted(required)))
    for index, cells in enumerate(rows, 2):
        where = f"{sheet.title}, строка {index}"
        if index > 100001:
            raise ValueError(f"{where}: слишком много строк")
        if any(c.data_type in ("f", "e") for c in cells):
            raise ValueError(f"{where}: формулы и ошибки Excel недопустимы")
        row = {k: " ".join(str(c.value).split()) for k, c in zip(header, cells, strict=True)
               if k and c.value is not None}
        if not any(row.values()):
            continue
        for key in required:
            if not row.get(key):
                raise ValueError(f"{where}: отсутствует {key}")
        yield where, row


def _flag(row: dict[str, str], key: str, where: str, default: bool) -> bool:
    value = row.get(key, "").casefold()
    if not value:
        return default
    if value not in {"true", "false", "0", "1", "да", "нет"}:
        raise ValueError(f"{where}: неверный флаг {key}")
    return value in {"true", "1", "да"}


def preview_dictionary(path: Path, db: Session) -> DictionaryPlan:
    from openpyxl import load_workbook  # type: ignore[import-untyped]

    if path.suffix.casefold() != ".xlsx":
        raise ValueError("Выберите книгу XLSX")
    with ZipFile(path) as archive:
        if sum(item.file_size for item in archive.infolist()) > 128 * 1024**2:
            raise ValueError("Размер распакованной книги превышает 128 МБ")
    book = load_workbook(path, read_only=True, data_only=False, keep_links=False)
    try:
        sheets = {sheet.title.strip().casefold(): sheet for sheet in book.worksheets}
        if len(sheets) != len(book.worksheets) or not {"domains", "dictionary"} <= sheets.keys():
            raise ValueError("Ожидаются уникальные листы Domains и Dictionary")
        plan = DictionaryPlan(set(), set(), {}, 0, [
            v.title for k, v in sheets.items() if k not in {"domains", "dictionary"}
        ])
        existing = {d.name.casefold(): d for d in list_domains(db)}
        known = {(d.name, word.term) for d in existing.values() for word in d.keywords}
        stored = {(name, item.kind, item.phrase): item.canonical for item, name in
                  db.execute(select(LexicalAlias, Domain.name).join(Domain))}
        domains: dict[str, str | None] = {}
        names: set[str] = set()
        for where, row in _rows(sheets["domains"], {"domain_id", "domain_name"}):
            ref, name = row["domain_id"], row["domain_name"].casefold()
            if ref in domains or name in names or len(name) > 200:
                raise ValueError(f"{where}: повтор области или слишком длинное имя")
            names.add(name)
            old = existing.get(name)
            active = _flag(row, "enabled", where, True) and (old is None or old.enabled)
            domains[ref] = (old.name if old else name) if active else None
        required = {"domain_id", "term", "term_type"}
        for where, row in _rows(sheets["dictionary"], required):
            ref = row["domain_id"]
            if ref not in domains:
                raise ValueError(f"{where}: неизвестный domain_id {ref}")
            domain = domains[ref]
            kind, phrase = row["term_type"].casefold(), row["term"].casefold()
            if (not domain or kind not in {"domain", "object", "goal"}
                    or _flag(row, "context_required", where, False)
                    or _flag(row, "is_ambiguous", where, False)):
                plan.skipped += 1
                continue
            if len(phrase) > 300:
                raise ValueError(f"{where}: выражение длиннее 300 символов")
            if kind == "domain":
                tokens = tokenize(phrase)
                if len(tokens) != 1 or tokens[0].original != phrase:
                    plan.skipped += 1
                    continue
                term = parse_keywords(tokens[0].lemma)[0]
                pair = (domain, term)
                if pair in known or pair in plan.keywords:
                    plan.skipped += 1
                    continue
                plan.keywords.add(pair)
            else:
                canonical = row.get("canonical_term", "").casefold()
                if not canonical or len(canonical) > 300 or not tokenize(phrase):
                    raise ValueError(f"{where}: проверьте term и canonical_term")
                key = (domain, kind, phrase)
                previous = plan.aliases.get(key, stored.get(key))
                if previous is not None:
                    if previous != canonical:
                        raise ValueError(f"{where}: конфликт значений для «{phrase}»")
                    plan.skipped += 1
                    continue
                plan.aliases[key] = canonical
            if domain.casefold() not in existing:
                plan.domains.add(domain)
        return plan
    finally:
        book.close()


def apply_dictionary(plan: DictionaryPlan, db: Session) -> None:
    domains = {d.name: d for d in list_domains(db)}
    for name in sorted(plan.domains):
        domain = Domain(name=name, enabled=True, provenance="Импорт словаря XLSX")
        db.add(domain)
        domains[name] = domain
    db.flush()
    for name, term in sorted(plan.keywords):
        db.add(DomainKeyword(domain_id=domains[name].id, term=term))
    if plan.aliases:
        db.execute(insert(LexicalAlias), [
            {"domain_id": domains[name].id, "kind": kind, "phrase": phrase, "canonical": canonical}
            for (name, kind, phrase), canonical in plan.aliases.items()
        ])
    db.flush()


def load_aliases(db: Session) -> list[dict[str, str]]:
    query = select(LexicalAlias, Domain.name).join(Domain).where(Domain.enabled.is_(True))
    return [{"domain": name, "kind": item.kind, "phrase": item.phrase,
             "canonical": item.canonical} for item, name in db.execute(query)]

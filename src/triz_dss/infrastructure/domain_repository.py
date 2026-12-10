"""Начальное наполнение и операции со словарём предметных областей."""

import re

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from triz_dss.engine.domains import DOMAIN_TERMS
from triz_dss.infrastructure.models import Domain, DomainKeyword

PROVENANCE = "Авторские словарные эвристики; требуют проверки"


def seed_domains(session: Session) -> None:
    """Повторное заполнение не заменяет пользовательские изменения."""
    existing = set(session.scalars(select(Domain.name)).all())
    for name, terms in DOMAIN_TERMS.items():
        if name not in existing:
            session.add(Domain(name=name, enabled=True, provenance=PROVENANCE,
                               keywords=[DomainKeyword(term=term) for term in sorted(terms)]))
    session.flush()


def list_domains(session: Session) -> list[Domain]:
    return list(session.scalars(select(Domain).options(selectinload(Domain.keywords)).order_by(Domain.name)).all())


def load_domain_terms(session: Session) -> dict[str, frozenset[str]]:
    return {item.name: frozenset(keyword.term for keyword in item.keywords)
            for item in list_domains(session) if item.enabled}


def parse_keywords(raw: str) -> tuple[str, ...]:
    terms = tuple(dict.fromkeys(part.strip().casefold() for part in raw.split(",") if part.strip()))
    if not terms:
        raise ValueError("Добавьте хотя бы одно ключевое слово в начальной форме.")
    if any(not re.fullmatch(r"[а-яёa-z0-9-]{1,100}", term) for term in terms):
        raise ValueError("Ключевые слова должны быть отдельными словами длиной до 100 символов.")
    return terms


def create_domain(session: Session, name: str, raw_keywords: str) -> Domain:
    name = name.strip()
    terms = parse_keywords(raw_keywords)
    if not name or len(name) > 200:
        raise ValueError("Укажите название области длиной до 200 символов.")
    if session.scalar(select(Domain.id).where(Domain.name == name)) is not None:
        raise ValueError("Такая область уже существует.")
    item = Domain(name=name, enabled=True, provenance="Пользовательская экспертная эвристика",
                  keywords=[DomainKeyword(term=term) for term in terms])
    session.add(item)
    session.flush()
    return item


def update_domain(session: Session, domain_id: int, raw_keywords: str, enabled: bool) -> None:
    terms = parse_keywords(raw_keywords)
    item = session.get(Domain, domain_id)
    if item is None:
        raise ValueError("Область не найдена.")
    existing = {keyword.term: keyword for keyword in item.keywords}
    for term, keyword in existing.items():
        if term not in terms:
            item.keywords.remove(keyword)
    for term in terms:
        if term not in existing:
            item.keywords.append(DomainKeyword(term=term))
    item.enabled = enabled
    session.flush()


def delete_domain(session: Session, domain_id: int) -> None:
    item = session.get(Domain, domain_id)
    if item is None:
        raise ValueError("Область не найдена.")
    if item.name in DOMAIN_TERMS:
        raise ValueError("Начальную область можно отключить; при удалении она будет восстановлена.")
    session.delete(item)
    session.flush()

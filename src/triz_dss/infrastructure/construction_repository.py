"""Хранение пользовательских языковых конструкций без произвольных regex."""

from sqlalchemy import select
from sqlalchemy.orm import Session

from triz_dss.engine.constructions import Construction, validate_construction
from triz_dss.infrastructure.models import LanguageConstruction

PROVENANCE = "Пользовательская языковая конструкция с заполнителями {X}/{Y}"


def list_constructions(session: Session) -> list[LanguageConstruction]:
    return list(session.scalars(select(LanguageConstruction).order_by(LanguageConstruction.id)).all())


def load_constructions(
    session: Session, *, enabled_only: bool = True,
) -> tuple[Construction, ...]:
    query = select(LanguageConstruction).order_by(LanguageConstruction.id)
    if enabled_only:
        query = query.where(LanguageConstruction.enabled.is_(True))
    return tuple(
        Construction(item.id, item.template, item.kind, item.enabled, item.provenance)
        for item in session.scalars(query).all()
    )


def _ensure_unique(session: Session, template: str, item_id: int | None = None) -> None:
    existing = session.scalar(
        select(LanguageConstruction).where(LanguageConstruction.template == template)
    )
    if existing is not None and existing.id != item_id:
        raise ValueError("Такая конструкция уже существует.")


def create_construction(session: Session, template: str, kind: str) -> LanguageConstruction:
    checked = validate_construction(template, kind)
    _ensure_unique(session, checked)
    item = LanguageConstruction(template=checked, kind=kind, enabled=True,
                                provenance=PROVENANCE)
    session.add(item)
    session.flush()
    return item


def update_construction(
    session: Session, item_id: int, template: str, kind: str, enabled: bool,
) -> None:
    item = session.get(LanguageConstruction, item_id)
    if item is None:
        raise ValueError("Конструкция не найдена.")
    checked = validate_construction(template, kind)
    _ensure_unique(session, checked, item.id)
    item.template = checked
    item.kind = kind
    item.enabled = enabled
    session.flush()


def delete_construction(session: Session, item_id: int) -> None:
    item = session.get(LanguageConstruction, item_id)
    if item is None:
        raise ValueError("Конструкция не найдена.")
    session.delete(item)
    session.flush()

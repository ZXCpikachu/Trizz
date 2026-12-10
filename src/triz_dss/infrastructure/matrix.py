"""Импорт только явно предоставленных ячеек с указанием источника."""

from collections.abc import Iterable
from dataclasses import dataclass

from sqlalchemy import select
from sqlalchemy.orm import Session

from triz_dss.infrastructure.models import (
    KnowledgeSource,
    MatrixCell,
    MatrixPrinciple,
    Parameter,
    Principle,
)


@dataclass(frozen=True)
class MatrixEntry:
    improving: int
    worsening: int
    principles: tuple[int, ...]


def import_matrix(session: Session, source_id: int, entries: Iterable[MatrixEntry]) -> int:
    """Вставить новые ячейки атомарно; существующие пользовательские данные не изменять.

    Пустой список приёмов обозначает подтверждённую пустую ячейку; отсутствие
    записи означает отсутствие данных. Фиксация транзакции остаётся вызывающему.
    """
    items = list(entries)
    if session.get(KnowledgeSource, source_id) is None:
        raise ValueError("Укажите существующий источник матрицы")
    keys: set[tuple[int, int]] = set()
    for item in items:
        key = (item.improving, item.worsening)
        if key in keys or not (1 <= item.improving <= 39 and 1 <= item.worsening <= 39):
            raise ValueError(f"Повторяющаяся или неверная ячейка: {key}")
        keys.add(key)
        if len(set(item.principles)) != len(item.principles) or any(not 1 <= p <= 40 for p in item.principles):
            raise ValueError(f"Неверные номера приёмов: {key}")
        if session.get(Parameter, item.improving) is None or session.get(Parameter, item.worsening) is None:
            raise ValueError(f"Параметр отсутствует: {key}")
        if any(session.get(Principle, p) is None for p in item.principles):
            raise ValueError(f"Приём отсутствует: {key}")
        if session.scalar(select(MatrixCell.id).where(MatrixCell.improving_id == item.improving,
                                                      MatrixCell.worsening_id == item.worsening)) is not None:
            raise ValueError(f"Ячейка уже существует: {key}")
    with session.begin_nested():
        for item in items:
            session.add(MatrixCell(improving_id=item.improving, worsening_id=item.worsening,
                                   source_id=source_id,
                                   principles=[MatrixPrinciple(principle_id=p) for p in item.principles]))
        session.flush()
    return len(items)


def lookup_matrix(session: Session, improving: int, worsening: int) -> tuple[int, ...] | None:
    cell = session.scalar(select(MatrixCell).where(MatrixCell.improving_id == improving,
                                                   MatrixCell.worsening_id == worsening))
    if cell is None:
        return None
    return tuple(sorted(link.principle_id for link in cell.principles))

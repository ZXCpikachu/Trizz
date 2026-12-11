"""Подтверждённые правки и пустые ячейки классической матрицы."""

import json
from importlib.resources import files
from typing import Annotated

from pydantic import BaseModel, Field
from sqlalchemy import select, tuple_
from sqlalchemy.orm import Session, selectinload

from triz_dss.infrastructure.models import KnowledgeSource, MatrixCell, MatrixPrinciple
from triz_dss.infrastructure.seed import (
    AGREED_MATRIX_SOURCE,
    seed_agreed_matrix_cells,
    seed_corroborated_matrix_cells,
    seed_verified_matrix_cells,
)

Coordinate = Annotated[str, Field(pattern=r"^(?:[1-9]|[1-3][0-9]),(?:[1-9]|[1-3][0-9])$")]
PrincipleNumber = Annotated[int, Field(strict=True, ge=1, le=40)]
PrincipleList = Annotated[list[PrincipleNumber], Field(min_length=1)]


class _Revision(BaseModel):
    previous: PrincipleList
    verified: PrincipleList | None


class _Review(BaseModel):
    revisions: dict[Coordinate, _Revision]
    empty: list[Coordinate]


def _coordinate(key: str) -> tuple[int, int]:
    row, col = key.split(",")
    return int(row), int(col)


def seed_classical_matrix(session: Session) -> None:
    """Заполнить стандартную матрицу и обновить неизменённые прежние записи."""
    resource = files("triz_dss.infrastructure").joinpath("data", "matrix_review.json")
    review = _Review.model_validate(json.loads(resource.read_text(encoding="utf-8")))
    revisions = {_coordinate(key): value for key, value in review.revisions.items()}
    empty = {_coordinate(key) for key in review.empty}
    if len(empty) != len(review.empty) or revisions.keys() & empty:
        raise ValueError("Повторяющиеся координаты в результатах сверки матрицы")
    for revision in revisions.values():
        for values in (revision.previous, revision.verified):
            if values is not None and len(set(values)) != len(values):
                raise ValueError("Повторяющиеся номера приёмов в результатах сверки матрицы")

    seed_verified_matrix_cells(session)
    seed_agreed_matrix_cells(session, skip=frozenset(revisions))
    seed_corroborated_matrix_cells(session)

    title = "Классическая матрица ТРИЗ: сверка 39 × 39"
    source = session.scalar(select(KnowledgeSource).filter_by(title=title))
    if source is None:
        source = KnowledgeSource(
            title=title,
            reference="docs/MATRIX_SOURCES.md ; https://www.altshuller.ru/triz/technique2.asp"
                      " ; https://portal.tpu.ru/SHARED/s/SUHANOV/academic/TRIZ/table_0.pdf"
                      " ; https://triz-akademie.de/downloads-von-der-triz-akademie/"
                      " ; https://triz.help/content/TRIZ/Modules/400-TRIZ-References/TRIZ-related/Stan%20Kaplan-Intro-to-TRIZ.pdf#page=54",
        )
        session.add(source)
        session.flush()
    legacy_id = session.scalar(select(KnowledgeSource.id).filter_by(title=AGREED_MATRIX_SOURCE))
    existing = {
        (cell.improving_id, cell.worsening_id): cell
        for cell in session.scalars(
            select(MatrixCell)
            .options(selectinload(MatrixCell.principles))
            .where(tuple_(MatrixCell.improving_id, MatrixCell.worsening_id).in_(sorted(revisions.keys() | empty)))
        )
    }

    for row, col in sorted(empty - existing.keys()):
        session.add(MatrixCell(improving_id=row, worsening_id=col, source_id=source.id))
    for (row, col), revision in revisions.items():
        cell = existing.get((row, col))
        if cell is not None:
            current = {link.principle_id for link in cell.principles}
            if cell.source_id != legacy_id or current != set(revision.previous):
                continue
        if revision.verified is None:
            if cell is not None:
                session.delete(cell)
            continue
        if cell is None:
            cell = MatrixCell(improving_id=row, worsening_id=col, source_id=source.id)
            session.add(cell)
        cell.source_id = source.id
        current_links = {link.principle_id: link for link in cell.principles}
        cell.principles = [
            current_links[number] if number in current_links else MatrixPrinciple(principle_id=number)
            for number in revision.verified
        ]
    session.flush()

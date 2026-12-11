from sqlalchemy import select
from sqlalchemy.orm import Session

from triz_dss.infrastructure.database import create_database_engine, migrate
from triz_dss.infrastructure.matrix import lookup_matrix
from triz_dss.infrastructure.models import MatrixCell, MatrixPrinciple
from triz_dss.infrastructure.seed import (
    seed_agreed_matrix_cells,
    seed_parameters,
    seed_principles,
    seed_verified_matrix_cells,
)


def test_matrix_seed_preserves_edits_and_leaves_uncorroborated_unknown(tmp_path):
    engine = create_database_engine(tmp_path / "kb.sqlite")
    migrate(engine)
    with Session(engine) as session:
        seed_principles(session)
        seed_parameters(session)
        seed_verified_matrix_cells(session)
        seed_agreed_matrix_cells(session)
        session.commit()
        assert len(session.scalars(select(MatrixCell)).all()) == 1185
        assert lookup_matrix(session, 1, 3) == (8, 15, 29, 34)
        assert lookup_matrix(session, 23, 20) == (12, 27, 28, 31)
        assert lookup_matrix(session, 19, 9) == (8, 35)
        assert lookup_matrix(session, 39, 34) is None
        assert lookup_matrix(session, 1, 4) is None
        cell = session.scalar(select(MatrixCell).where(
            MatrixCell.improving_id == 1, MatrixCell.worsening_id == 3))
        assert cell is not None
        cell.principles = [MatrixPrinciple(principle_id=1)]
        session.commit()
        seed_agreed_matrix_cells(session)
        session.commit()
        assert lookup_matrix(session, 1, 3) == (1,)
        assert len(session.scalars(select(MatrixCell)).all()) == 1185


def test_disputed_default_values_are_not_recommended_and_edits_survive(tmp_path):
    engine = create_database_engine(tmp_path / "kb.sqlite")
    migrate(engine)
    with Session(engine) as session:
        seed_principles(session)
        seed_parameters(session)
        seed_agreed_matrix_cells(session)
        session.commit()
        assert lookup_matrix(session, 2, 21) is None
        assert lookup_matrix(session, 7, 28) is None
        cell = session.scalar(select(MatrixCell).where(
            MatrixCell.improving_id == 2, MatrixCell.worsening_id == 21))
        assert cell is not None
        cell.principles = [MatrixPrinciple(principle_id=15)]
        session.commit()
        seed_agreed_matrix_cells(session)
        session.commit()
        assert lookup_matrix(session, 2, 21) == (15,)
        assert lookup_matrix(session, 7, 28) is None

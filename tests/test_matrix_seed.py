from sqlalchemy import func, select
from sqlalchemy.orm import Session

from triz_dss.infrastructure.database import create_database_engine, migrate
from triz_dss.infrastructure.matrix import MatrixEntry, import_matrix, lookup_matrix
from triz_dss.infrastructure.matrix_review import seed_classical_matrix
from triz_dss.infrastructure.models import KnowledgeSource, MatrixCell, MatrixPrinciple
from triz_dss.infrastructure.seed import (
    seed_agreed_matrix_cells,
    seed_corroborated_matrix_cells,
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


def test_corroborated_previous_values_are_available_and_edits_survive(tmp_path):
    engine = create_database_engine(tmp_path / "kb.sqlite")
    migrate(engine)
    with Session(engine) as session:
        seed_principles(session)
        seed_parameters(session)
        seed_agreed_matrix_cells(session)
        session.commit()
        assert lookup_matrix(session, 2, 21) == (15, 18, 19, 22)
        assert lookup_matrix(session, 7, 28) == (25, 26, 28)
        cell = session.scalar(select(MatrixCell).where(
            MatrixCell.improving_id == 2, MatrixCell.worsening_id == 21))
        assert cell is not None
        cell.principles = [MatrixPrinciple(principle_id=15)]
        session.commit()
        seed_agreed_matrix_cells(session)
        session.commit()
        assert lookup_matrix(session, 2, 21) == (15,)
        assert lookup_matrix(session, 7, 28) == (25, 26, 28)


def test_new_cells_are_loaded_without_overwriting_local_entries(tmp_path):
    engine = create_database_engine(tmp_path / "kb.sqlite")
    migrate(engine)
    with Session(engine) as session:
        seed_principles(session)
        seed_parameters(session)
        seed_verified_matrix_cells(session)
        seed_agreed_matrix_cells(session)
        source = KnowledgeSource(title="Локальный источник")
        session.add(source)
        session.flush()
        import_matrix(session, source.id, [MatrixEntry(3, 15, ()), MatrixEntry(3, 18, (40,))])
        session.commit()

        seed_corroborated_matrix_cells(session)
        session.commit()
        seed_corroborated_matrix_cells(session)
        session.commit()

        assert len(session.scalars(select(MatrixCell)).all()) == 1248
        assert lookup_matrix(session, 3, 15) == ()
        assert lookup_matrix(session, 3, 18) == (40,)
        assert lookup_matrix(session, 1, 4) is None
        assert lookup_matrix(session, 16, 24) == (10,)
        assert lookup_matrix(session, 35, 37) == (1,)
        assert lookup_matrix(session, 39, 34) == (1, 10, 25, 32)
        cell = session.scalar(select(MatrixCell).filter_by(improving_id=39, worsening_id=34))
        assert cell is not None
        published_source = session.get(KnowledgeSource, cell.source_id)
        assert published_source is not None
        assert "https://www.altshuller.ru/triz/technique2.asp" in published_source.reference


def test_review_upgrades_only_unchanged_defaults(tmp_path):
    engine = create_database_engine(tmp_path / "kb.sqlite")
    migrate(engine)
    with Session(engine) as session:
        seed_principles(session)
        seed_parameters(session)
        seed_agreed_matrix_cells(session)
        source = KnowledgeSource(title="Локальные данные")
        session.add(source)
        session.flush()
        import_matrix(session, source.id, [MatrixEntry(1, 4, (40,))])
        custom = session.scalar(select(MatrixCell).filter_by(improving_id=13, worsening_id=18))
        assert custom is not None
        custom.principles = []  # Пользователь подтвердил пустоту в ранее заполненной ячейке.
        session.commit()
        assert lookup_matrix(session, 19, 9) == (8, 35)
        assert lookup_matrix(session, 26, 28) == (2, 13, 28)

        for _ in range(2):
            seed_classical_matrix(session)
            session.commit()
            assert lookup_matrix(session, 19, 9) == (8, 15, 35)
            assert lookup_matrix(session, 26, 28) is None
            assert lookup_matrix(session, 13, 18) == ()
            assert lookup_matrix(session, 1, 4) == (40,)
            assert lookup_matrix(session, 16, 22) == ()
            assert lookup_matrix(session, 39, 39) == ()
            assert session.scalar(select(func.count()).select_from(MatrixCell)) == 1520
            assert session.scalar(
                select(func.count()).select_from(MatrixCell).where(~MatrixCell.principles.any())
            ) == 273


def test_review_preserves_user_assignment_in_unresolved_cell(tmp_path):
    engine = create_database_engine(tmp_path / "kb.sqlite")
    migrate(engine)
    with Session(engine) as session:
        seed_principles(session)
        seed_parameters(session)
        source = KnowledgeSource(title="Локальные данные")
        session.add(source)
        session.flush()
        import_matrix(session, source.id, [MatrixEntry(26, 28, (2, 13, 28))])
        session.commit()
        seed_classical_matrix(session)
        session.commit()
        assert lookup_matrix(session, 26, 28) == (2, 13, 28)

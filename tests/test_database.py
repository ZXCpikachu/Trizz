import pytest
from sqlalchemy import inspect
from sqlalchemy.orm import Session

from triz_dss.infrastructure.database import create_database_engine, migrate
from triz_dss.infrastructure.matrix import MatrixEntry, import_matrix, lookup_matrix
from triz_dss.infrastructure.models import KnowledgeSource, Parameter, Principle
from triz_dss.infrastructure.seed import (
    seed_parameters,
    seed_principles,
    seed_verified_matrix_cells,
)


def test_migration_and_matrix_import(tmp_path):
    engine = create_database_engine(tmp_path / "knowledge.sqlite")
    migrate(engine)
    migrate(engine)
    assert "triz_principles" in inspect(engine).get_table_names()
    with Session(engine) as session:
        session.add_all([KnowledgeSource(id=1, title="test source", reference="test"),
                         Parameter(id=1, name="first"), Parameter(id=2, name="second"),
                         Principle(id=1, name="example")])
        session.commit()
        assert import_matrix(session, 1, [MatrixEntry(1, 2, (1,)), MatrixEntry(2, 1, ())]) == 2
        session.commit()
        assert lookup_matrix(session, 1, 2) == (1,)
        assert lookup_matrix(session, 2, 1) == ()
        assert lookup_matrix(session, 1, 1) is None
        with pytest.raises(ValueError):
            import_matrix(session, 1, [MatrixEntry(1, 2, ())])
        assert lookup_matrix(session, 1, 2) == (1,)


def test_seed_is_idempotent_and_preserves_changes(tmp_path):
    engine = create_database_engine(tmp_path / "seed.sqlite")
    migrate(engine)
    with Session(engine) as session:
        seed_principles(session)
        seed_parameters(session)
        seed_verified_matrix_cells(session)
        session.get(Principle, 1).description = "Пользовательское описание"
        session.commit()
        seed_principles(session)
        seed_parameters(session)
        seed_verified_matrix_cells(session)
        session.commit()
        assert session.query(Principle).count() == 40
        assert session.query(Parameter).count() == 39
        assert session.get(Parameter, 39).name == "Производительность"
        assert lookup_matrix(session, 1, 3) == (8, 15, 29, 34)
        assert lookup_matrix(session, 1, 4) is None
        assert session.get(Principle, 1).description == "Пользовательское описание"

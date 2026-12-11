from pathlib import Path

from alembic import command
from alembic.config import Config
from sqlalchemy.orm import Session

from triz_dss.infrastructure import database
from triz_dss.infrastructure.database import create_database_engine, migrate
from triz_dss.infrastructure.models import ProductionRule


def old_conditions(fact):
    return {"all": [
        {"fact": "domain", "operator": "equals", "value": "информационные технологии"},
        {"fact": "object", "operator": "equals", "value": "сервер"},
        {"fact": fact, "operator": "equals", "value": True},
    ]}


def test_upgrade_updates_only_unchanged_default_rules(tmp_path):
    engine = create_database_engine(tmp_path / "existing.sqlite")
    config = Config()
    config.set_main_option("script_location", str(Path(database.__file__).parent / "migrations"))
    with engine.begin() as connection:
        config.attributes["connection"] = connection
        command.upgrade(config, "0006")
    with Session(engine) as session:
        session.add_all([
            ProductionRule(id="IT_REPEAT", conditions=old_conditions("repeated_operations"),
                           conclusion={}, priority=0, enabled=True, provenance="test"),
            ProductionRule(id="IT_VARIABLE", conditions={"fact": "custom", "operator": "exists"},
                           conclusion={}, priority=0, enabled=True, provenance="test"),
        ])
        session.commit()
    migrate(engine)
    with Session(engine) as session:
        migrated = session.get(ProductionRule, "IT_REPEAT")
        edited = session.get(ProductionRule, "IT_VARIABLE")
        assert migrated is not None and edited is not None
        assert {"fact": "goal", "operator": "equals", "value": "повысить производительность"} in migrated.conditions["all"]
        assert edited.conditions == {"fact": "custom", "operator": "exists"}

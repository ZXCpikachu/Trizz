from pathlib import Path

from alembic import command
from alembic.config import Config
from sqlalchemy import MetaData, Table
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
        # Use the actual 0006 schema, independent of later ORM columns.
        rules = Table("production_rules", MetaData(), autoload_with=connection)
        for key, condition in (("IT_REPEAT", old_conditions("repeated_operations")),
                               ("IT_VARIABLE", {"fact": "custom", "operator": "exists"})):
            connection.execute(rules.insert().values(
                id=key, conditions=condition, conclusion={}, priority=0,
                enabled=True, provenance="test",
            ))
    migrate(engine)
    with Session(engine) as session:
        migrated = session.get(ProductionRule, "IT_REPEAT")
        edited = session.get(ProductionRule, "IT_VARIABLE")
        assert migrated is not None and edited is not None
        assert {"fact": "goal", "operator": "equals", "value": "повысить производительность"} in migrated.conditions["all"]
        assert edited.conditions == {"fact": "custom", "operator": "exists"}

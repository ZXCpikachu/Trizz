"""Require a performance goal for unchanged default server rules."""

import sqlalchemy as sa
from alembic import op

revision = "0007"
down_revision = "0006"
branch_labels = None
depends_on = None

FACTS = {"IT_REPEAT": "repeated_operations", "IT_VARIABLE": "variable_load",
         "IT_INDEPENDENT": "independent_operations", "IT_REDUNDANT": "redundant_operations",
         "IT_PRECOMPUTE": "precomputation_possible"}


def _conditions(fact: str, include_goal: bool) -> dict[str, object]:
    clauses: list[dict[str, object]] = [
        {"fact": "domain", "operator": "equals", "value": "информационные технологии"},
        {"fact": "object", "operator": "equals", "value": "сервер"},
    ]
    if include_goal:
        clauses.append({"fact": "goal", "operator": "equals", "value": "повысить производительность"})
    clauses.append({"fact": fact, "operator": "equals", "value": True})
    return {"all": clauses}


def _rewrite(before_goal: bool, after_goal: bool) -> None:
    rules = sa.table("production_rules", sa.column("id", sa.String), sa.column("conditions", sa.JSON))
    connection = op.get_bind()
    for rule_id, fact in FACTS.items():
        current = connection.execute(sa.select(rules.c.conditions).where(rules.c.id == rule_id)).scalar_one_or_none()
        # Пользовательские изменения условий не заменяются.
        if current == _conditions(fact, before_goal):
            connection.execute(rules.update().where(rules.c.id == rule_id)
                               .values(conditions=_conditions(fact, after_goal)))


def upgrade() -> None:
    _rewrite(False, True)


def downgrade() -> None:
    _rewrite(True, False)

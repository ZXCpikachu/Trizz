"""Persist editable expert rules and solution templates."""

import sqlalchemy as sa
from alembic import op

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "production_rules",
        sa.Column("id", sa.String(100), primary_key=True),
        sa.Column("conditions", sa.JSON, nullable=False),
        sa.Column("conclusion", sa.JSON, nullable=False),
        sa.Column("priority", sa.Integer, nullable=False),
        sa.Column("enabled", sa.Boolean, nullable=False),
        sa.Column("provenance", sa.Text, nullable=False),
    )
    op.create_table(
        "solution_templates",
        sa.Column("id", sa.String(100), primary_key=True),
        sa.Column("title", sa.String(300), nullable=False),
        sa.Column("principle_id", sa.Integer, sa.ForeignKey("triz_principles.id"), nullable=False),
        sa.Column("rule_id", sa.String(100), sa.ForeignKey("production_rules.id"), nullable=False),
        sa.Column("recommendation", sa.Text, nullable=False),
        sa.Column("risks", sa.Text, nullable=False),
        sa.Column("enabled", sa.Boolean, nullable=False),
        sa.Column("provenance", sa.Text, nullable=False),
    )


def downgrade() -> None:
    op.drop_table("solution_templates")
    op.drop_table("production_rules")

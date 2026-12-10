"""Store sourced principle descriptions separately from user edits."""

import sqlalchemy as sa
from alembic import op

revision = "0003"
down_revision = "0002"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "principle_reference_descriptions",
        sa.Column("principle_id", sa.Integer, sa.ForeignKey("triz_principles.id"), primary_key=True),
        sa.Column("description", sa.Text, nullable=False),
        sa.Column("source_id", sa.Integer, sa.ForeignKey("knowledge_sources.id"), nullable=False),
    )


def downgrade() -> None:
    op.drop_table("principle_reference_descriptions")

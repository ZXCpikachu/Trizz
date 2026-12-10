"""Initial knowledge tables.

Revision ID: 0001
"""
import sqlalchemy as sa
from alembic import op

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table("knowledge_sources", sa.Column("id", sa.Integer, primary_key=True),
                    sa.Column("title", sa.String(300), nullable=False, unique=True),
                    sa.Column("reference", sa.Text, nullable=False))
    op.create_table("triz_principles", sa.Column("id", sa.Integer, primary_key=True),
                    sa.Column("name", sa.String(200), nullable=False, unique=True),
                    sa.Column("description", sa.Text, nullable=False),
                    sa.Column("source_id", sa.Integer, sa.ForeignKey("knowledge_sources.id")),
                    sa.Column("enabled", sa.Boolean, nullable=False))
    op.create_table("triz_parameters", sa.Column("id", sa.Integer, primary_key=True),
                    sa.Column("name", sa.String(200), nullable=False, unique=True),
                    sa.Column("description", sa.Text, nullable=False),
                    sa.Column("source_id", sa.Integer, sa.ForeignKey("knowledge_sources.id")))
    op.create_table("contradiction_matrix", sa.Column("id", sa.Integer, primary_key=True),
                    sa.Column("improving_id", sa.Integer, sa.ForeignKey("triz_parameters.id"), nullable=False),
                    sa.Column("worsening_id", sa.Integer, sa.ForeignKey("triz_parameters.id"), nullable=False),
                    sa.Column("source_id", sa.Integer, sa.ForeignKey("knowledge_sources.id"), nullable=False),
                    sa.UniqueConstraint("improving_id", "worsening_id"))
    op.create_index("ix_contradiction_matrix_improving_id", "contradiction_matrix", ["improving_id"])
    op.create_index("ix_contradiction_matrix_worsening_id", "contradiction_matrix", ["worsening_id"])
    op.create_table("matrix_principles", sa.Column("cell_id", sa.Integer, sa.ForeignKey("contradiction_matrix.id"), primary_key=True),
                    sa.Column("principle_id", sa.Integer, sa.ForeignKey("triz_principles.id"), primary_key=True))


def downgrade() -> None:
    op.drop_table("matrix_principles")
    op.drop_table("contradiction_matrix")
    op.drop_table("triz_parameters")
    op.drop_table("triz_principles")
    op.drop_table("knowledge_sources")

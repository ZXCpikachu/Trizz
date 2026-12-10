"""Persist editable subject areas and their keyword lemmas."""

import sqlalchemy as sa
from alembic import op

revision = "0004"
down_revision = "0003"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "domains", sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("name", sa.String(200), nullable=False, unique=True),
        sa.Column("enabled", sa.Boolean, nullable=False),
        sa.Column("provenance", sa.Text, nullable=False),
    )
    op.create_table(
        "domain_keywords", sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("domain_id", sa.Integer, sa.ForeignKey("domains.id"), nullable=False),
        sa.Column("term", sa.String(100), nullable=False),
        sa.UniqueConstraint("domain_id", "term"),
    )
    op.create_index("ix_domain_keywords_domain_id", "domain_keywords", ["domain_id"])


def downgrade() -> None:
    op.drop_table("domain_keywords")
    op.drop_table("domains")

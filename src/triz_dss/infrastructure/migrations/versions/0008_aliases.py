"""Store user-supplied lexical aliases separately from bundled knowledge."""

import sqlalchemy as sa
from alembic import op

revision = "0008"
down_revision = "0007"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "lexical_aliases",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("domain_id", sa.Integer, sa.ForeignKey("domains.id", ondelete="CASCADE"), nullable=False),
        sa.Column("kind", sa.String(16), nullable=False),
        sa.Column("phrase", sa.Text, nullable=False),
        sa.Column("canonical", sa.Text, nullable=False),
        sa.UniqueConstraint("domain_id", "kind", "phrase"),
    )


def downgrade() -> None:
    op.drop_table("lexical_aliases")

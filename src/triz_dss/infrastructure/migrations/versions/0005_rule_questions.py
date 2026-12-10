"""Add optional user-facing question for custom rule facts."""

import sqlalchemy as sa
from alembic import op

revision = "0005"
down_revision = "0004"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("production_rules", sa.Column("question", sa.Text, nullable=True))


def downgrade() -> None:
    op.drop_column("production_rules", "question")

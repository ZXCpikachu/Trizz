"""Optional expert judgements and supporting template details."""

import sqlalchemy as sa
from alembic import op

revision = "0010"
down_revision = "0009"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("solution_templates", sa.Column("evaluation", sa.JSON, nullable=True))


def downgrade() -> None:
    op.drop_column("solution_templates", "evaluation")

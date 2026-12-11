"""Persist local application settings separately from user tasks."""

import sqlalchemy as sa
from alembic import op

revision = "0006"
down_revision = "0005"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table("application_settings", sa.Column("key", sa.String(100), primary_key=True),
                    sa.Column("value", sa.JSON, nullable=False))


def downgrade() -> None:
    op.drop_table("application_settings")

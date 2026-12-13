"""Safe user-defined language constructions."""

import sqlalchemy as sa
from alembic import op

revision = "0012"
down_revision = "0011"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "language_constructions",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("template", sa.String(300), nullable=False, unique=True),
        sa.Column("kind", sa.String(32), nullable=False),
        sa.Column("enabled", sa.Boolean, nullable=False),
        sa.Column("provenance", sa.Text, nullable=False),
    )


def downgrade() -> None:
    op.drop_table("language_constructions")

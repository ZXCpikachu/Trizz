"""Unified knowledge packages, entries, aliases, links and history."""

import sqlalchemy as sa
from alembic import op

revision = "0013"
down_revision = "0012"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "knowledge_packages",
        sa.Column("package_id", sa.String(100), primary_key=True),
        sa.Column("title", sa.String(300), nullable=False),
        sa.Column("version", sa.String(64), nullable=False),
        sa.Column("license", sa.String(200), nullable=False),
        sa.Column("source", sa.Text, nullable=False),
        sa.Column("checksum", sa.String(64), nullable=False),
        sa.Column("meta", sa.JSON, nullable=True),
        sa.Column("imported_at", sa.String(40), nullable=False),
    )
    op.create_table(
        "knowledge_entries",
        sa.Column("id", sa.String(100), primary_key=True),
        sa.Column("kind", sa.String(32), nullable=False),
        sa.Column("name", sa.String(300), nullable=False),
        sa.Column("summary", sa.Text, nullable=False),
        sa.Column("domain", sa.String(160), nullable=False),
        sa.Column("status", sa.String(40), nullable=False),
        sa.Column("provenance", sa.Text, nullable=False),
        sa.Column("license", sa.String(200), nullable=False),
        sa.Column("payload", sa.JSON, nullable=False),
        sa.Column("content_hash", sa.String(64), nullable=False),
        sa.Column("enabled", sa.Boolean, nullable=False),
        sa.Column("origin", sa.String(32), nullable=False),
        sa.Column("package_id", sa.String(100), nullable=True),
        sa.Column("created_at", sa.String(40), nullable=False),
        sa.Column("updated_at", sa.String(40), nullable=False),
        sa.ForeignKeyConstraint(["package_id"], ["knowledge_packages.package_id"]),
    )
    op.create_index("ix_knowledge_entries_kind", "knowledge_entries", ["kind"])
    op.create_index("ix_knowledge_entries_content_hash", "knowledge_entries", ["content_hash"])
    op.create_index("ix_knowledge_entries_package_id", "knowledge_entries", ["package_id"])
    op.create_table(
        "knowledge_aliases",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("card_id", sa.String(100), nullable=False),
        sa.Column("alias", sa.String(300), nullable=False),
        sa.Column("normalized_alias", sa.String(300), nullable=False),
        sa.Column("language", sa.String(8), nullable=False),
        sa.UniqueConstraint("card_id", "normalized_alias"),
    )
    op.create_index("ix_knowledge_aliases_card_id", "knowledge_aliases", ["card_id"])
    op.create_index("ix_knowledge_aliases_normalized_alias", "knowledge_aliases", ["normalized_alias"])
    op.create_table(
        "knowledge_links",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("from_id", sa.String(100), nullable=False),
        sa.Column("to_id", sa.String(100), nullable=False),
        sa.Column("relation", sa.String(40), nullable=False),
        sa.UniqueConstraint("from_id", "to_id", "relation"),
    )
    op.create_index("ix_knowledge_links_from_id", "knowledge_links", ["from_id"])
    op.create_index("ix_knowledge_links_to_id", "knowledge_links", ["to_id"])
    op.create_table(
        "knowledge_history",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("entity_id", sa.String(100), nullable=False),
        sa.Column("action", sa.String(40), nullable=False),
        sa.Column("details", sa.JSON, nullable=True),
        sa.Column("created_at", sa.String(40), nullable=False),
    )
    op.create_index("ix_knowledge_history_entity_id", "knowledge_history", ["entity_id"])
    op.create_table(
        "knowledge_overrides",
        sa.Column("card_id", sa.String(100), primary_key=True),
        sa.Column("enabled", sa.Boolean, nullable=False),
        sa.Column("status", sa.String(40), nullable=True),
        sa.Column("note", sa.Text, nullable=False),
        sa.Column("updated_at", sa.String(40), nullable=False),
    )
    op.create_table(
        "import_runs",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("package_id", sa.String(100), nullable=False),
        sa.Column("checksum", sa.String(64), nullable=False),
        sa.Column("applied", sa.Boolean, nullable=False),
        sa.Column("summary", sa.JSON, nullable=False),
        sa.Column("created_at", sa.String(40), nullable=False),
    )


def downgrade() -> None:
    op.drop_table("import_runs")
    op.drop_table("knowledge_overrides")
    op.drop_index("ix_knowledge_history_entity_id", table_name="knowledge_history")
    op.drop_table("knowledge_history")
    op.drop_index("ix_knowledge_links_to_id", table_name="knowledge_links")
    op.drop_index("ix_knowledge_links_from_id", table_name="knowledge_links")
    op.drop_table("knowledge_links")
    op.drop_index("ix_knowledge_aliases_normalized_alias", table_name="knowledge_aliases")
    op.drop_index("ix_knowledge_aliases_card_id", table_name="knowledge_aliases")
    op.drop_table("knowledge_aliases")
    op.drop_index("ix_knowledge_entries_package_id", table_name="knowledge_entries")
    op.drop_index("ix_knowledge_entries_content_hash", table_name="knowledge_entries")
    op.drop_index("ix_knowledge_entries_kind", table_name="knowledge_entries")
    op.drop_table("knowledge_entries")
    op.drop_table("knowledge_packages")

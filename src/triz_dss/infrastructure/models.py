"""Начальная схема базы знаний; она намеренно не содержит истории задач."""

from typing import Any

from sqlalchemy import JSON, Boolean, ForeignKey, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    pass


class KnowledgeSource(Base):
    __tablename__ = "knowledge_sources"
    id: Mapped[int] = mapped_column(primary_key=True)
    title: Mapped[str] = mapped_column(String(300), unique=True)
    reference: Mapped[str] = mapped_column(Text, default="")


class Principle(Base):
    __tablename__ = "triz_principles"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(200), unique=True)
    description: Mapped[str] = mapped_column(Text, default="")
    source_id: Mapped[int | None] = mapped_column(ForeignKey("knowledge_sources.id"))
    enabled: Mapped[bool] = mapped_column(Boolean, default=True)


class Parameter(Base):
    __tablename__ = "triz_parameters"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(200), unique=True)
    description: Mapped[str] = mapped_column(Text, default="")
    source_id: Mapped[int | None] = mapped_column(ForeignKey("knowledge_sources.id"))


class MatrixCell(Base):
    __tablename__ = "contradiction_matrix"
    __table_args__ = (UniqueConstraint("improving_id", "worsening_id"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    improving_id: Mapped[int] = mapped_column(ForeignKey("triz_parameters.id"), index=True)
    worsening_id: Mapped[int] = mapped_column(ForeignKey("triz_parameters.id"), index=True)
    source_id: Mapped[int] = mapped_column(ForeignKey("knowledge_sources.id"))
    principles: Mapped[list["MatrixPrinciple"]] = relationship(cascade="all, delete-orphan")


class MatrixPrinciple(Base):
    __tablename__ = "matrix_principles"
    cell_id: Mapped[int] = mapped_column(ForeignKey("contradiction_matrix.id"), primary_key=True)
    principle_id: Mapped[int] = mapped_column(ForeignKey("triz_principles.id"), primary_key=True)


class ProductionRule(Base):
    __tablename__ = "production_rules"
    id: Mapped[str] = mapped_column(String(100), primary_key=True)
    conditions: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False)
    conclusion: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False)
    priority: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    enabled: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    provenance: Mapped[str] = mapped_column(Text, nullable=False, default="")
    flow: Mapped[dict[str, Any] | None] = mapped_column(JSON(none_as_null=True), nullable=True)
    answer_spec: Mapped[dict[str, Any] | None] = mapped_column(JSON(none_as_null=True), nullable=True)
    question: Mapped[str | None] = mapped_column(Text, nullable=True)


class SolutionTemplate(Base):
    __tablename__ = "solution_templates"
    id: Mapped[str] = mapped_column(String(100), primary_key=True)
    title: Mapped[str] = mapped_column(String(300), nullable=False)
    principle_id: Mapped[int] = mapped_column(ForeignKey("triz_principles.id"), nullable=False)
    rule_id: Mapped[str] = mapped_column(ForeignKey("production_rules.id"), nullable=False)
    recommendation: Mapped[str] = mapped_column(Text, nullable=False)
    evaluation: Mapped[dict[str, Any] | None] = mapped_column(JSON(none_as_null=True), nullable=True)
    risks: Mapped[str] = mapped_column(Text, nullable=False)
    enabled: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    provenance: Mapped[str] = mapped_column(Text, nullable=False, default="")


class PrincipleReference(Base):
    __tablename__ = "principle_reference_descriptions"
    principle_id: Mapped[int] = mapped_column(ForeignKey("triz_principles.id"), primary_key=True)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    source_id: Mapped[int] = mapped_column(ForeignKey("knowledge_sources.id"), nullable=False)


class Domain(Base):
    __tablename__ = "domains"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(200), unique=True, nullable=False)
    enabled: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    provenance: Mapped[str] = mapped_column(Text, nullable=False, default="")
    keywords: Mapped[list["DomainKeyword"]] = relationship(cascade="all, delete-orphan")


class DomainKeyword(Base):
    __tablename__ = "domain_keywords"
    __table_args__ = (UniqueConstraint("domain_id", "term"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    domain_id: Mapped[int] = mapped_column(ForeignKey("domains.id"), nullable=False, index=True)
    term: Mapped[str] = mapped_column(String(100), nullable=False)


class LexicalAlias(Base):
    __tablename__ = "lexical_aliases"
    __table_args__ = (UniqueConstraint("domain_id", "kind", "phrase"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    domain_id: Mapped[int] = mapped_column(ForeignKey("domains.id", ondelete="CASCADE"))
    kind: Mapped[str] = mapped_column(String(16))
    phrase: Mapped[str] = mapped_column(Text)
    canonical: Mapped[str] = mapped_column(Text)


class ApplicationSetting(Base):
    __tablename__ = "application_settings"
    key: Mapped[str] = mapped_column(String(100), primary_key=True)
    value: Mapped[Any] = mapped_column(JSON, nullable=False)


class LanguageConstruction(Base):
    __tablename__ = "language_constructions"
    id: Mapped[int] = mapped_column(primary_key=True)
    template: Mapped[str] = mapped_column(String(300), nullable=False, unique=True)
    kind: Mapped[str] = mapped_column(String(32), nullable=False, default="обобщённое")
    enabled: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    provenance: Mapped[str] = mapped_column(Text, nullable=False, default="")


class KnowledgePackage(Base):
    """Версионируемый пакет знаний (встроенный или импортированный)."""

    __tablename__ = "knowledge_packages"
    package_id: Mapped[str] = mapped_column(String(100), primary_key=True)
    title: Mapped[str] = mapped_column(String(300), nullable=False)
    version: Mapped[str] = mapped_column(String(64), nullable=False)
    license: Mapped[str] = mapped_column(String(200), nullable=False)
    source: Mapped[str] = mapped_column(Text, nullable=False, default="")
    checksum: Mapped[str] = mapped_column(String(64), nullable=False)
    meta: Mapped[dict[str, Any] | None] = mapped_column(JSON(none_as_null=True), nullable=True)
    imported_at: Mapped[str] = mapped_column(String(40), nullable=False)


class KnowledgeEntry(Base):
    """Дополнительная/импортированная карточка знания в актуальном SQLite."""

    __tablename__ = "knowledge_entries"
    id: Mapped[str] = mapped_column(String(100), primary_key=True)
    kind: Mapped[str] = mapped_column(String(32), nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(300), nullable=False)
    summary: Mapped[str] = mapped_column(Text, nullable=False, default="")
    domain: Mapped[str] = mapped_column(String(160), nullable=False, default="")
    status: Mapped[str] = mapped_column(String(40), nullable=False, default="hypothesis")
    provenance: Mapped[str] = mapped_column(Text, nullable=False, default="")
    license: Mapped[str] = mapped_column(String(200), nullable=False, default="")
    payload: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    content_hash: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    enabled: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    origin: Mapped[str] = mapped_column(String(32), nullable=False, default="imported")
    package_id: Mapped[str | None] = mapped_column(
        ForeignKey("knowledge_packages.package_id"), nullable=True, index=True
    )
    created_at: Mapped[str] = mapped_column(String(40), nullable=False)
    updated_at: Mapped[str] = mapped_column(String(40), nullable=False)


class KnowledgeAlias(Base):
    """Альтернативные названия карточки (включая базовые карточки)."""

    __tablename__ = "knowledge_aliases"
    __table_args__ = (UniqueConstraint("card_id", "normalized_alias"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    card_id: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    alias: Mapped[str] = mapped_column(String(300), nullable=False)
    normalized_alias: Mapped[str] = mapped_column(String(300), nullable=False, index=True)
    language: Mapped[str] = mapped_column(String(8), nullable=False, default="ru")


class KnowledgeLink(Base):
    """Семантическая связь между карточками (например, method -> mechanism)."""

    __tablename__ = "knowledge_links"
    __table_args__ = (UniqueConstraint("from_id", "to_id", "relation"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    from_id: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    to_id: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    relation: Mapped[str] = mapped_column(String(40), nullable=False)


class KnowledgeHistory(Base):
    """История импорта, объединения и ручных изменений знаний."""

    __tablename__ = "knowledge_history"
    id: Mapped[int] = mapped_column(primary_key=True)
    entity_id: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    action: Mapped[str] = mapped_column(String(40), nullable=False)
    details: Mapped[dict[str, Any] | None] = mapped_column(JSON(none_as_null=True), nullable=True)
    created_at: Mapped[str] = mapped_column(String(40), nullable=False)


class KnowledgeOverride(Base):
    """Отключение/правка базовой карточки без изменения исходного JSON."""

    __tablename__ = "knowledge_overrides"
    card_id: Mapped[str] = mapped_column(String(100), primary_key=True)
    enabled: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    status: Mapped[str | None] = mapped_column(String(40), nullable=True)
    note: Mapped[str] = mapped_column(Text, nullable=False, default="")
    updated_at: Mapped[str] = mapped_column(String(40), nullable=False)


class ImportRun(Base):
    """Журнал предпросмотров и применений импорта пакетов."""

    __tablename__ = "import_runs"
    id: Mapped[int] = mapped_column(primary_key=True)
    package_id: Mapped[str] = mapped_column(String(100), nullable=False)
    checksum: Mapped[str] = mapped_column(String(64), nullable=False)
    applied: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    summary: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    created_at: Mapped[str] = mapped_column(String(40), nullable=False)

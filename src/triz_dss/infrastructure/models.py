"""Начальная схема базы знаний; она намеренно не содержит истории задач."""

from sqlalchemy import Boolean, ForeignKey, Integer, String, Text, UniqueConstraint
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

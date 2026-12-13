"""Сервис редактирования шаблонов с проверкой обязательных полей."""

import re

from sqlalchemy import select
from sqlalchemy.orm import Session

from triz_dss.engine.synthesis import validate_text
from triz_dss.infrastructure.expert_knowledge import SEEDED_TEMPLATE_IDS
from triz_dss.infrastructure.models import Principle, ProductionRule, SolutionTemplate


def list_templates(session: Session) -> list[SolutionTemplate]:
    return list(session.scalars(select(SolutionTemplate).order_by(SolutionTemplate.id)).all())


def update_template(session: Session, template_id: str, title: str, recommendation: str,
                    risks: str, enabled: bool, principle_id: int | None = None,
                    rule_id: str | None = None) -> None:
    validate_text(title, recommendation, risks)
    title, recommendation, risks = title.strip(), recommendation.strip(), risks.strip()
    if not title or not recommendation or not risks:
        raise ValueError("Название, рекомендация и риски обязательны.")
    if len(title) > 300:
        raise ValueError("Название не должно превышать 300 символов.")
    item = session.get(SolutionTemplate, template_id)
    if item is None:
        raise ValueError("Шаблон не найден.")
    if principle_id is not None and session.get(Principle, principle_id) is None:
        raise ValueError("Приём не найден.")
    if rule_id is not None and session.get(ProductionRule, rule_id) is None:
        raise ValueError("Правило не найдено.")
    if principle_id is not None:
        item.principle_id = principle_id
    if rule_id is not None:
        item.rule_id = rule_id
    item.title = title
    item.recommendation = recommendation
    item.risks = risks
    item.enabled = enabled
    session.flush()


def create_template(session: Session, template_id: str, title: str, principle_id: int,
                    rule_id: str, recommendation: str, risks: str) -> None:
    validate_text(title, recommendation, risks)
    template_id = template_id.strip()
    if not re.fullmatch(r"[A-Za-z0-9_-]{1,100}", template_id):
        raise ValueError("Идентификатор: до 100 латинских букв, цифр, дефисов и подчёркиваний.")
    if session.get(SolutionTemplate, template_id) is not None:
        raise ValueError("Шаблон с таким идентификатором уже существует.")
    if session.get(Principle, principle_id) is None or session.get(ProductionRule, rule_id) is None:
        raise ValueError("Выберите существующие приём и правило.")
    item = SolutionTemplate(id=template_id, title="", principle_id=principle_id, rule_id=rule_id,
                            recommendation="", risks="", enabled=True,
                            provenance="Пользовательская экспертная гипотеза; требует проверки")
    session.add(item)
    # Не записывать невалидную запись в базу до проверки обязательных полей.
    if not title.strip() or not recommendation.strip() or not risks.strip() or len(title.strip()) > 300:
        session.expunge(item)
        raise ValueError("Укажите название (до 300 символов), рекомендацию и риски.")
    item.title = title.strip()
    item.recommendation = recommendation.strip()
    item.risks = risks.strip()
    session.flush()


def delete_template(session: Session, template_id: str) -> None:
    item = session.get(SolutionTemplate, template_id)
    if item is None:
        raise ValueError("Шаблон не найден.")
    if template_id in SEEDED_TEMPLATE_IDS or template_id.startswith(("WB_", "hypothesis_")):
        raise ValueError("Этот шаблон создаётся при запуске; отключите его вместо удаления.")
    session.delete(item)
    session.flush()

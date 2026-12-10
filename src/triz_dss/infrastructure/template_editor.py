"""Сервис редактирования шаблонов с проверкой обязательных полей."""

from sqlalchemy import select
from sqlalchemy.orm import Session

from triz_dss.infrastructure.models import SolutionTemplate


def list_templates(session: Session) -> list[SolutionTemplate]:
    return list(session.scalars(select(SolutionTemplate).order_by(SolutionTemplate.id)).all())


def update_template(session: Session, template_id: str, title: str, recommendation: str,
                    risks: str, enabled: bool) -> None:
    title, recommendation, risks = title.strip(), recommendation.strip(), risks.strip()
    if not title or not recommendation or not risks:
        raise ValueError("Название, рекомендация и риски обязательны.")
    if len(title) > 300:
        raise ValueError("Название не должно превышать 300 символов.")
    item = session.get(SolutionTemplate, template_id)
    if item is None:
        raise ValueError("Шаблон не найден.")
    item.title = title
    item.recommendation = recommendation
    item.risks = risks
    item.enabled = enabled
    session.flush()

"""Хранение начальных авторских гипотез и загрузка их в предметное ядро."""

from sqlalchemy import select
from sqlalchemy.orm import Session

from triz_dss.domain.models import Rule
from triz_dss.engine.workflow import RULES, TEMPLATES, Template
from triz_dss.infrastructure.models import Principle, ProductionRule, SolutionTemplate

PROVENANCE = "Авторская экспертная гипотеза; требует проверки"


def seed_expert_knowledge(session: Session) -> None:
    """Вставить отсутствующие записи, не перезаписывая пользовательские изменения."""
    for rule in RULES:
        if session.get(ProductionRule, rule.id) is None:
            session.add(ProductionRule(id=rule.id, conditions=rule.conditions,
                                       conclusion=rule.conclusion, priority=rule.priority,
                                       enabled=rule.enabled, provenance=PROVENANCE))
    session.flush()
    for template in TEMPLATES:
        if session.get(SolutionTemplate, template.id) is None:
            session.add(SolutionTemplate(id=template.id, title=template.title,
                                         principle_id=template.principle, rule_id=template.rule_id,
                                         recommendation=template.recommendation, risks=template.risks,
                                         enabled=True, provenance=PROVENANCE))
    session.flush()


def load_expert_knowledge(session: Session) -> tuple[tuple[Rule, ...], tuple[Template, ...]]:
    stored_rules = session.scalars(select(ProductionRule).order_by(ProductionRule.id)).all()
    stored_templates = session.scalars(select(SolutionTemplate).join(
        Principle, SolutionTemplate.principle_id == Principle.id).where(
        SolutionTemplate.enabled.is_(True), Principle.enabled.is_(True)).order_by(SolutionTemplate.id)).all()
    rules = tuple(Rule(id=item.id, conditions=item.conditions, conclusion=item.conclusion,
                       priority=item.priority, enabled=item.enabled) for item in stored_rules)
    templates = tuple(Template(id=item.id, title=item.title, principle=item.principle_id,
                               rule_id=item.rule_id, recommendation=item.recommendation,
                               risks=item.risks) for item in stored_templates)
    return rules, templates

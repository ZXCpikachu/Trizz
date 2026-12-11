"""Хранение начальных авторских гипотез и загрузка их в предметное ядро."""

from sqlalchemy import select
from sqlalchemy.orm import Session

from triz_dss.domain.models import Rule
from triz_dss.engine.workflow import RULES, TEMPLATES, Template
from triz_dss.infrastructure.models import Principle, ProductionRule, SolutionTemplate

PROVENANCE = "Авторская экспертная гипотеза; требует проверки"


# Авторские гипотезы требуют подтверждения условий пользователем.
EXTRA = (
    ("MFG_BATCH", "производство", "станок",
     "Можно ли объединить однотипные заготовки в одну партию без нарушения срока?",
     5, "Объединение обработки заготовок",
     "Исследовать обработку однотипных заготовок партиями и измерить время переналадки.",
     "Партии могут увеличить незавершённое производство и задержать отдельные заказы."),
    ("ENERGY_HEAT", "энергетика", "теплообменник",
     "Есть ли доступный поток сбросного тепла, пригодный для предварительного подогрева?",
     10, "Предварительный подогрев потоком сбросного тепла",
     "Проверить передачу доступного сбросного тепла входящему потоку до основного нагрева.",
     "Требуются проверка загрязнения, безопасности и затрат на оборудование."),
    ("LOG_ROUTE", "транспорт", "маршрут",
     "Можно ли объединить совместимые доставки на одном маршруте без нарушения сроков?",
     5, "Объединение совместимых доставок",
     "Рассмотреть совместное планирование совместимых доставок и сравнить пробег и сроки.",
     "Объединение может увеличить задержки и требует проверки совместимости грузов."),
)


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

    for rule_id, domain, obj, question, principle, title, recommendation, risks in EXTRA:
        fact = f"custom_rule_{rule_id}"
        if session.get(ProductionRule, rule_id) is None:
            session.add(ProductionRule(
                id=rule_id,
                conditions={"all": [
                    {"fact": "domain", "operator": "equals", "value": domain},
                    {"fact": "object", "operator": "equals", "value": obj},
                    {"fact": fact, "operator": "equals", "value": True},
                ]},
                conclusion={f"matched_{rule_id}": True}, priority=0,
                enabled=True, provenance=PROVENANCE, question=question,
            ))
        session.flush()
        template_id = f"hypothesis_{rule_id}"
        if session.get(SolutionTemplate, template_id) is None:
            session.add(SolutionTemplate(
                id=template_id, title=title, principle_id=principle, rule_id=rule_id,
                recommendation=recommendation, risks=risks, enabled=True, provenance=PROVENANCE,
            ))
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

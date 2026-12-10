"""Ограниченный безопасный конструктор правил для серверных фактов."""

import re

from sqlalchemy import select
from sqlalchemy.orm import Session

from triz_dss.engine.workflow import RULES
from triz_dss.infrastructure.models import ProductionRule, SolutionTemplate

FACTS = {
    "repeated_operations": "Повторяющиеся вычисления",
    "variable_load": "Переменная нагрузка",
    "independent_operations": "Независимые операции",
    "redundant_operations": "Выявленные избыточные операции",
    "precomputation_possible": "Допустимый предварительный расчёт стабильных данных",
}


def create_rule(session: Session, rule_id: str, fact: str, value: bool) -> None:
    rule_id = rule_id.strip()
    if not re.fullmatch(r"[A-Za-z0-9_-]{1,100}", rule_id):
        raise ValueError("Идентификатор: до 100 латинских букв, цифр, дефисов и подчёркиваний.")
    if session.get(ProductionRule, rule_id) is not None:
        raise ValueError("Правило с таким идентификатором уже существует.")
    if fact not in FACTS or not isinstance(value, bool):
        raise ValueError("Выберите допустимый факт и его значение.")
    conditions = {"all": [
        {"fact": "domain", "operator": "equals", "value": "информационные технологии"},
        {"fact": "object", "operator": "equals", "value": "сервер"},
        {"fact": fact, "operator": "equals", "value": value},
    ]}
    session.add(ProductionRule(id=rule_id, conditions=conditions,
                               conclusion={f"matched_{rule_id}": True}, priority=0,
                               enabled=True, provenance="Пользовательская экспертная гипотеза; требует проверки"))
    session.flush()


def set_rule_enabled(session: Session, rule_id: str, enabled: bool) -> None:
    rule = session.get(ProductionRule, rule_id)
    if rule is None:
        raise ValueError("Правило не найдено.")
    rule.enabled = enabled
    session.flush()


def delete_rule(session: Session, rule_id: str) -> None:
    rule = session.get(ProductionRule, rule_id)
    if rule is None:
        raise ValueError("Правило не найдено.")
    if rule_id in {item.id for item in RULES}:
        raise ValueError("Начальное правило можно отключить; при удалении оно будет восстановлено.")
    if session.scalar(select(SolutionTemplate.id).where(SolutionTemplate.rule_id == rule_id).limit(1)) is not None:
        raise ValueError("Сначала удалите или измените связанные шаблоны.")
    session.delete(rule)
    session.flush()

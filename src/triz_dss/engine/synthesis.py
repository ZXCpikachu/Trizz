"""Restricted, single-pass solution templates. No expressions or attribute access."""

import re
from dataclasses import dataclass, field, replace
from typing import Any

from triz_dss.engine.constraints import Requirement

FIELDS = {"object": "Объект", "component": "Компонент", "goal": "Цель",
          "constraint": "Ограничения", "resource": "Доступные ресурсы",
          "improving_parameter": "Улучшаемый параметр", "worsening_parameter": "Ухудшаемый параметр"}
_TOKEN = re.compile(r"\{([a-z_]+)\}")
_BLOCK = re.compile(r"\[\[([a-zA-Z0-9_-]+)\|((?:(?!\[\[|\]\]).)*)\]\]", re.DOTALL)


@dataclass(frozen=True)
class Template:
    id: str
    title: str
    principle: int
    rule_id: str
    recommendation: str
    risks: str
    expert: dict[str, float] = field(default_factory=dict)
    details: dict[str, str] = field(default_factory=dict)
    flow: dict[str, Any] = field(default_factory=dict)
    domain: str = ""
    required: tuple[str, ...] = ()
    blocked_by: str = ""
    partners: tuple[str, ...] = ()
    generic_texts: tuple[str, ...] = ()
    action_group: str = ""
    draft: dict[str, Any] = field(default_factory=dict)


def validate_text(*texts: str) -> None:
    for text in texts:
        stripped = _TOKEN.sub("", text)
        if "{" in stripped or "}" in stripped or set(_TOKEN.findall(text)) - FIELDS.keys():
            raise ValueError("Недопустимая переменная шаблона.")
        rest = _BLOCK.sub("", text)
        if "[[" in rest or "]]" in rest:
            raise ValueError("Проверьте условный блок [[факт|текст]]. Вложенные блоки не поддерживаются.")


def clean(value: object) -> str:
    if isinstance(value, (tuple, list)):
        return ", ".join(filter(None, map(clean, value)))
    if not isinstance(value, str):
        return ""
    return value.strip() if value.strip().casefold() not in ("неизвестно", "не применимо") else ""


def context(facts: dict[str, Any], requirements: tuple[Requirement, ...]) -> dict[str, str]:
    values = {key: clean(facts.get(key)) for key in FIELDS}
    values["constraint"] = (values["constraint"] or
                            "; ".join(dict.fromkeys(r.description for r in requirements)) or
                            clean(facts.get("limits")))
    values["resource"] = values["resource"] or clean(facts.get("resources"))
    return values


def render(template: Template, facts: dict[str, Any], values: dict[str, str]) -> Template:
    validate_text(template.title, template.recommendation, template.risks, *template.details.values())
    if set(template.required) - FIELDS.keys():
        raise ValueError("Неизвестный обязательный параметр.")
    missing = {key for key in template.required if not values[key]}

    def block(match: re.Match[str]) -> str:
        key, body = match.groups()
        value = values.get(key, facts.get(key))
        return body if value is True or clean(value) else ""

    def fill(text: str) -> str:
        active = _BLOCK.sub(block, text)
        missing.update(key for key in _TOKEN.findall(active) if not values[key])
        return _TOKEN.sub(lambda m: values[m[1]], active).strip()

    result = replace(template, title=fill(template.title), recommendation=fill(template.recommendation),
                     risks=fill(template.risks), details={k: fill(v) for k, v in template.details.items()})
    if missing:
        raise ValueError("Уточните поля «" + "», «".join(FIELDS[key] for key in FIELDS if key in missing) + "».")
    if not result.title or not result.recommendation:
        raise ValueError("Нет конкретного действия для указанных условий.")
    if normalized(result.recommendation) in {normalized(v) for v in template.generic_texts if v}:
        raise ValueError("В базе есть только общее описание приёма. Уточните конкретное действие.")
    return result


def normalized(text: str) -> str:
    return " ".join(text.casefold().replace("ё", "е").split()).rstrip(" .!…")


def identity(template: Template) -> str:
    # Preserve numbers, units, signs and negations. Never merge by principle alone.
    if template.action_group.strip():
        return "group:" + normalized(template.action_group)
    return "text:" + normalized(template.recommendation)

"""Строгий профиль сценариев XLSX 2.0. Входные JSON не исполняются."""

import json
import re
from collections import defaultdict
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from triz_dss.engine.normalization import normalized_fact
from triz_dss.infrastructure.models import Domain, Principle, ProductionRule, SolutionTemplate

PROFILE = {"scenarios", "objects", "goals", "rules", "questions", "solutiontemplates",
           "solutionconstraints", "scenariodomains"}
Pair = tuple[ProductionRule, SolutionTemplate]


def _yes(key: str) -> dict[str, Any]:
    return {"fact": key, "operator": "equals", "value": True}


def _verify(raw: str, expected: object, key: str) -> None:
    if json.dumps(json.loads(raw), sort_keys=True) != json.dumps(expected, sort_keys=True):
        raise ValueError(f"{key}: неподдерживаемая логика условий")


def parse_scenarios(sheets: dict[str, Any], domains: dict[str, str | None],
                    db: Session, enrich: dict[str, dict[str, str]]) -> list[Pair]:
    from triz_dss.infrastructure.xlsx_dictionary import _rows

    def indexed(name: str, fields: str) -> dict[str, dict[str, str]]:
        result = {}
        for where, row in _rows(sheets[name], set(fields.split())):
            key = row[fields.split()[0]]
            if key in result or not re.fullmatch(r"[A-Za-z0-9_]{1,80}", key):
                raise ValueError(f"{where}: некорректный или повторный ключ {key}")
            result[key] = row
        return result

    resources = indexed("resources", "resource_id resource_name") if "resources" in sheets else {}
    scenes = indexed("scenarios", "scenario_id domain_id object_id goal_id scenario_fact scenario_name")
    objects = indexed("objects", "object_id object_name domain_id")
    goals = indexed("goals", "goal_id goal_name domain_id")
    questions = indexed("questions", "fact_key question_id scenario_id question_text answer_type ask_condition_json")
    rules = indexed("rules", "rule_id domain_id scenario_id object_id goal_id principle_id "
                    "conditions_json conclusion_json priority enabled")
    templates = indexed("solutiontemplates", "rule_id template_id scenario_id principle_id title recommendation risks")
    if rules.keys() != templates.keys() or len({v["template_id"] for v in templates.values()}) != len(rules):
        raise ValueError("Для каждого правила нужен один уникальный шаблон")
    related: dict[str, set[str]] = defaultdict(set)
    for where, row in _rows(sheets["scenariodomains"], {"scenario_id", "domain_id"}):
        name = domains[row["domain_id"]]
        if name:
            related[row["scenario_id"]].add(name)
    checks: dict[str, dict[str, str]] = defaultdict(dict)
    for where, row in _rows(sheets["solutionconstraints"],
                            {"template_id", "required_fact", "verification_question", "compatibility"}):
        key = row["required_fact"]
        if (row["compatibility"] != "conditional" or not key.startswith("constraint_verified_")
                or questions[key]["question_id"] != row["verification_question"]):
            raise ValueError(f"{where}: неверная проверка ограничения")
        checks[row["template_id"]][key] = row["verification_question"]

    known = {item.id: item for item in db.scalars(select(ProductionRule))}
    saved = {item.id: item for item in db.scalars(select(SolutionTemplate))}
    present = set(db.scalars(select(Principle.id)))
    pending = []
    for rid, rule in rules.items():
        template = templates[rid]
        tid, sid = template["template_id"], rule["scenario_id"]
        scene = scenes[sid]
        primary = domains[scene["domain_id"]]
        if not primary or rule["enabled"].casefold() in {"false", "0"}:
            continue
        obj, goal = objects[scene["object_id"]], goals[scene["goal_id"]]
        number = int(rule["principle_id"])
        if (not re.fullmatch(r"R\d+", rid) or not re.fullmatch(r"TPL\d+", tid)
                or not re.fullmatch(r"SCN\d+", sid) or scene["scenario_fact"] != "scenario_" + sid
                or any(scene[k] != rule[k] for k in ("domain_id", "object_id", "goal_id"))
                or obj["domain_id"] != scene["domain_id"] or goal["domain_id"] != scene["domain_id"]
                or template["scenario_id"] != sid or int(template["principle_id"]) != number
                or number not in present or not 1 <= number <= 40
                or rule["enabled"].casefold() not in {"true", "1"} or not checks[tid]):
            raise ValueError(f"{rid}: проверьте связи сценария, приёма и шаблона")
        sf, app, resource = scene["scenario_fact"], "applicable_" + rid, "resource_" + rid
        keys = [sf, app, resource]
        _verify(rule["conditions_json"], {"all": [_yes(k) for k in keys]}, rid)
        _verify(rule["conclusion_json"], {"matched_" + rid: True}, rid)
        prompts = {sf: f"Подтвердите задачу для объекта «{obj['object_name']}»: {scene['scenario_name']}?"}
        for key in [app, resource, *checks[tid]]:
            question = questions[key]
            if question["scenario_id"] != sid or question["answer_type"] != "boolean":
                raise ValueError(f"{key}: неверный тип или сценарий вопроса")
            depends = [sf] if key == app else [sf, app] if key == resource else ["matched_" + rid]
            _verify(question["ask_condition_json"], {"all": [_yes(k) for k in depends]}, key)
            prompts[key] = question["question_text"]
        flow = {"domains": sorted(related[sid] | {primary}), "object": obj["object_name"].casefold(),
                "goal": goal["goal_name"].casefold(), "scenario": sf, "application": app,
                "resource": resource, "checks": list(checks[tid]), "prompts": prompts}
        clauses = [_yes("xlsx_" + key) for key in keys]
        for key in checks[tid]:
            clauses.append({"any": [{"fact": "xlsx_" + key, "operator": "missing"},
                                    _yes("xlsx_" + key)]})
        source = "XLSX 2.0 • авторская гипотеза, требуется проверка"
        stored_id, template_id = "XL_" + rid, "XL_" + tid
        new = ProductionRule(id=stored_id, conditions={"all": clauses}, flow=flow,
                             conclusion={"matched_" + stored_id: True}, provenance=source,
                             priority=int(rule["priority"]), enabled=True)
        solution = SolutionTemplate(id=template_id, rule_id=stored_id, principle_id=number,
                                    title=template["title"], risks=template["risks"],
                                    recommendation=template["recommendation"] + " "
                                    + template.get("verification_method", ""),
                                    enabled=True, provenance=source)
        details = {key: template[column] for key, column in (
            ("benefit", "expected_effect"), ("limitations", "limitations"),
            ("rationale", "rationale"), ("success", "success_criterion")) if template.get(column)}
        for column, key in (("implementation_steps", "steps"), ("required_resources", "resources")):
            if not template.get(column):
                continue
            values = json.loads(template[column])
            if not isinstance(values, list) or not all(isinstance(v, str) for v in values):
                raise ValueError(f"{tid}: требуется список строк в {column}")
            if key == "steps":
                details[key] = " ".join(f"{i}. {v}" for i, v in enumerate(values, 1))
            elif resources:
                details[key] = ", ".join(resources[v]["resource_name"] for v in values)
        solution.evaluation = {"details": details}
        if stored_id in known or template_id in saved:
            if (stored_id not in known or template_id not in saved or known[stored_id].flow != flow
                    or known[stored_id].conditions != new.conditions
                    or known[stored_id].priority != new.priority
                    or any(getattr(solution, k) != getattr(saved[template_id], k) for k in
                           ("title", "principle_id", "rule_id", "recommendation", "risks"))):
                raise ValueError(f"{rid}: конфликт с локальными данными")
            if details:
                evaluation = saved[template_id].evaluation
                settings = evaluation if isinstance(evaluation, dict) else {}
                existing = settings.get("details")
                existing_details = existing if isinstance(existing, dict) else {}
                if any(key not in existing_details for key in details):
                    enrich[template_id] = details
            continue
        pending.append((new, solution))
    return pending


def scenario_prompts(db: Session, facts: dict[str, object]) -> list[tuple[str, str]]:
    query = (select(ProductionRule.flow)
             .join(SolutionTemplate, ProductionRule.id == SolutionTemplate.rule_id)
             .join(Principle, Principle.id == SolutionTemplate.principle_id)
             .where(ProductionRule.flow.is_not(None), ProductionRule.enabled.is_(True),
                    SolutionTemplate.enabled.is_(True), Principle.enabled.is_(True))
             .order_by(ProductionRule.id))
    active = {normalized_fact(name) for name in db.scalars(
        select(Domain.name).where(Domain.enabled.is_(True)))}
    result: dict[str, str] = {}
    for flow in db.scalars(query):
        if not flow:
            continue
        domain = normalized_fact(facts.get("domain"))
        flow_domains = {normalized_fact(name) for name in flow["domains"]}
        if domain and (domain not in flow_domains or domain not in active):
            continue
        if not flow_domains & active:
            continue
        if not any(normalized_fact(facts.get(key)) == normalized_fact(flow[key])
                   for key in ("object", "goal")):
            continue
        for key in (flow["scenario"], flow["application"], flow["resource"]):
            result["xlsx_" + key] = flow["prompts"][key]
            if facts.get("xlsx_" + key) is not True:
                break
        else:
            for key in flow["checks"]:
                result["xlsx_" + key] = flow["prompts"][key]
    return list(result.items())

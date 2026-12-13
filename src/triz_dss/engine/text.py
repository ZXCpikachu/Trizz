"""Начальный словарный анализ: результаты являются предположениями."""

import re
from dataclasses import dataclass
from functools import lru_cache
from typing import Any

import pymorphy3  # type: ignore[import-untyped]

from triz_dss.domain.models import AnalysisSession, Constraint, Contradiction
from triz_dss.engine.contradictions import detect_general, detect_physical
from triz_dss.engine.domains import classify_domains
from triz_dss.engine.negation import negated_after
from triz_dss.engine.quantities import extract_quantities


@dataclass(frozen=True)
class Token:
    original: str
    lemma: str
    part_of_speech: str | None


@lru_cache(maxsize=1)
def _morphology() -> pymorphy3.MorphAnalyzer:
    return pymorphy3.MorphAnalyzer()


def tokenize(text: str) -> list[Token]:
    """Сохраняет отрицания и исходную форму наряду с нормальной формой."""
    tokens = []
    analyzer = _morphology()
    for word in re.findall(r"[А-Яа-яЁёA-Za-z]+|\d+(?:[.,]\d+)?", text):
        parsed = analyzer.parse(word.lower())[0]
        tokens.append(Token(word, parsed.normal_form, parsed.tag.POS))
    return tokens


def analyze(
    text: str, domain_terms: dict[str, frozenset[str]] | None = None,
    workbook_lexicon: list[dict[str, Any]] | None = None,
) -> AnalysisSession:
    text = text.strip()
    if len(text) < 10:
        raise ValueError("Опишите задачу подробнее: не менее 10 символов.")
    normalized = re.sub(r"\s+", " ", text.lower().replace("ё", "е"))
    session = AnalysisSession(text=text)
    session.facts["tokens"] = tokenize(text)
    session.facts["quantities"] = extract_quantities(text)
    candidates = classify_domains((token.lemma for token in session.facts["tokens"]), domain_terms)
    session.facts["domain_candidates"] = candidates
    if candidates and (len(candidates) == 1 or len(candidates[0].matched_terms) > len(candidates[1].matched_terms)):
        session.facts["domain"] = candidates[0].name
    if re.search(r"\bсервер\w*", normalized):
        session.facts["object"] = "сервер"
    if any(token.lemma == "процессор" for token in session.facts["tokens"]):
        session.facts["object"] = "процессор"
    # Предполагаем цель только при явном глаголе повышения. Простое упоминание
    # характеристики и отрицание не подтверждают намерение пользователя.
    target = r"(?:производительност\w*|быстродействи\w*)"
    increase = r"(?:увелич\w*|повыс\w*|повыш\w*|улучш\w*|нараст\w*)"
    goal_pattern = rf"\b(?P<verb>{increase})\s+(?:\w+\s+){{0,3}}{target}"
    for candidate in re.finditer(goal_pattern, normalized):
        if negated_after(normalized, candidate.end()):
            continue
        prefix = normalized[max(0, candidate.start() - 40):candidate.start()]
        prefix = re.split(r"[,.!?;:]", prefix)[-1]
        preceding = re.findall(r"[а-я]+", prefix)[-3:]
        forbidden = {"не", "без", "нельзя", "запрещено", "недопустимо", "нет"}
        parsed_verb = _morphology().parse(candidate.group("verb"))[0]
        if not (forbidden & set(preceding)) and parsed_verb.tag.POS in {"VERB", "INFN"}:
            session.facts["goal"] = "повысить производительность"
            break
    # Явное требование с инфинитивом даёт предположение о цели.
    # Не выбираем единственную цель, если сформулировано несколько разных.
    explicit_goals = set()
    goal_re = re.compile(
        r"\b(?:нужно|требуется|необходимо)\s+"
        r"(?P<goal>(?:увеличить|повысить|улучшить|снизить|уменьшить|сократить)\s+"
        r"(?:(?!\b(?:без|сохранив|но|при|не\s+нужно|не\s+требуется|"
        r"не\s+следует|нет\s+необходимости)\b)[а-яё0-9-]+\s*){1,8})",
        re.IGNORECASE,
    )
    for goal_match in goal_re.finditer(normalized):
        prefix = re.split(r"[,.!?;:]", normalized[:goal_match.start()])[-1]
        if set(re.findall(r"[а-яё]+", prefix)[-3:]) & {"не", "нельзя", "запрещено"}:
            continue
        if negated_after(normalized, goal_match.end()):
            continue
        explicit_goals.add(goal_match.group("goal").strip())
    if "goal" not in session.facts and len(explicit_goals) == 1:
        session.facts["goal"] = next(iter(explicit_goals))
    if workbook_lexicon:
        from triz_dss.engine.workbook_lexicon import match_workbook_lexicon

        aliases: set[str] = set()
        matched = match_workbook_lexicon(text, workbook_lexicon, session.facts.get("domain"), aliases)
        if not candidates and len(aliases) == 1:
            session.facts["domain"] = next(iter(aliases))
            matched = match_workbook_lexicon(text, workbook_lexicon, session.facts["domain"])
        raw_goal = session.facts.get("goal")
        if raw_goal and len(matched["goal"]) == 1:
            for entry in workbook_lexicon:
                if (entry.get("kind") == "goal" and entry.get("canonical") == matched["goal"][0]
                        and entry.get("domain") == session.facts.get("domain")
                        and entry["phrase"].replace("ё", "е") == raw_goal):
                    session.facts["goal"] = matched["goal"][0]
                    break
        session.facts["workbook_matches"] = matched
        for kind in ("object", "goal"):
            values = matched[kind]
            if kind not in session.facts and len(values) == 1:
                session.facts[kind] = values[0]
    matches = list(re.finditer(r"\bбез\s+([^,.!?;]+)", normalized))
    for match in matches:
        optional = bool(re.search(r"\b(?:желательно|по возможности)\s*$", normalized[:match.start()]))
        session.constraints.append(Constraint(description=match.group(1).strip(), mandatory=not optional))
    for pattern in (
        r"\bсохранив\s+([^,.!?;]+)",
        r"\bне\s+(?:ухудшить|изменять|изменить|превышать)\s+([^,.!?;]+)",
    ):
        for match in re.finditer(pattern, normalized):
            description = match.group(0).strip()
            if all(item.description != description for item in session.constraints):
                session.constraints.append(Constraint(description=description))
    for quantity in session.facts["quantities"]:
        from triz_dss.engine.quantities import Bound

        if quantity.bound is not Bound.UNSPECIFIED:
            description = f"{quantity.bound.value} {quantity.original}"
            if all(item.description != description for item in session.constraints):
                session.constraints.append(Constraint(description=description))
    if session.facts.get("goal") == "повысить производительность":
        for match in matches:
            session.contradictions.append(Contradiction(
                kind="потенциальное техническое", improving="производительность",
                worsening=match.group(1).strip(), evidence=match.group(0)))
    session.contradictions.extend(detect_physical(text, lambda part: (token.lemma for token in tokenize(part))))
    general = detect_general(text)
    if session.facts.get("goal") == "повысить производительность":
        general = [item for item in general if "производительност" not in (item.improving or "").casefold()]
    session.contradictions.extend(general)
    goals = {item.improving for item in general if item.improving}
    if "goal" not in session.facts and len(goals) == 1:
        session.facts["goal"] = next(iter(goals))
    return session

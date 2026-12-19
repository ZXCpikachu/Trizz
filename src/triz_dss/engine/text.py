"""Начальный словарный анализ: результаты являются предположениями."""

import re
from dataclasses import dataclass
from functools import lru_cache
from typing import Any

import pymorphy3  # type: ignore[import-untyped]

from triz_dss.domain.models import AnalysisSession, Constraint, Contradiction, FactMeta
from triz_dss.engine.constructions import Construction, detect_custom
from triz_dss.engine.contradictions import (
    detect_causal,
    detect_general,
    detect_physical,
    detect_requirements,
)
from triz_dss.engine.domains import classify_domains
from triz_dss.engine.matching import DEFAULT_FUZZY_THRESHOLD, normalize_text
from triz_dss.engine.negation import negated_after
from triz_dss.engine.quantities import extract_quantities


@dataclass(frozen=True)
class Token:
    original: str
    lemma: str
    part_of_speech: str | None
    start: int = 0
    end: int = 0


@lru_cache(maxsize=1)
def _morphology() -> pymorphy3.MorphAnalyzer:
    return pymorphy3.MorphAnalyzer()


def split_sentences(text: str) -> list[str]:
    """Разбиение на предложения без удаления отрицаний и союзов."""
    return [part.strip() for part in re.split(r"(?<=[.!?])\s+", text) if part.strip()]


def tokenize(text: str) -> list[Token]:
    """Сохраняет отрицания и исходную форму наряду с нормальной формой."""
    tokens = []
    analyzer = _morphology()
    for match in re.finditer(r"[А-Яа-яЁёA-Za-z]+|\d+(?:[.,]\d+)?", text):
        word = match.group(0)
        parsed = analyzer.parse(word.lower())[0]
        tokens.append(Token(word, parsed.normal_form, parsed.tag.POS,
                            match.start(), match.end()))
    return tokens


_OBJECT_NEGATION_AFTER = re.compile(
    r"\b(?:не\s+(?:нужен|нужна|нужно|требуется|используется|применяется|задействован\w*)"
    r"|не\s+должн\w*\s+(?:быть\s+)?(?:использ\w*|примен\w*|задейств\w*)"
    r"|нет\s+необходимости)\b",
    re.IGNORECASE,
)
_NEGATION_PREPOSITIONS = frozenset({"без", "вместо", "кроме"})
_NEGATION_WORDS = frozenset({"не", "нельзя"})
_NEGATION_EXCEPTIONS = frozenset({"только", "просто", "лишь"})
_CLAUSE_MARKS = ".!?;,"

# Характерные объекты для осторожного предположения. Порядок важен:
# при одновременном упоминании процессор уточняет сервер.
_OBJECT_TERMS = {
    "сервер": "сервер",
    "процессор": "процессор",
    "станок": "станок",
    "фундамент": "фундамент",
    "пациент": "пациент",
    "ученик": "ученик",
    "урожай": "урожай",
    "склад": "склад",
    "автомобиль": "автомобиль",
    "турбина": "турбина",
    "водопровод": "водопровод",
    "покупатель": "покупатель",
    "двигатель": "двигатель",
    "редуктор": "редуктор",
    "подшипник": "подшипник",
    "генератор": "генератор",
    "микросхема": "микросхема",
    "квартира": "квартира",
    "здание": "здание",
}
_DOMAIN_CONFIDENCE = {"словарь": 0.75, "синоним": 0.65, "нечёткое совпадение": 0.5}


def _clause_start(text: str, position: int) -> int:
    return max(text.rfind(mark, 0, position) for mark in _CLAUSE_MARKS) + 1


def _sentence_end(text: str, position: int) -> int:
    endings = [text.find(mark, position) for mark in ".!?;"]
    found = [ending for ending in endings if ending != -1]
    return min(found) if found else len(text)


def _negated_before(before: list[Token]) -> bool:
    for index in range(len(before) - 1, max(-1, len(before) - 5), -1):
        item = before[index]
        lemma = item.lemma.casefold().replace("ё", "е")
        if lemma in _NEGATION_PREPOSITIONS:
            return True
        if lemma in _NEGATION_WORDS:
            if (lemma == "не" and index + 1 < len(before)
                    and before[index + 1].lemma.casefold() in _NEGATION_EXCEPTIONS):
                continue
            if any(other.part_of_speech in {"NOUN", "NPRO"} for other in before[index + 1:]):
                continue
            return True
        if item.part_of_speech in {"NOUN", "NPRO"}:
            return any(
                token.lemma.casefold().replace("ё", "е") in _NEGATION_PREPOSITIONS
                for token in before[:index]
            )
    return False


def _negated_token_indices(tokens: list[Token], text: str) -> set[int]:
    """Индексы слов в отрицаемом объектном контексте, а не любые отрицания."""
    result: set[int] = set()
    for index, token in enumerate(tokens):
        start = _clause_start(text, token.start)
        before = [item for item in tokens[:index] if item.start >= start]
        tail = text[token.end:_sentence_end(text, token.end)]
        if _negated_before(before) or _OBJECT_NEGATION_AFTER.search(tail):
            result.add(index)
    # «Не использовать сервер и процессор»: согласованное дополнение.
    for index in range(1, len(tokens) - 1):
        if index - 1 not in result or tokens[index].lemma.casefold() not in {"и", "или"}:
            continue
        following = index + 1
        if tokens[following].part_of_speech in {"ADJF", "ADJS", "PRTF"}:
            following += 1
        if following >= len(tokens) or tokens[following].part_of_speech not in {"NOUN", "NPRO"}:
            continue
        between = text[tokens[index - 1].end:tokens[following].start]
        if not re.search(r"[,.;:!?]", between):
            result.add(following)
    return result


def _positive_text(text: str, tokens: list[Token], negated: set[int]) -> str:
    """Текст без отрицаемых слов, чтобы они не питали словарные совпадения."""
    chars = list(text)
    for index in negated:
        token = tokens[index]
        for position in range(token.start, token.end):
            chars[position] = " "
    return "".join(chars)


def _snippet(text: str, limit: int = 180) -> str:
    value = " ".join(text.split())
    return value if len(value) <= limit else value[:limit - 1].rstrip() + "…"


def _remember(
    session: AnalysisSession,
    key: str,
    value: Any,
    method: str,
    confidence: float,
    source: str,
    *,
    force: bool = False,
) -> None:
    """Сохранить значение и происхождение; более сильное свидетельство важнее."""
    if value is None or value == "" or value == ():
        return
    existing = session.fact_meta.get(key)
    if existing is not None and not force and existing.confidence > confidence:
        return
    session.facts[key] = value
    session.fact_meta[key] = FactMeta(value, _snippet(source), method,
                                      max(0.0, min(1.0, confidence)), False)


def _known_objects(positive_lemmas: set[str]) -> list[str]:
    return [name for name in _OBJECT_TERMS if name in positive_lemmas]


def _token_source(tokens: list[Token], negated: set[int], lemma: str) -> str:
    for index, token in enumerate(tokens):
        if index not in negated and token.lemma.casefold().replace("ё", "е") == lemma:
            return token.original
    return lemma


def _sentence_with(text: str, terms: tuple[str, ...]) -> str:
    normalized_terms = [normalize_text(term) for term in terms if term]
    for sentence in split_sentences(text):
        normalized = normalize_text(sentence)
        if any(term[:5] in normalized for term in normalized_terms if term):
            return sentence
    return split_sentences(text)[0] if text.strip() else ""


def _extract_components(session: AnalysisSession, text: str) -> None:
    pattern = re.compile(
        r"\b(?P<subject>[А-Яа-яЁёA-Za-z-]+)\s+"
        r"(?:состоит\s+из|включает\s+в\s+себя|включает|компоненты?)\s+"
        r"(?P<value>[^.!?;]+)",
        re.IGNORECASE,
    )
    for match in pattern.finditer(text):
        prefix = text[max(0, match.start() - 8):match.start()].casefold()
        if re.search(r"\bне\s*$", prefix):
            continue
        raw = match.group("value")
        parts = [part.strip(" ,.-") for part in re.split(r"\s+и\s+|,", raw)]
        parts = [part for part in parts if part]
        if not parts:
            continue
        subject = match.group("subject").casefold().replace("ё", "е")
        if subject in _OBJECT_TERMS:
            _remember(session, "object", _OBJECT_TERMS[subject], "конструкция", 0.85,
                      match.group(0), force=True)
        _remember(session, "components", tuple(parts), "конструкция", 0.8,
                  match.group(0), force=True)
        if len(parts) == 1:
            _remember(session, "component", parts[0], "конструкция", 0.75,
                      match.group(0), force=True)
        return


def _extract_problem(session: AnalysisSession, text: str) -> None:
    patterns = (
        re.compile(
            r"\b(?:основная\s+)?проблема\s+(?:заключается\s+в|состоит\s+в|это)?\s*"
            r"(?P<value>[^.!?;]+)",
            re.IGNORECASE,
        ),
        re.compile(r"\bпроблемой\s+является\s+(?P<value>[^.!?;]+)", re.IGNORECASE),
    )
    for pattern in patterns:
        match = pattern.search(text)
        if match:
            _remember(session, "problem", match.group("value").strip(" ,.-"),
                      "конструкция", 0.75, match.group(0), force=True)
            return


def _extract_resources(session: AnalysisSession, text: str) -> None:
    pattern = re.compile(
        r"\b(?:доступные\s+ресурсы|ресурсы|в\s+распоряжении)\s*[:\-—]?\s*"
        r"(?P<value>[^.!?;]+)",
        re.IGNORECASE,
    )
    match = pattern.search(text)
    if match:
        _remember(session, "resources", match.group("value").strip(" ,.-"),
                  "конструкция", 0.8, match.group(0), force=True)


def _extract_change(session: AnalysisSession) -> None:
    goal = session.facts.get("goal")
    if not isinstance(goal, str) or not goal.strip():
        return
    words = normalize_text(goal).split()
    if not words:
        return
    mapping = {
        "увеличить": ("увеличить", "повысить", "улучшить", "нарастить", "поднять",
                      "ускорить"),
        "уменьшить": ("снизить", "уменьшить", "сократить"),
        "устранить": ("устранить", "убрать", "исключить"),
        "сохранить": ("сохранить", "обеспечить", "поддержать"),
    }
    first = words[0]
    for canonical, stems in mapping.items():
        if any(first.startswith(stem) for stem in stems):
            target = " ".join(words[1:])
            _remember(session, "change", f"{canonical} {target}".strip(),
                      "правило", 0.8, goal, force=True)
            return


def _extract_characteristics(session: AnalysisSession) -> None:
    improving = tuple(dict.fromkeys(
        item.improving for item in session.contradictions if item.improving
    ))
    worsening = tuple(dict.fromkeys(
        item.worsening for item in session.contradictions if item.worsening
    ))
    if improving:
        _remember(session, "improving_characteristics", improving, "противоречие",
                  0.65, "; ".join(improving), force=True)
    if worsening:
        _remember(session, "worsening_characteristics", worsening, "противоречие",
                  0.65, "; ".join(worsening), force=True)


def _record_structure_meta(session: AnalysisSession) -> None:
    if session.constraints:
        descriptions = tuple(item.description for item in session.constraints)
        session.fact_meta["constraints"] = FactMeta(
            descriptions, _snippet("; ".join(descriptions)), "правило", 0.8, False,
        )
    if session.contradictions:
        summaries = tuple(
            f"{item.kind}: {item.improving or '—'} / {item.worsening or '—'}"
            for item in session.contradictions
        )
        session.fact_meta["contradictions"] = FactMeta(
            summaries, _snippet("; ".join(summaries)), "правило", 0.65, False,
        )
    if session.facts.get("quantities"):
        session.fact_meta["quantities"] = FactMeta(
            tuple(session.facts["quantities"]),
            _snippet("; ".join(item.original for item in session.facts["quantities"])),
            "правило", 0.95, False,
        )


def _engineering_context(session: AnalysisSession, text: str, positive: str) -> None:
    """Распознаём предмет задачи, оставляя применимость на подтверждение."""
    facts = session.facts
    if re.search(r"\b(?:нельзя|запрещено|невозможно)\s+(?:увелич\w*|повыш\w*)\s+высоту хранения"
                 r"|\bбез увеличения высоты хранения", text):
        facts["fixed_storage_height"] = True
    if re.search(r"\b(?:нет|без)\s+вытяжного воздуха|вытяжного воздуха[^.!?]{0,40}\bнет\b", text):
        facts["no_exhaust"] = True
    if re.search(r"\b(?:нет|без)\s+паллет\b|\bпаллет\s+нет\b", text):
        facts["no_pallets"] = True
    if re.search(r"\b(?:утечек|потерь сжатого воздуха)(?: в (?:водопроводе|сети|пневмосети)| воды| сжатого воздуха)?\s+нет\b"
                 r"|\b(?:утечки|потери сжатого воздуха)(?: в (?:водопроводе|сети|пневмосети)| воды| сжатого воздуха)?\s+отсутствуют\b"
                 r"|\bнет\s+утечек\b", text):
        facts["no_leaks"] = True
    if re.search(r"\bне (?:нужно|требуется) (?:снижать|снизить|уменьшать|уменьшить) расход сжатого воздуха", text):
        facts["no_air_saving"] = True
    if facts.get("object") in ("сервер", "процессор"):
        return
    contexts = []
    if (not facts.get("no_air_saving") and not facts.get("no_leaks")
            and re.search(r"\bсжат\w+ воздух", positive) and re.search(r"расход|утечк|потер", positive)):
        contexts.append(("производство", "пневмосеть"))
    if (not facts.get("no_leaks") and re.search(r"водопровод\w*|водоснабжен\w*", positive)
            and re.search(r"утечк|потер\w* воды", positive)):
        contexts.append(("водоснабжение", "водопровод"))
    if re.search(r"дымовых газов|уходящих газов", positive) and re.search(r"подогрев\w* воды", positive):
        contexts.append(("энергетика", "котельная"))
    if not facts.get("no_exhaust") and re.search(r"вытяжн\w+ воздух", positive) and re.search(
            r"приточн\w+ воздух|рекуперац|расход тепла", positive):
        contexts.append(("энергетика", "вентиляционный выброс"))
    if len(contexts) != 1:
        return
    domain, obj = contexts[0]
    if facts.get("domain") not in (None, domain) or facts.get("object") not in (None, obj):
        return
    for key, value in (("domain", domain), ("object", obj)):
        if key not in facts:
            _remember(session, key, value, "правило", 0.8, session.text, force=True)


def analyze(
    text: str, domain_terms: dict[str, frozenset[str]] | None = None,
    workbook_lexicon: list[dict[str, Any]] | None = None,
    *,
    fuzzy_threshold: float = DEFAULT_FUZZY_THRESHOLD,
    constructions: tuple[Construction, ...] = (),
) -> AnalysisSession:
    text = text.strip()
    if len(text) < 10:
        raise ValueError("Опишите задачу подробнее: не менее 10 символов.")
    if not 0 < fuzzy_threshold <= 1:
        raise ValueError("Порог нечёткого сопоставления должен быть от 0 до 1.")
    normalized = re.sub(r"\s+", " ", text.lower().replace("ё", "е"))
    session = AnalysisSession(text=text)
    tokens = tokenize(text)
    session.facts["tokens"] = tokens
    session.facts["quantities"] = extract_quantities(text)
    negated = _negated_token_indices(tokens, text)
    positive_lemmas = {token.lemma for index, token in enumerate(tokens) if index not in negated}
    candidates = classify_domains(positive_lemmas, domain_terms,
                                  text=_positive_text(text, tokens, negated),
                                  fuzzy_threshold=fuzzy_threshold)
    session.facts["domain_candidates"] = candidates
    if candidates:
        session.facts["domains"] = tuple(candidate.name for candidate in candidates)
    if candidates and (len(candidates) == 1 or candidates[0].score > candidates[1].score):
        top = candidates[0]
        _remember(session, "domain", top.name, top.method,
                  _DOMAIN_CONFIDENCE.get(top.method, 0.55),
                  _sentence_with(text, top.matched_terms), force=True)
    objects = _known_objects(positive_lemmas)
    if "процессор" in objects:
        _remember(session, "object", "процессор", "словарь", 0.8,
                  _token_source(tokens, negated, "процессор"), force=True)
    elif "сервер" in objects:
        _remember(session, "object", "сервер", "словарь", 0.8,
                  _token_source(tokens, negated, "сервер"), force=True)
    elif len(objects) == 1:
        _remember(session, "object", objects[0], "словарь", 0.75,
                  _token_source(tokens, negated, objects[0]), force=True)
    # Предполагаем цель только при явном глаголе повышения. Простое упоминание
    # характеристики и отрицание не подтверждают намерение пользователя.
    target = (r"(?:производительност\w*|быстродействи\w*|"
              r"скорост\w*\s+(?:работы|обработки|вычислений)|"
              r"(?:работу|работы|обработку|обработки|вычисления|вычислений)\s+"
              r"(?:сервера|узла|системы|программы))")
    increase = (r"(?:увелич\w*|повыс\w*|повыш\w*|улучш\w*|нараст\w*|"
                r"подним\w*|подня\w*|ускор\w*)")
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
            _remember(session, "goal", "повысить производительность", "правило", 0.85,
                      candidate.group(0), force=True)
            break
    # Явное требование с инфинитивом даёт предположение о цели.
    # Не выбираем единственную цель, если сформулировано несколько разных.
    explicit_goals = set()
    goal_re = re.compile(
        r"\b(?:нужно|требуется|необходимо)\s+"
        r"(?P<goal>(?:увеличить|повысить|улучшить|снизить|уменьшить|сократить|"
        r"устранить|убрать|исключить|сохранить|обеспечить|поддержать|"
        r"поднять|поднимать|ускорить|ускорять)\s+"
        r"(?:(?!\b(?:без|сохранив|но|при|не\s+нужно|не\s+требуется|"
        r"не\s+следует|нет\s+необходимости)\b)[а-яё0-9-]+\s*){1,8})",
        re.IGNORECASE,
    )
    explicit_source = ""
    for goal_match in goal_re.finditer(normalized):
        prefix = re.split(r"[,.!?;:]", normalized[:goal_match.start()])[-1]
        if set(re.findall(r"[а-яё]+", prefix)[-3:]) & {"не", "нельзя", "запрещено"}:
            continue
        if negated_after(normalized, goal_match.end()):
            continue
        explicit_goals.add(goal_match.group("goal").strip())
        explicit_source = goal_match.group(0)
    if "goal" not in session.facts and len(explicit_goals) == 1:
        _remember(session, "goal", next(iter(explicit_goals)), "конструкция", 0.9,
                  explicit_source, force=True)
    if workbook_lexicon:
        from triz_dss.engine.workbook_lexicon import match_workbook_lexicon

        aliases: set[str] = set()
        matched = match_workbook_lexicon(text, workbook_lexicon, session.facts.get("domain"), aliases)
        if not candidates and len(aliases) == 1:
            _remember(session, "domain", next(iter(aliases)), "словарь книги", 0.75,
                      next(iter(aliases)), force=True)
            matched = match_workbook_lexicon(text, workbook_lexicon, session.facts["domain"])
        raw_goal = session.facts.get("goal")
        if raw_goal and len(matched["goal"]) == 1:
            for entry in workbook_lexicon:
                if (entry.get("kind") == "goal" and entry.get("canonical") == matched["goal"][0]
                        and entry.get("domain") == session.facts.get("domain")
                        and entry["phrase"].replace("ё", "е") == raw_goal):
                    _remember(session, "goal", matched["goal"][0], "словарь книги", 0.85,
                              entry["phrase"], force=True)
                    break
        session.facts["workbook_matches"] = matched
        if len(matched["object"]) >= 2:
            session.facts.pop("object", None)
            session.fact_meta.pop("object", None)
        for kind in ("object", "goal"):
            values = matched[kind]
            if len(values) == 1:
                _remember(session, kind, values[0], "словарь книги", 0.85,
                          values[0], force=True)
    matches = list(re.finditer(r"\bбез\s+((?:(?!\s+и\s+без\b)[^,.!?;])+)", normalized))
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
    session.contradictions.extend(detect_causal(text))
    custom = detect_custom(text, constructions)
    session.contradictions.extend(custom)
    requirements = detect_requirements(text)
    if requirements:
        _remember(session, "simultaneous_requirements", tuple(requirements), "конструкция",
                  0.75, "; ".join(requirements), force=True)
    goals = {item.improving for item in (*general, *custom) if item.improving}
    if "goal" not in session.facts and len(goals) == 1:
        source = next((item for item in (*general, *custom) if item.improving), None)
        _remember(session, "goal", next(iter(goals)), "противоречие", 0.65,
                  source.evidence if source is not None else next(iter(goals)), force=True)
    _engineering_context(session, normalized, _positive_text(text, tokens, negated).lower())
    _extract_components(session, text)
    _extract_problem(session, text)
    _extract_resources(session, text)
    _extract_change(session)
    _extract_characteristics(session)
    _record_structure_meta(session)
    return session

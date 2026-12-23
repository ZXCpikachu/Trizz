"""Осторожное извлечение явных физических, технических и обобщённых противоречий."""

import re
from collections.abc import Callable, Iterable

from triz_dss.domain.models import Contradiction
from triz_dss.engine.matching import normalize_text
from triz_dss.engine.negation import negated_after, negated_tail

_PAIRS = (
    ("жесткий", "гибкий"),
    ("жесткость", "гибкость"),
    ("горячий", "холодный"),
    ("большой", "маленький"),
    ("прочный", "хрупкий"),
    ("прочность", "хрупкость"),
    ("твердый", "мягкий"),
    ("твердость", "мягкость"),
    ("легкий", "тяжелый"),
    ("упругий", "пластичный"),
    ("упругость", "пластичность"),
    ("открытый", "закрытый"),
)
_MODAL = re.compile(r"(?<!не )\bдолж\w*\s+быть\b", re.IGNORECASE)
_REQUIREMENT = re.compile(
    r"\b(?:обеспеч\w*|сохран\w*|требу\w*|нужн\w*|необходим\w*)\b",
    re.IGNORECASE,
)
_VERB = (r"(?:повысить|увеличить|улучшить|снизить|уменьшить|сократить|"
         r"устранить|убрать|исключить|сохранить|обеспечить)")
_TARGET = r"(?P<target>[^,.!?;]{1,120}?)"
_LIMIT = r"(?P<limit>[^,.!?;]{1,120})"
_GENERAL_PATTERNS = (
    re.compile(rf"\b(?P<verb>{_VERB})\s+{_TARGET}\s+без\s+{_LIMIT}", re.IGNORECASE),
    re.compile(
        rf"\b(?P<verb>{_VERB})\s+{_TARGET}\s*,?\s*"
        rf"(?:сохранив|не\s+ухудшив|не\s+изменив|при\s+сохранении)\s+{_LIMIT}",
        re.IGNORECASE,
    ),
    re.compile(
        rf"\b(?P<verb>{_VERB})\s+{_TARGET}\s*,?\s*но\s+(?:при\s+этом\s+)?"
        rf"(?:не\s+)?(?:ухудшить|увеличить|снизить|допустить)\s+{_LIMIT}",
        re.IGNORECASE,
    ),
    re.compile(
        rf"\b(?P<verb>{_VERB})\s+{_TARGET}\s+при\s+ограниченн\w+\s+{_LIMIT}",
        re.IGNORECASE,
    ),
)
_CAUSAL_MORE_LESS = re.compile(
    r"\bчем\s+(?:больше|выше|сильнее)\s+(?P<improving>[^,;.!?]{1,80}?)\s*,?\s*"
    r"тем\s+(?:меньше|ниже|слабее)\s+(?P<worsening>[^,;.!?]{1,80})",
    re.IGNORECASE,
)
_CAUSAL_CHANGE = re.compile(
    r"\bпри\s+(?P<change>увеличении|повышении|уменьшении|снижении|росте)\s+"
    r"(?P<improving>[^,;.!?]{1,80}?)\s+(?!не\b)"
    r"(?P<effect>возникает|появляется|растет|растёт|увеличивается|снижается|"
    r"уменьшается|ухудшается)\s+(?P<worsening>[^,;.!?]{1,80})",
    re.IGNORECASE,
)
_REQUIREMENT_PATTERNS = (
    re.compile(
        r"\b(?:необходимо|нужно|требуется)\s+одновременно\s+"
        r"(?:обеспечить|сохранить|поддержать)\s+(?P<first>[^,;.!?]{1,80}?)"
        r"\s+и\s+(?P<second>[^,;.!?]{1,80})",
        re.IGNORECASE,
    ),
    re.compile(
        r"\bодновременно\s+(?:обеспечить|сохранить|поддержать)\s+"
        r"(?P<first>[^,;.!?]{1,80}?)\s+и\s+(?P<second>[^,;.!?]{1,80})",
        re.IGNORECASE,
    ),
)
_NEGATION = frozenset({"не", "нет", "нельзя", "запрещено", "недопустимо"})
_TIME_MARKERS = ("во время", "после", "до", "сначала", "затем", "зимой", "летом",
                 "днем", "ночью")
_SPACE_MARKERS = ("внутри", "снаружи", "в помещении", "на улице", "слева", "справа",
                  "вверху", "внизу")
_PART_MARKERS = ("систем", "част", "корпус", "детал", "устройств", "элемент")


def _separation(part: str) -> tuple[str, ...]:
    """Правила разделения требований; отсутствие признаков не доказывает разделение."""
    lower = normalize_text(part)
    found: list[str] = []
    conditions = re.findall(r"\bпри\s+[а-яё0-9-]+(?:\s+[а-яё0-9-]+)?", lower)
    if len(conditions) >= 2:
        found.append("по условиям")
    time_hits = [marker for marker in _TIME_MARKERS if re.search(rf"\b{marker}\b", lower)]
    if len(time_hits) >= 2:
        found.append("во времени")
    space_hits = [marker for marker in _SPACE_MARKERS if marker in lower]
    if len(space_hits) >= 2:
        found.append("в пространстве")
    part_hits = [marker for marker in _PART_MARKERS if re.search(rf"\b{marker}", lower)]
    if len(part_hits) >= 2:
        found.append("между системой и её частями")
    return tuple(found)


def _append_unique(results: list[Contradiction], item: Contradiction) -> None:
    key = (item.kind, item.improving, item.worsening, item.evidence)
    if all((existing.kind, existing.improving, existing.worsening, existing.evidence) != key
           for existing in results):
        results.append(item)


def detect_physical(text: str, lemmatize: Callable[[str], Iterable[str]]) -> list[Contradiction]:
    """Явные противоположные свойства и требование к одному объекту в одном предложении."""
    results: list[Contradiction] = []
    for part in re.split(r"[.!?;]+", text):
        part = part.strip()
        if not part:
            continue
        # Противоположные свойства признаются только при явной модальности
        # («должен быть») или явном требовании обеспечить/сохранить оба.
        explicit_requirement = (
            _REQUIREMENT.search(part) is not None
            and re.search(r"\bи\b|\bодновременно\b", part, re.IGNORECASE) is not None
        )
        if _MODAL.search(part) is None and not explicit_requirement:
            continue
        lemmas = {lemma.casefold().replace("ё", "е") for lemma in lemmatize(part)}
        if _NEGATION.intersection(lemmas):
            # Без синтаксического разбора область действия отрицания неясна.
            continue
        if "и" not in lemmas and "одновременно" not in lemmas:
            continue
        for first, second in _PAIRS:
            if first in lemmas and second in lemmas:
                _append_unique(results, Contradiction(
                    kind="потенциальное физическое", improving=first,
                    worsening=second, evidence=part, separation=_separation(part),
                ))
    return results


def detect_general(text: str) -> list[Contradiction]:
    """Явная цель с ограничением — возможный конфликт, не доказанная причинность."""
    results: list[Contradiction] = []
    for pattern in _GENERAL_PATTERNS:
        for match in pattern.finditer(text):
            prefix = text[max(0, match.start() - 40):match.start()].casefold()
            prefix = re.split(r"[,.!?;:]", prefix)[-1]
            preceding = re.findall(r"[а-яё]+", prefix)[-3:]
            if (_NEGATION.intersection(preceding) or negated_after(text, match.end())
                    or negated_tail(match.group("limit"))):
                continue
            goal = f"{match.group('verb')} {match.group('target').strip()}"
            _append_unique(results, Contradiction(
                kind="потенциальное обобщённое", improving=goal,
                worsening=match.group("limit").strip(), evidence=match.group(0),
            ))
    return results


def detect_causal(text: str) -> list[Contradiction]:
    """Явные причинные формулировки «чем больше…» и «при увеличении…»."""
    results: list[Contradiction] = []
    for match in _CAUSAL_MORE_LESS.finditer(text):
        prefix = text[max(0, match.start() - 40):match.start()].casefold()
        if _NEGATION.intersection(re.findall(r"[а-яё]+", prefix)[-3:]):
            continue
        _append_unique(results, Contradiction(
            kind="потенциальное техническое",
            improving=match.group("improving").strip(),
            worsening=match.group("worsening").strip(),
            evidence=match.group(0),
        ))
    for match in _CAUSAL_CHANGE.finditer(text):
        prefix = text[max(0, match.start() - 40):match.start()].casefold()
        if _NEGATION.intersection(re.findall(r"[а-яё]+", prefix)[-3:]):
            continue
        if re.search(r"\bне\s+$", text[:match.start("effect")], re.IGNORECASE):
            continue
        _append_unique(results, Contradiction(
            kind="потенциальное техническое",
            improving=match.group("improving").strip(),
            worsening=match.group("worsening").strip(),
            evidence=match.group(0),
        ))
    return results


def detect_requirements(text: str) -> list[str]:
    """Одновременные требования — это не доказанное противоречие."""
    results: list[str] = []
    for pattern in _REQUIREMENT_PATTERNS:
        for match in pattern.finditer(text):
            prefix = text[max(0, match.start() - 30):match.start()].casefold()
            if _NEGATION.intersection(re.findall(r"[а-яё]+", prefix)[-3:]):
                continue
            for key in ("first", "second"):
                value = match.group(key).strip()
                if value and value not in results:
                    results.append(value)
    return results

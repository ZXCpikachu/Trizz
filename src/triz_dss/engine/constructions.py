"""Безопасные пользовательские конструкции с заполнителями {X} и {Y}.

Шаблон не является регулярным выражением: литералы экранируются, а
заполнители превращаются в ограниченные фрагменты. Это исключает
произвольный код и неконтролируемые regex-выражения.
"""

import re
from dataclasses import dataclass
from functools import lru_cache

from triz_dss.domain.models import Contradiction
from triz_dss.engine.matching import normalize_text
from triz_dss.engine.negation import negated_after, negated_tail

KINDS = {
    "обобщённое": "потенциальное обобщённое",
    "техническое": "потенциальное техническое",
}
_PLACEHOLDER = re.compile(r"\{(X|Y)\}", re.IGNORECASE)
_NEGATION = frozenset({"не", "нет", "нельзя", "запрещено", "недопустимо"})
_FRAGMENT = r"[^,;.!?]{1,120}?"
_FRAGMENT_TAIL = r"[^,;.!?]{1,120}"


@dataclass(frozen=True)
class Construction:
    id: int
    template: str
    kind: str
    enabled: bool = True
    provenance: str = ""


def validate_construction(template: str, kind: str) -> str:
    """Проверить шаблон до сохранения; вернуть нормализованный текст."""
    value = normalize_text(template)
    if not value or len(value) > 300:
        raise ValueError("Шаблон конструкции должен быть длиной до 300 символов.")
    if kind not in KINDS:
        raise ValueError("Тип конструкции должен быть «обобщённое» или «техническое».")
    names = [name.upper() for name in _PLACEHOLDER.findall(value)]
    if names.count("X") != 1 or names.count("Y") != 1:
        raise ValueError("Шаблон должен содержать ровно один {X} и один {Y}.")
    if re.search(r"[{}]", _PLACEHOLDER.sub("", value)):
        raise ValueError("В шаблоне допустимы только заполнители {X} и {Y}.")
    if not re.search(r"[а-яёa-z]", value):
        raise ValueError("Добавьте в шаблон слова, а не только заполнители.")
    return _PLACEHOLDER.sub(lambda match: "{" + match.group(1).upper() + "}", value)


@lru_cache(maxsize=512)
def _compiled(template: str) -> re.Pattern[str]:
    parts = _PLACEHOLDER.split(template)
    pattern = ""
    for index, part in enumerate(parts):
        if index % 2 == 0:
            pattern += re.escape(part)
        else:
            following = parts[index + 1] if index + 1 < len(parts) else ""
            fragment = _FRAGMENT_TAIL if not following.strip() else _FRAGMENT
            pattern += rf"(?P<{part}>{fragment})"
    return re.compile(pattern, re.IGNORECASE)


def detect_custom(
    text: str, constructions: tuple[Construction, ...] | None,
) -> list[Contradiction]:
    """Применить только включённые конструкции; отрицание отменяет совпадение."""
    if not constructions:
        return []
    normalized = normalize_text(text)
    results: list[Contradiction] = []
    seen: set[tuple[str, str, str, str]] = set()
    for construction in constructions:
        if not construction.enabled or construction.kind not in KINDS:
            continue
        try:
            template = validate_construction(construction.template, construction.kind)
        except ValueError:
            continue
        match = _compiled(template).search(normalized)
        if match is None:
            continue
        prefix = normalized[max(0, match.start() - 40):match.start()]
        preceding = re.findall(r"[а-яёa-z]+", prefix)[-3:]
        if (_NEGATION.intersection(preceding)
                or negated_after(normalized, match.end())
                or negated_tail(match.group(0))):
            continue
        improving = match.group("X").strip(" ,.-")
        worsening = match.group("Y").strip(" ,.-")
        if not improving or not worsening:
            continue
        item = Contradiction(
            kind=KINDS[construction.kind], improving=improving, worsening=worsening,
            evidence=match.group(0),
        )
        key = (item.kind, item.improving or "", item.worsening or "", item.evidence)
        if key not in seen:
            seen.add(key)
            results.append(item)
    return results

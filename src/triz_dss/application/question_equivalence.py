"""Консервативная эквивалентность русских вопросов без LLM и зависимостей.

Нормализуются ё, регистр, пунктуация, вопросительные/вводные слова, простые
предлоги, порядок слов и частые морфологические варианты одной формулировки.
Разные числа, объекты, признаки (внутренний/наружный), действия, доступ и
разрешение, отрицания намеренно не склеиваются.
"""

from __future__ import annotations

import re

_WORD_RE = re.compile(r"[0-9A-Za-zА-Яа-яЁё]+")

_FILLER_WORDS = frozenset(
    {
        # вопросительные/связочные слова
        "ли", "ль", "разве", "неужели", "есть", "имеется", "имеются",
        "имеет", "имеют", "существует", "существуют", "присутствует",
        "присутствуют", "обладает", "обладают", "является", "являются",
        "являлся", "являлась", "являлись", "являться",
        # вводные слова и вежливые обороты
        "кстати", "например", "пожалуйста", "скажите", "подскажите",
        "уточните", "собственно", "вообще", "интересно", "наверное",
        "вероятно", "видимо", "похоже", "впрочем", "словом", "пожалста",
        # простые предлоги/союзы, не несущие различительного признака
        "а", "и", "но", "в", "во", "на", "к", "ко", "у", "с", "со", "из",
        "от", "по", "для", "о", "об", "обо", "за", "при", "чем", "что",
    }
)
_INTRO_PATTERNS = (
    r"\bкак\s+известно\b",
    r"\bкак\s+вы\s+думаете\b",
    r"\bпо\s+вашему\s+мнению\b",
    r"\bс\s+вашей\s+точки\s+зрения\b",
    r"\bесли\s+можно\b",
    r"\bбудьте\s+добры\b",
)
# Сохраняем значимые ограничители/отрицания/количественные границы:
# не, ни, нет, нельзя, без, только, до, после, между, через, над, под, более, менее.

_ENDINGS = tuple(
    sorted(
        {
            "иями", "ями", "ами", "ого", "его", "ному", "ому", "ему",
            "ыми", "ими", "ными", "него", "ная", "нее", "ние", "ний",
            "ной", "ное", "ные", "ный", "ную", "няя", "нюю", "ней", "ным",
            "ного", "ном", "ать", "ять", "ить", "еть", "уть", "ыть",
            "ая", "яя", "ое", "ее", "ые", "ие", "ой", "ей", "ую", "юю",
            "ах", "ях", "ов", "ев", "ам", "ям", "ом", "ем",
            "на", "ен", "но", "ны", "ы", "и", "а", "я", "о", "е", "у", "ю", "ь",
        },
        key=len,
        reverse=True,
    )
)


def _normalize_text(text: str) -> str:
    value = str(text or "").casefold().replace("ё", "е")
    value = re.sub(r"[^0-9a-zа-я]+", " ", value)
    value = " ".join(value.split())
    for pattern in _INTRO_PATTERNS:
        value = re.sub(pattern, " ", value)
    # «есть ли» — экзистенциальная связка; сами слова также в _FILLER_WORDS.
    value = re.sub(r"\b(есть|имеется|существует|присутствует)\s+ли\b", " ", value)
    return " ".join(value.split())


def _stem(token: str) -> str:
    if not token.isalpha() or len(token) <= 3:
        return token
    for ending in _ENDINGS:
        if token.endswith(ending) and len(token) - len(ending) >= 4:
            stemmed = token[: -len(ending)]
            # снаружи/наружный — один признак "снаружи/наружный"; внутренний — другой.
            if stemmed.startswith("снаруж"):
                stemmed = stemmed[1:]
            return stemmed
    if token.startswith("снаруж"):
        return token[1:]
    return token


def question_tokens(question: str) -> list[str]:
    """Значимые нормализованные основы слов вопроса (порядок слов не важен)."""
    tokens: list[str] = []
    for raw in _WORD_RE.findall(_normalize_text(question)):
        token = raw.casefold()
        if token in _FILLER_WORDS:
            continue
        if not token.isdigit():
            token = _stem(token)
        if token:
            tokens.append(token)
    return tokens


_MOUNT = re.compile(
    r"\b(?:поставить|ставить|установить|устанавливать|установк[ауи]|"
    r"разместить|размещать|размещени[ея]|смонтировать|монтировать|монтаж[ау]?|"
    r"закрепить|креплени[ея])\b"
)
_PERMISSION = re.compile(
    r"\b(?:можно|допустим(?:а|о|ы)?|разрешен(?:а|о|ы)?|разрешается|"
    r"допускается|допускаются|разрешение на)\b"
)
_OUTSIDE = re.compile(r"\b(?:наружн|внешн)\w*\b|\bснаружи\b")


def _installation_intent(value: str, task: str) -> str:
    """Сравниваем действие, оборудование и место независимо от формы вопроса."""
    if not _MOUNT.search(value):
        return value
    value = _MOUNT.sub("монтаж", value)
    value = re.sub(r"\b(?:имеется |есть )?возможность (?:для )?монтаж\b",
                   "возможно монтаж", value)
    value = re.sub(r"\bвозмож(?:ен|на|но|ны)\b", "возможно", value)
    value = _PERMISSION.sub("разрешение", value)
    value = re.sub(r"\bразрешение ли\b", "разрешение", value)
    value = re.sub(r"\b(?:осуществить|выполнить|произвести) монтаж\b", "монтаж", value)
    value = re.sub(r"\bсенсор(?:а|ы|ов|у|ом|ами)?\b", "датчик", value)
    # Внешний монтаж на поверхности и наружная установка — один признак.
    # Место, количество, тип оборудования и ограничения остаются в ключе.
    value = _OUTSIDE.sub("наружный", value)
    value = re.sub(r"\bнаружный (?:поверхност[ьи]|стенк[еуы])\b", "наружный", value)
    value = re.sub(r"\bнаружный(?: наружный)+\b", "наружный", value)
    # В задаче про один объект «внутри X» место наружного монтажа
    # часто опущено. Сохраняем уточнённые места и не смешиваем несколько объектов.
    if task and re.search(r"\bдатчик\w*\b", value):
        context = _normalize_text(task)
        targets = re.findall(r"\b(?:внутри|снаружи|в|на) ([а-я]{4,})\b", context)
        if len(targets) == 1 and not re.search(r"\b(?:и|или|между)\b", context):
            anchor = _stem(targets[0])
            tokens = value.split()
            indices = [i for i, t in enumerate(tokens) if _stem(t) == anchor]
            if len(indices) == 1:
                pos = indices[0]
                on_object = pos > 0 and tokens[pos - 1] == "на"
                on_surface = tokens[max(0, pos - 2):pos] in (
                    ["на", "поверхности"], ["на", "поверхность"],
                )
                if (
                    (on_object or on_surface)
                    and "наружный" not in tokens
                    and not any(t.startswith("внутр") for t in tokens)
                ):
                    tokens[pos - 1] = "наружный"
                if "наружный" in tokens:
                    tokens.pop(pos)
                    value = " ".join(tokens)
    return value


def canonical_question_key(question: str, *, task: str = "") -> str:
    """Канонический ключ: отсортированные основы; точные повторы и перефразы равны."""
    value = _installation_intent(_normalize_text(question), task)
    return " ".join(sorted(question_tokens(value)))


def questions_equivalent(left: str, right: str) -> bool:
    left_key = canonical_question_key(left)
    return bool(left_key) and left_key == canonical_question_key(right)

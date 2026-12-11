"""Начальный словарь предметных областей: авторские, проверяемые эвристики."""

from collections.abc import Iterable
from dataclasses import dataclass

# Леммы подбирались для очевидных сигналов, а не для исчерпывающей классификации.
DOMAIN_TERMS: dict[str, frozenset[str]] = {
    "информационные технологии": frozenset({"сервер", "алгоритм", "программа", "программный", "вычисление"}),
    "электроника": frozenset({"процессор", "микросхема", "транзистор", "микроконтроллер", "видеокарта"}),
    "строительство": frozenset({"фундамент", "бетон", "строительство", "строительный"}),
    "производство": frozenset({"станок", "производственный", "цех", "фрезерование"}),
    "медицина": frozenset({"пациент", "врач", "терапия", "клиника"}),
    "образование": frozenset({"ученик", "преподаватель", "образование", "обучение"}),
    "сельское хозяйство": frozenset({"урожай", "посев", "земледелие", "агроном"}),
    "логистика": frozenset({"склад", "доставка", "логистика", "грузоперевозка"}),
    "транспорт": frozenset({"автомобиль", "поезд", "транспорт", "локомотив"}),
    "энергетика": frozenset({"электростанция", "генератор", "электросеть", "турбина"}),
    "экология": frozenset({"выброс", "загрязнение", "экология", "утилизация"}),
    "химическая промышленность": frozenset({"реагент", "химический", "реактив", "катализатор"}),
    "пищевая промышленность": frozenset({"пищевой", "продовольственный", "пастеризация", "хлебопечение"}),
    "водоснабжение": frozenset({"водопровод", "водоочистка", "водоснабжение", "водоотведение"}),
    "финансы": frozenset({"кредит", "платёж", "инвестиция", "финансовый"}),
    "торговля": frozenset({"магазин", "покупатель", "торговля", "розница"}),
}


@dataclass(frozen=True)
class DomainCandidate:
    name: str
    matched_terms: tuple[str, ...]


def classify_domains(lemmas: Iterable[str], domain_terms: dict[str, frozenset[str]] | None = None) -> tuple[DomainCandidate, ...]:
    """Вернуть всех кандидатов по числу разных совпадений; ничьи не разрешать наугад."""
    terms = {lemma.casefold().replace("ё", "е") for lemma in lemmas}
    candidates = []
    for domain, keywords in (DOMAIN_TERMS if domain_terms is None else domain_terms).items():
        matched = tuple(sorted(keyword for keyword in keywords if keyword.replace("ё", "е") in terms))
        if matched:
            candidates.append(DomainCandidate(domain, matched))
    return tuple(sorted(candidates, key=lambda item: (-len(item.matched_terms), item.name)))

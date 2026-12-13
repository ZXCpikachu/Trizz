import pytest

from triz_dss.engine.domains import DOMAIN_TERMS, classify_domains
from triz_dss.engine.text import analyze


@pytest.mark.parametrize(("text", "domain"), [
    ("Нужно улучшить работу сервера", "информационные технологии"),
    ("Нужно снизить температуру процессора", "электроника"),
    ("Нужно укрепить фундамент здания", "строительство"),
    ("Необходимо снизить износ станка", "производство"),
    ("Нужно сократить ожидание пациента", "медицина"),
    ("Как улучшить обучение учеников", "образование"),
    ("Нужно увеличить объём урожая", "сельское хозяйство"),
    ("Нужно ускорить обработку на складе", "логистика"),
    ("Нужно уменьшить вес автомобиля", "транспорт"),
    ("Нужно повысить надёжность турбины", "энергетика"),
    ("Необходимо уменьшить загрязнение", "экология"),
    ("Нужно подобрать катализатор реакции", "химическая промышленность"),
    ("Нужно улучшить процесс пастеризации", "пищевая промышленность"),
    ("Нужно восстановить водопровод", "водоснабжение"),
    ("Нужно оценить стоимость кредита", "финансы"),
    ("Нужно ускорить обслуживание покупателя", "торговля"),
    ("Нужно снизить износ двигателя", "машиностроение"),
    ("Нужно повысить прибыль предприятия", "экономика"),
    ("Нужно улучшить регламент подразделения", "управление"),
    ("Нужно убрать пыль в квартире", "бытовые задачи"),
    ("Нужен универсальный подход к задаче", "общая предметная область"),
])
def test_domain_from_morphological_forms(text, domain):
    assert analyze(text).facts.get("domain") == domain


def test_ambiguous_domains_are_not_resolved_by_sort_order():
    session = analyze("Улучшить работу сервера в клинике")
    assert "domain" not in session.facts
    assert {candidate.name for candidate in session.facts["domain_candidates"]} == {
        "информационные технологии", "медицина",
    }


def test_repetition_does_not_inflate_evidence():
    candidates = classify_domains(["сервер", "сервер", "врач"])
    assert len(DOMAIN_TERMS) == 21
    assert {"машиностроение", "экономика", "управление", "бытовые задачи",
            "общая предметная область"} <= set(DOMAIN_TERMS)
    assert len(candidates[0].matched_terms) == len(candidates[1].matched_terms) == 1


def test_several_domains_are_preserved_without_guessing():
    session = analyze("Улучшить работу сервера и станка")
    assert "domain" not in session.facts
    assert {item.name for item in session.facts["domain_candidates"]} == {
        "информационные технологии", "производство",
    }
    assert all(item.score > 0 for item in session.facts["domain_candidates"])


def test_fuzzy_matching_uses_configurable_threshold():
    session = analyze("Нужно улучшить сервре", fuzzy_threshold=0.8)
    assert session.facts.get("domain") == "информационные технологии"
    assert session.facts["domain_candidates"][0].method == "нечёткое совпадение"
    assert "domain" not in analyze("Нужно улучшить сервре",
                                   fuzzy_threshold=0.95).facts


def test_synonym_domain_terms_are_evidence():
    from triz_dss.engine.domains import classify_domains

    candidates = classify_domains([], {"информационные технологии": frozenset({"сервер"})},
                                  text="Нужно ускорить хост")
    assert candidates and candidates[0].method == "синоним"
    assert candidates[0].score > 0


def test_negated_domain_terms_are_not_evidence():
    for text in ("Повысить производительность без сервера",
                 "Сервер не нужен",
                 "Не использовать сервер"):
        assert "domain" not in analyze(text).facts
    assert analyze("Не только сервер").facts.get("domain") == "информационные технологии"
    assert analyze("Не повышать температуру процессора").facts.get("domain") == "электроника"

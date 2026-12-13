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
    assert len(DOMAIN_TERMS) == 16
    assert len(candidates[0].matched_terms) == len(candidates[1].matched_terms) == 1


def test_negated_domain_terms_are_not_evidence():
    for text in ("Повысить производительность без сервера",
                 "Сервер не нужен",
                 "Не использовать сервер"):
        assert "domain" not in analyze(text).facts
    assert analyze("Не только сервер").facts.get("domain") == "информационные технологии"
    assert analyze("Не повышать температуру процессора").facts.get("domain") == "электроника"

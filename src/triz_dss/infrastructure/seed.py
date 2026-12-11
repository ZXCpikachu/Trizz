"""Начальный справочник названий из предоставленного ТЗ, без вымышленных знаний."""

from sqlalchemy.orm import Session

from triz_dss.infrastructure.models import (
    KnowledgeSource,
    MatrixCell,
    MatrixPrinciple,
    Parameter,
    Principle,
)

AGREED_MATRIX_SOURCE = "Совпадающие ячейки двух транскрипций классической матрицы"

PRINCIPLES = (
    "Дробление", "Вынесение", "Местное качество", "Асимметрия", "Объединение",
    "Универсальность", "Матрёшка", "Антивес", "Предварительное антидействие",
    "Предварительное действие", "Заранее подложенная подушка", "Эквипотенциальность",
    "Наоборот", "Сфероидальность", "Динамичность", "Частичное или избыточное действие",
    "Переход в другое измерение", "Использование механических колебаний", "Периодическое действие",
    "Непрерывность полезного действия", "Проскок", "Обратить вред в пользу", "Обратная связь",
    "Посредник", "Самообслуживание", "Копирование", "Дешёвая недолговечность взамен дорогой долговечности",
    "Замена механической схемы", "Использование пневмо- и гидроконструкций", "Гибкие оболочки и тонкие плёнки",
    "Применение пористых материалов", "Изменение окраски", "Однородность", "Отброс и регенерация частей",
    "Изменение физико-химических параметров объекта", "Применение фазовых переходов",
    "Применение теплового расширения", "Применение сильных окислителей", "Применение инертной среды",
    "Применение композиционных материалов",
)

# Перевод названий параметров; нумерация сверена с источниками, указанными ниже.
PARAMETERS = (
    "Масса движущегося объекта", "Масса неподвижного объекта",
    "Длина движущегося объекта", "Длина неподвижного объекта",
    "Площадь движущегося объекта", "Площадь неподвижного объекта",
    "Объём движущегося объекта", "Объём неподвижного объекта", "Скорость", "Сила",
    "Напряжение или давление", "Форма", "Стабильность состава объекта", "Прочность",
    "Время действия движущегося объекта", "Время действия неподвижного объекта", "Температура",
    "Интенсивность освещения", "Энергия, затрачиваемая движущимся объектом",
    "Энергия, затрачиваемая неподвижным объектом", "Мощность", "Потери энергии",
    "Потери вещества", "Потери информации", "Потери времени", "Количество вещества",
    "Надёжность", "Точность измерения", "Точность изготовления",
    "Вредные факторы, действующие на объект", "Вредные побочные эффекты объекта",
    "Технологичность изготовления", "Удобство эксплуатации", "Ремонтопригодность",
    "Адаптивность", "Сложность устройства", "Сложность обнаружения и измерения",
    "Степень автоматизации", "Производительность",
)


def seed_principles(session: Session) -> None:
    """Повторная инициализация не меняет существующие пользовательские записи."""
    source = session.query(KnowledgeSource).filter_by(title="Техническое задание TRIZ DSS, § 10.1").one_or_none()
    if source is None:
        source = KnowledgeSource(title="Техническое задание TRIZ DSS, § 10.1", reference="docs/SPECIFICATION.md")
        session.add(source)
        session.flush()
    for number, name in enumerate(PRINCIPLES, 1):
        if session.get(Principle, number) is None:
            session.add(Principle(id=number, name=name, source_id=source.id))
    session.flush()


def seed_parameters(session: Session) -> None:
    """Добавить отсутствующие параметры, не перезаписывая имеющиеся записи."""
    title = "39 параметров TRIZ: METU и Sensors 2024"
    source = session.query(KnowledgeSource).filter_by(title=title).one_or_none()
    if source is None:
        source = KnowledgeSource(
            title=title,
            reference="https://ocw.metu.edu.tr/file.php/62/home/lecture/triz/39_engineering_parameters.htm"
                      " ; https://pmc.ncbi.nlm.nih.gov/articles/PMC10893438/",
        )
        session.add(source)
        session.flush()
    for number, name in enumerate(PARAMETERS, 1):
        if session.get(Parameter, number) is None:
            session.add(Parameter(id=number, name=name, source_id=source.id))
    session.flush()


def seed_verified_matrix_cells(session: Session) -> None:
    """Пять ячеек сверены с увеличенным фрагментом таблицы NASA/GE.

    Остальные ячейки не предполагаются пустыми. Повторный запуск не меняет
    существующие записи, включая пользовательские исправления.
    """
    from sqlalchemy import select

    title = "NASA/GE TRIZ Overview 2014, матрица, стр. 14"
    source = session.scalar(select(KnowledgeSource).where(KnowledgeSource.title == title))
    if source is None:
        source = KnowledgeSource(
            title=title,
            reference="https://tdglobal.ksc.nasa.gov/servlet/sm.web.Fetch/TEERM%20MAYER%20GE-TRIZ_Overview%20NASA.pdf?did=907341&rhid=1000&type=released",
        )
        session.add(source)
        session.flush()
    cells = {3: (15, 8, 29, 34), 5: (29, 17, 38, 34), 7: (29, 2, 40, 28),
             9: (2, 8, 15, 38), 10: (8, 10, 18, 37)}
    for worsening, principles in cells.items():
        existing = session.scalar(select(MatrixCell.id).where(
            MatrixCell.improving_id == 1, MatrixCell.worsening_id == worsening))
        if existing is None:
            session.add(MatrixCell(improving_id=1, worsening_id=worsening, source_id=source.id,
                                   principles=[MatrixPrinciple(principle_id=p) for p in principles]))
    session.flush()


def seed_agreed_matrix_cells(
    session: Session, *, skip: frozenset[tuple[int, int]] = frozenset()
) -> None:
    """Загрузить совпавшие непустые ячейки двух транскрипций без замены данных.

    Отсутствие ячейки не означает подтверждённую пустоту. Сверка источников
    не заменяет полную проверку по оригинальному изданию матрицы.
    """
    _seed_matrix_resource(
        session, "matrix_agreed.json", 1185,
        AGREED_MATRIX_SOURCE,
        "https://github.com/Antropocosmist/triz-engineering-solver/blob/main/resources/contradiction_matrix.json"
        " ; https://github.com/sorunokoe/TRIZ-Skills/blob/main/matrix.md",
        skip=skip,
    )


def seed_corroborated_matrix_cells(session: Session) -> None:
    """Добавить недостающие ячейки, сверенные по опубликованным таблицам."""
    _seed_matrix_resource(
        session, "matrix_corroborated.json", 63,
        "Матрица ТРИЗ: сверка TRIZ Akademie, Каплана, Фонда Альтшуллера и ТПУ",
        "docs/MATRIX_SOURCES.md"
        " ; https://triz-akademie.de/downloads-von-der-triz-akademie/"
        " ; https://triz.help/content/TRIZ/Modules/400-TRIZ-References/TRIZ-related/Stan%20Kaplan-Intro-to-TRIZ.pdf#page=54"
        " ; https://www.altshuller.ru/triz/technique2.asp"
        " ; https://portal.tpu.ru/SHARED/s/SUHANOV/academic/TRIZ/table_0.pdf",
    )


def _seed_matrix_resource(
    session: Session, filename: str, expected_cells: int, title: str, reference: str,
    *, skip: frozenset[tuple[int, int]] = frozenset(),
) -> None:
    import json
    from importlib.resources import files

    from sqlalchemy import select

    resource = files("triz_dss.infrastructure").joinpath("data", filename)
    raw = json.loads(resource.read_text(encoding="utf-8"))
    if not isinstance(raw, dict) or len(raw) != expected_cells:
        raise ValueError(f"Повреждён файл {filename}: ожидается {expected_cells} записей")
    parsed: list[tuple[int, int, list[int]]] = []
    for key, values in raw.items():
        try:
            parts = key.split(",")
            if len(parts) != 2:
                raise ValueError
            row, col = (int(value) for value in parts)
            if key != f"{row},{col}" or not (1 <= row <= 39 and 1 <= col <= 39 and row != col):
                raise ValueError
            if (not isinstance(values, list) or not values
                    or any(type(value) is not int or not 1 <= value <= 40 for value in values)
                    ):
                raise ValueError
        except (AttributeError, TypeError, ValueError) as exc:
            raise ValueError(f"Некорректная ячейка матрицы: {key}") from exc
        parsed.append((row, col, list(dict.fromkeys(values))))

    source = session.scalar(select(KnowledgeSource).where(KnowledgeSource.title == title))
    if source is None:
        source = KnowledgeSource(title=title, reference=reference)
        session.add(source)
        session.flush()
    existing = set(session.execute(select(MatrixCell.improving_id, MatrixCell.worsening_id)).all())
    for row, col, principles in parsed:
        if (row, col) not in existing and (row, col) not in skip:
            session.add(MatrixCell(improving_id=row, worsening_id=col, source_id=source.id,
                                   principles=[MatrixPrinciple(principle_id=p) for p in principles]))
    session.flush()

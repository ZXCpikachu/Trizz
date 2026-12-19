"""Хранение начальных авторских гипотез и загрузка их в предметное ядро."""

import hashlib
import json
from importlib.resources import files
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from triz_dss.domain.models import Rule
from triz_dss.engine.synthesis import Template
from triz_dss.engine.workflow import RULES, TEMPLATES
from triz_dss.infrastructure.models import Principle, ProductionRule, SolutionTemplate

PROVENANCE = "Авторская экспертная гипотеза; требует проверки"


# Авторские гипотезы требуют подтверждения условий пользователем.
FIELD_CASES = (
    ("AIR_LEAK", "производство", "пневмосеть",
     "Нужно снизить расход сжатого воздуха и можно измерить расход по ветвям при сопоставимой нагрузке?", 1,
     "Локализовать потери сжатого воздуха по ветвям",
     ("Сопоставить расход и режимы потребителей по ветвям. Проверить причины остаточного расхода. "
     "Для подтверждённых утечек запланировать ремонт и повторить измерения на единицу продукции."),
     "Штатные продувки и изменение загрузки можно ошибочно принять за утечки."),
    ("BOILER_HEAT", "энергетика", "котельная",
     "Есть ли одновременная потребность в подогреве воды и подтверждённый запас тепла дымовых газов?", 22,
     "Оценить экономайзер для подогрева воды теплом дымовых газов",
     ("Составить тепловой баланс по режимам котельной. Сравнить расход топлива на одинаковую "
     "полезную тепловую нагрузку с учётом вспомогательной энергии."),
     "Нужна проектная проверка коррозии, отвода конденсата и влияния на тягу."),
    ("PALLET_DENSITY", "логистика", "склад",
     "Есть ли партии однотипных паллет, для которых допустим доступ по каналам без прямого доступа к каждой паллете?", 5,
     "Сравнить канальное хранение паллет с обычными стеллажами",
     ("Смоделировать хранение по партиям при той же площади и высоте. Сравнить доступные "
     "паллетоместа, время отбора и соблюдение порядка выдачи."),
     "Проверить нагрузки, проходы и требования пожарной безопасности. Разнородные партии снижают заполнение."),
)


EXTRA = (
    ("MFG_BATCH", "производство", "станок",
     "Можно ли объединить однотипные заготовки в одну партию без нарушения срока?",
     5, "Объединение обработки заготовок",
     "Исследовать обработку однотипных заготовок партиями и измерить время переналадки.",
     "Партии могут увеличить незавершённое производство и задержать отдельные заказы."),
    ("ENERGY_HEAT", "энергетика", "теплообменник",
     "Есть ли доступный поток сбросного тепла, пригодный для предварительного подогрева?",
     10, "Предварительный подогрев потоком сбросного тепла",
     "Проверить передачу доступного сбросного тепла входящему потоку до основного нагрева.",
     "Требуются проверка загрязнения, безопасности и затрат на оборудование."),
    ("LOG_ROUTE", "транспорт", "маршрут",
     "Можно ли объединить совместимые доставки на одном маршруте без нарушения сроков?",
     5, "Объединение совместимых доставок",
     "Рассмотреть совместное планирование совместимых доставок и сравнить пробег и сроки.",
     "Объединение может увеличить задержки и требует проверки совместимости грузов."),
    ("BUILD_INSULATION", "строительство", "ограждение",
     "Допустимо ли улучшить теплоизоляцию ограждения без изменения его несущей части?",
     3, "Локальное усиление теплоизоляции",
     "Исследовать дополнительную изоляцию выявленных участков теплопотерь ограждения.",
     "Проверить влажностный режим, пожарные требования и совместимость материалов."),
    ("FARM_IRRIGATION", "сельское хозяйство", "полив",
     "Можно ли подавать воду к корням растений раздельно по участкам?",
     1, "Раздельная подача воды по участкам",
     "Рассмотреть разбиение полива на зоны с учётом потребностей растений и измерить расход воды.",
     "Нужны проверка равномерности полива и обслуживание системы."),
    ("WAREHOUSE_SLOT", "логистика", "склад",
     "Можно ли разместить наиболее часто отбираемые товары ближе к зоне комплектации?",
     3, "Размещение товаров по частоте отбора",
     "Изучить размещение часто отбираемых товаров рядом с зоной комплектации и измерить пути перемещения.",
     "Проверить совместимость хранения, доступность и изменения ассортимента."),
    ("WATER_LEAK", "водоснабжение", "водопровод",
     "Можно ли измерять расход воды отдельно на участках сети для поиска утечек?",
     1, "Разделение сети на измеряемые участки",
     "Исследовать поучастный учёт расхода и сравнить входящий и потребляемый объёмы воды.",
     "Проверить точность приборов и влияние работ по их установке на подачу воды."),
    ("ECO_SORT", "экология", "отходы",
     "Можно ли безопасно отделить перерабатываемую фракцию отходов до смешивания?",
     2, "Отделение перерабатываемой фракции",
     "Рассмотреть раздельный сбор подходящей фракции до её смешивания с остальными отходами.",
     "Проверить состав отходов, требования безопасности и доступность переработки."),
    ("EDU_FEEDBACK", "образование", "обучение",
     "Можно ли регулярно получать обратную связь об усвоении материала без раскрытия личных данных?",
     23, "Обратная связь по усвоению материала",
     "Испробовать короткую проверку понимания и корректировать последующие объяснения по её результатам.",
     "Нужно избегать перегрузки учащихся и учитывать конфиденциальность результатов."),

    ("CHEM_FEED", "химическая промышленность", "реактор",
     "Допустимо ли дозировать реагент порциями при подтверждённом режиме процесса?",
     19, "Порционная подача реагента",
     "Исследовать порционную подачу реагента и контролировать температуру и состав реакционной смеси.",
     "Режим требует проверки кинетики, тепловыделения и технологической безопасности."),
    ("FOOD_SENSOR", "пищевая промышленность", "пастеризация",
     "Доступно ли измерение температуры продукта во время пастеризации?",
     23, "Обратная связь по температуре продукта",
     "Рассмотреть контроль температуры продукта и корректировку процесса по измерениям.",
     "Проверить точность измерений, время выдержки и соблюдение требований безопасности продукции."),
    ("RETAIL_LAYOUT", "торговля", "магазин",
     "Можно ли разместить взаимодополняющие товары рядом с учётом доступности проходов?",
     5, "Совместное размещение дополняющих товаров",
     "Проверить совместное размещение взаимодополняющих товаров и сравнить результаты наблюдения.",
     "Проверить доступность, вместимость и влияние на другие товары."),
    ("FINANCE_CHECK", "финансы", "платёж",
     "Можно ли проверить реквизиты платежа до его подтверждения пользователем?",
     10, "Предварительная проверка реквизитов",
     "Исследовать проверку полноты и формата реквизитов до подтверждения платежа.",
     "Проверка формата не гарантирует правильность получателя или отсутствие мошенничества."),
    ("MED_ADMIN", "медицина", "запись",
     "Можно ли предложить пациенту освободившееся время при его согласии на уведомление?",
     15, "Гибкое использование освободившихся окон записи",
     "Рассмотреть предложение освободившихся окон ожидающим пациентам с учётом их согласия.",
     "Нужны защита персональных данных и проверка доступности специалиста."),

)


COOLING_GOALS = [
    "улучшить охлаждение процессора", "улучшить охлаждение",
    "снизить температуру процессора", "уменьшить нагрев процессора",
    "улучшить отвод тепла от процессора", "снизить нагрев процессора",
]
COOLING = (
    ("CPU_AREA", "электроника", "процессор",
     "Можно ли увеличить площадь радиатора в пределах свободного места в корпусе?",
     17, "Увеличение площади теплообмена",
     ("Сравнить текущий радиатор с более высоким пакетом рёбер при одинаковой нагрузке "
     "и частоте вращения вентилятора. Проверить температуру и шум в одинаковых условиях."),
     "Слишком плотные рёбра могут затруднить поток воздуха. Проверить зазоры и крепления."),
    ("CPU_FLOW", "электроника", "процессор",
     "Можно ли отделить приток холодного воздуха от нагретого потока на выходе?",
     2, "Разделение воздушных потоков",
     ("Проверить, возвращается ли нагретый воздух на вход кулера. Сравнить вариант "
     "с направляющей перегородкой и исходный корпус при той же нагрузке и оборотах. "
     "Сопоставить температуру процессора и уровень шума."),
     "Перегородка может вызвать свист или ухудшить охлаждение других компонентов."),
)


SEEDED_RULE_IDS = frozenset(
    {rule.id for rule in RULES} | {item[0] for item in EXTRA + COOLING}
)
SEEDED_TEMPLATE_IDS = frozenset(
    {template.id for template in TEMPLATES}
    | {f"hypothesis_{item[0]}" for item in EXTRA + COOLING}
)


# Редакционные уточнения хранятся отдельно от исходной книги.
WORKBOOK_METRICS = {
    "R-004": "Задержка полной поставки и срок получения первой части",
    "R-005": "Время до освоения заданной доли тем при одинаковом пороге знаний",
    "R-006": "Загрузка процессора и памяти приложения при одинаковом потоке запросов",
    "R-009": "Прирост перепада давления при одинаковом расходе за одинаковый период",
    "R-010": "Средняя и максимальная длина очереди при одинаковом потоке заявок",
    "R-015": "Разброс степени готовности изделий в одной партии",
    "R-020": "Число размещённых единиц одинакового размера",
    "R-022": "Служебный трафик и число сетевых вызовов на операцию",
    "R-036": "Пиковая и средняя нагрузка на привод за одинаковый цикл подъёма",
    "R-043": "Длина очереди и доля отклонённых запросов при одинаковом всплеске",
    "R-048": "Время от поступления образца до начала обработки",
    "R-053": "Время сохранения требуемых функций управления при отключении питания",
    "R-054": "Пиковое давление и число повреждений за сопоставимый период",
    "R-055": "Объём перелива и размер ущерба при сопоставимых событиях",
    "R-057": "Число ручных перемещений и их суммарная длина на партию",
    "R-059": "Разность потенциалов между заданными точками и результат проверки защиты",
    "R-065": "Время смены образца до готовности к следующему испытанию",
    "R-071": "Время смены детали с учётом настройки и фиксации",
    "R-073": "Отклонения температуры и влажности от заданных диапазонов",
    "R-077": "Время ответа P95 при заданной минимальной полноте поиска",
    "R-078": "Полное время измерения при заданной точности и охвате",
    "R-083": "Полезная площадь выращивания на единицу площади пола",
    "R-090": "Доля обнаруженных дефектов при ограничении ложных срабатываний",
    "R-098": "Длина холостого хода конвейера на единицу груза",
    "R-099": "Минимальная тепловая мощность и длительность перерыва при переключении",
    "R-103": "Время пребывания в заданном температурном диапазоне",
    "R-106": "Расход внешнего тепла при сопоставимых погоде, воздухообмене и температуре помещений",
    "R-107": "Масса отходов на единицу годной продукции",
    "R-111": "Отклонение размеров от номинала и разброс размеров",
    "R-114": "Доля времени перегрузки и P95 задержки при одинаковом потоке запросов",
    "R-115": "Расход тепла сверх расчётной потребности при сопоставимой погоде",
    "R-118": "Время механизированного перемещения одинаковой партии",
    "R-120": "Число конфликтов форматов на тысячу обменов",
    "R-127": "Число инцидентов и затронутых записей при тестовой миграции",
    "R-128": "Число всех выездов на один проект",
    "R-129": "Частота и тяжесть ошибок на одинаковых контрольных заданиях",
    "R-130": "Время визуального контроля при ограничении доли пропущенных дефектов",
    "R-133": "Полная стоимость изготовления и подготовки оснастки на заказ",
    "R-136": "Износ за одинаковое число рабочих циклов",
    "R-139": "Число контактов измерителя с продуктом при допустимой ошибке уровня",
    "R-142": "Подъёмное усилие при одинаковых условиях работы",
    "R-143": "Масса наполнителя на упаковку при одинаковой защите груза",
    "R-148": "Время и число операций изоляции образца при требуемой герметичности",
    "R-150": "Теплопотери за одинаковое время при сопоставимом перепаде температур",
    "R-151": "Концентрация взвешенных частиц до и после очистки",
    "R-159": "Доля верно распознанных границ при одинаковом освещении",
    "R-160": "Время обнаружения изменения при заданной чувствительности",
    "R-162": "Трудоёмкость переработки единицы тары и доля пригодного материала",
    "R-163": "Разность деформаций сопряжённых частей и частота трещин",
    "R-167": "Общая занятость диска и объём временных файлов",
    "R-170": "Стоимость обслуживания за одинаковый период с учётом диагностики, работ, замен и простоя при сопоставимой доступной ёмкости",
    "R-171": "Перепад давления при одинаковом расходе и длине участка",
    "R-172": "Предельная деформация без дефектов при одинаковых условиях формования",
    "R-174": "Расход удобрений сверх потребности на единицу продукции при сопоставимом качестве",
    "R-178": "Изменение структуры продукта при одинаковой конечной влажности",
    "R-180": "Доля энергии на охлаждение, перенесённая за пределы пикового периода",
    "R-182": "Число действий и время настройки при допустимом отклонении температуры",
    "R-183": "Потребление электроэнергии измерителем и погрешность температуры",
    "R-185": "Время и число операций обнаружения при допустимой ошибке порога",
    "R-191": "Степень окисления шва и доля связанных с ним дефектов",
    "R-192": "Степень окисления за одинаковый срок хранения",
    "R-196": "Масса на единицу площади и жёсткость при одинаковой схеме нагружения",
    "R-198": "Коэффициент трения и допустимая нагрузка при одинаковых условиях работы",
    "R-199": "Тепловое сопротивление и соответствие требованиям электрической изоляции изделия",
    "R-200": "Несущая способность столешницы и стойкость её поверхности",
}


def _refresh_metric(template: SolutionTemplate, original: str, revised: str) -> None:
    # Не менять даже частично отредактированную пользователем рекомендацию.
    if template.recommendation == original and revised != original:
        template.recommendation = revised


def seed_expert_knowledge(session: Session) -> None:
    """Вставить отсутствующие записи, не перезаписывая пользовательские изменения."""
    for rule in RULES:
        if session.get(ProductionRule, rule.id) is None:
            session.add(ProductionRule(id=rule.id, conditions=rule.conditions,
                                       conclusion=rule.conclusion, priority=rule.priority,
                                       enabled=rule.enabled, provenance=PROVENANCE))
    session.flush()
    for template in TEMPLATES:
        if session.get(SolutionTemplate, template.id) is None:
            session.add(SolutionTemplate(id=template.id, title=template.title,
                                         principle_id=template.principle, rule_id=template.rule_id,
                                         recommendation=template.recommendation, risks=template.risks,
                                         enabled=True, provenance=PROVENANCE))

    for rule_id, domain, obj, question, principle, title, recommendation, risks in EXTRA + COOLING + FIELD_CASES:
        goal_checks = ([{"fact": "goal", "operator": "in", "value": COOLING_GOALS}]
                       if rule_id.startswith("CPU_") else [])
        fact = f"custom_rule_{rule_id}"
        if session.get(ProductionRule, rule_id) is None:
            session.add(ProductionRule(
                id=rule_id,
                conditions={"all": [
                    {"fact": "domain", "operator": "equals", "value": domain},
                    {"fact": "object", "operator": "equals", "value": obj},
                    *goal_checks,
                    {"fact": fact, "operator": "equals", "value": True},
                ]},
                conclusion={f"matched_{rule_id}": True}, priority=0,
                enabled=True, provenance=PROVENANCE, question=question,
            ))
        session.flush()
        template_id = f"hypothesis_{rule_id}"
        if session.get(SolutionTemplate, template_id) is None:
            session.add(SolutionTemplate(
                id=template_id, title=title, principle_id=principle, rule_id=rule_id,
                recommendation=recommendation, risks=risks, enabled=True, provenance=PROVENANCE,
            ))

    session.flush()
    data = files("triz_dss.infrastructure").joinpath("data")
    resource = data.joinpath("workbook_knowledge.json")
    records = json.loads(resource.read_text(encoding="utf-8"))["rules"]
    alternatives = json.loads(data.joinpath("alternatives.json").read_text(encoding="utf-8"))
    for entry in records:
        rule_id = "WB_" + entry["id"]
        fact = f"custom_rule_{rule_id}"
        scenario = f"workbook_{entry['scenario_fact']}"
        if session.get(ProductionRule, rule_id) is None:
            session.add(ProductionRule(
                id=rule_id, conditions={"all": [
                    {"fact": "domain", "operator": "equals", "value": entry["domain"]},
                    {"fact": scenario, "operator": "equals", "value": True},
                    {"fact": fact, "operator": "equals", "value": True},
                ]}, conclusion={f"matched_{rule_id}": True}, priority=0, enabled=True,
                provenance="Данные пользователя TRIZ-KB 1.0; авторская гипотеза; требует проверки",
                question=entry["question"],
            ))
        session.flush()
        template_id = "WB_" + entry["id"].replace("R-", "S-")
        original = "\n".join(filter(None, [
            entry["idea"], "Обоснование: " + entry["rationale"],
            "Ожидаемое преимущество: " + entry["benefit"],
            "Этапы: " + entry["steps"], "Показатель: " + entry["metric"],
            "Критерий: " + entry["criterion"],
        ]))
        metric = WORKBOOK_METRICS.get(entry["id"], entry["metric"])
        details = original.replace("«" + entry["metric"] + "»", "«" + metric + "»").replace(
            "\nПоказатель: " + entry["metric"], "\nПоказатель: " + metric
        )
        stored = session.get(SolutionTemplate, template_id)
        if stored is None:
            session.add(SolutionTemplate(
                id=template_id, title=entry["idea"], principle_id=entry["principle"],
                rule_id=rule_id, recommendation=details, risks=entry["risks"], enabled=True,
                provenance="Данные пользователя TRIZ-KB 1.0; авторская гипотеза; требует проверки",
            ))
        else:
            _refresh_metric(stored, original, details)
        alternative = alternatives.get(entry["id"])
        variant_id = template_id + "_ALT"
        if not alternative:
            continue
        variant_rule = rule_id
        if condition := alternative.get("condition"):
            variant_rule = rule_id + "_ALT"
            if session.get(ProductionRule, variant_rule) is None:
                session.add(ProductionRule(
                    id=variant_rule, conditions={"all": [
                        {"fact": f"matched_{rule_id}", "operator": "equals", "value": True},
                        {"fact": f"custom_rule_{variant_rule}", "operator": "equals", "value": True},
                    ]}, conclusion={f"matched_{variant_rule}": True}, priority=0, enabled=True,
                    question=f"Для варианта «{alternative['title']}» подтверждается условие «{condition.rstrip('.')}»?",
                    provenance=PROVENANCE,
                ))
                session.flush()
        previous = "Обоснование: " + alternative["rationale"] + "\nПроверка: " + alternative["check"]
        revised = previous + "\nПоказатель: " + metric + "\nКритерий: " + entry["criterion"]
        stored = session.get(SolutionTemplate, variant_id)
        if (stored is not None and entry["id"] in {"R-081", "R-106"}
                and stored.rule_id == rule_id and stored.provenance == PROVENANCE
                and stored.title == alternative["title"] and stored.recommendation in (previous, revised)):
            stored.rule_id = variant_rule
        if stored is None:
            session.add(SolutionTemplate(
                id=variant_id, title=alternative["title"], principle_id=entry["principle"],
                rule_id=variant_rule, enabled=True, provenance=PROVENANCE,
                recommendation=revised, risks=alternative["risks"],
            ))
        else:
            _refresh_metric(stored, previous, revised)
    session.flush()


def load_expert_knowledge(session: Session) -> tuple[tuple[Rule, ...], tuple[Template, ...]]:
    stored_rules = session.scalars(select(ProductionRule).order_by(ProductionRule.id)).all()
    stored_templates = session.scalars(select(SolutionTemplate).join(
        Principle, SolutionTemplate.principle_id == Principle.id).where(
        SolutionTemplate.enabled.is_(True), Principle.enabled.is_(True)).order_by(SolutionTemplate.id)).all()
    rules = tuple(Rule(id=item.id, conditions=item.conditions, conclusion=item.conclusion,
                       priority=item.priority, enabled=item.enabled) for item in stored_rules)
    flows = {rule.id: rule.flow or {} for rule in stored_rules}
    generic = {p.id: (p.name, p.description) for p in session.scalars(select(Principle))}

    resource = files("triz_dss.infrastructure").joinpath("data", "draft_scores.json")
    drafts = {row["template_id"]: row for row in json.loads(resource.read_text(encoding="utf-8"))}

    def settings(item: SolutionTemplate) -> dict[str, Any]:
        options = (item.evaluation or {}).get("generation", {})
        default = next((t for t in TEMPLATES if t.id == item.id and t.rule_id == item.rule_id
                        and t.principle == item.principle_id and t.title == item.title
                        and t.recommendation == item.recommendation and t.risks == item.risks), None)
        # Reviewed equivalence between the legacy workbook and Part 01.
        # Do not silently group a new action after a user changes the title.
        shelving = (item.id, item.title) in {
            ("WB_S-081", "Применить многоярусные стеллажи по проекту"),
            ("XL_TPL000098", "Использовать вертикальный резерв с подходящими стеллажными секциями"),
        }
        draft = drafts.get(item.id)
        if draft:
            # Правки пользователя могут изменить смысл решения при том же идентификаторе.
            content = [item.rule_id, item.principle_id, item.title, item.recommendation, item.risks]
            if hashlib.sha256(json.dumps(content).encode()).hexdigest() != draft["template_sha256"]:
                draft = None
        return {"generic_texts": generic[item.principle_id], "draft": draft or {},
                "action_group": options.get("action_group", "warehouse.vertical-storage" if shelving else ""),
                "domain": options.get("domain", ""), "required": tuple(options.get("required", [])),
                "blocked_by": options.get("blocked_by", ""), "partners": tuple(options.get("partners", default.partners if default else ()))}

    templates = tuple(Template(id=item.id, title=item.title, principle=item.principle_id,
                               rule_id=item.rule_id, recommendation=item.recommendation,
                               risks=item.risks, flow=flows.get(item.rule_id, {}),
                               expert=(item.evaluation or {}).get("scores", {}),
                               details=(item.evaluation or {}).get("details", {}), **settings(item))
                      for item in stored_templates)
    return rules, templates

"""Встроенный каталог эффектов. Только чтение, без обращения к пользовательской БД."""

from importlib.resources import files
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, HttpUrl, model_validator

ACTIONS = {
    "absorb": "Поглотить", "change-phase": "Изменить фазу", "compress": "Сжать",
    "concentrate": "Концентрировать", "cool": "Охладить", "deform": "Деформировать",
    "destroy": "Разрушить", "detect": "Обнаружить", "dilute": "Разбавить",
    "disassemble": "Разобрать", "expand": "Расширить", "heat": "Нагреть",
    "hold": "Удержать", "join": "Соединить", "keep-temp": "Поддержать температуру",
    "measure": "Измерить", "mix": "Перемешать", "move": "Переместить",
    "orient": "Ориентировать", "preserve": "Сохранить", "produce": "Получить",
    "remove": "Удалить", "rotate": "Вращать", "separate": "Разделить",
    "stabilise": "Стабилизировать", "stop": "Остановить", "vibrate": "Вызвать колебания",
}
OBJECTS = {
    "gas": "Газ", "liquid": "Жидкость", "particles": "Частицы", "solid": "Твёрдое тело",
}
DOMAINS = {
    "physics": "Физика", "process-engineering": "Процессы и аппараты",
    "chemistry": "Химия", "rheology": "Реология", "geometry": "Геометрия",
    "materials-science": "Материаловедение", "": "Область не указана",
}


class Original(BaseModel):
    name: str = Field(min_length=1)
    description: str = Field(min_length=1)
    example: str
    conditions: str
    limits: str
    sideEffects: str


class Effect(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, str_min_length=1, extra="forbid")

    id: str
    name: str
    goal: str
    summary: str
    question: str
    domain: str = Field(min_length=0)
    functions: tuple[str, ...] = Field(min_length=1)
    sources: tuple[HttpUrl, ...] = Field(min_length=1)
    status: Literal["reviewed"]
    original: Original

    @model_validator(mode="after")
    def check_tags(self) -> "Effect":
        if self.domain not in DOMAINS or any(url.scheme != "https" for url in self.sources):
            raise ValueError(f"Недопустимая область или источник: {self.id}")
        for tag in self.functions:
            action, _, target = tag.partition("|")
            if action not in ACTIONS or target not in OBJECTS:
                raise ValueError(f"Неизвестная функция: {tag}")
        return self

    def matches(self, query: str, action: str = "", target: str = "") -> bool:
        # Оба фильтра должны совпасть в одной исходной паре.
        pairs = [tag.split("|") for tag in self.functions]
        if not any((not action or a == action) and (not target or b == target) for a, b in pairs):
            return False
        labels = [f"{ACTIONS[a]} {OBJECTS[b]}" for a, b in pairs]
        text = " ".join((self.name, self.goal, self.summary, self.question, self.id,
                         self.original.name, DOMAINS[self.domain], *labels))
        normalized = text.casefold().replace("ё", "е")
        return all(word in normalized for word in query.casefold().replace("ё", "е").split())


class Catalog(BaseModel):
    version: Literal["2026.12.2"]
    cards: tuple[Effect, ...] = Field(min_length=61, max_length=61)

    @model_validator(mode="after")
    def unique_ids(self) -> "Catalog":
        if len({card.id for card in self.cards}) != len(self.cards):
            raise ValueError("Повтор идентификатора эффекта")
        return self


def load_catalog() -> Catalog:
    resource = files("triz_dss.infrastructure").joinpath("data", "effects.json")
    return Catalog.model_validate_json(resource.read_bytes())

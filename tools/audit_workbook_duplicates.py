"""Лексический аудит похожих гипотез; сходство не доказывает тождество правил."""

import json
import re
from collections import defaultdict
from importlib.resources import files

from rapidfuzz.fuzz import token_set_ratio

from triz_dss.engine.workflow import TEMPLATES
from triz_dss.infrastructure.expert_knowledge import EXTRA


def normalize(value: str) -> str:
    return re.sub(r"[^а-я0-9]+", " ", value.casefold().replace("ё", "е")).strip()


def main() -> None:
    resource = files("triz_dss.infrastructure").joinpath("data", "workbook_knowledge.json")
    entries = json.loads(resource.read_text(encoding="utf-8"))["rules"]
    groups: dict[tuple[str, int, str, str], list[str]] = defaultdict(list)
    for entry in entries:
        groups[(entry["domain"], entry["principle"], normalize(entry["idea"]),
                normalize(entry["question"]))].append(entry["id"])
    exact = [ids for ids in groups.values() if len(ids) > 1]
    print("Точные дубли внутри книги по области, приёму, идее и вопросу:", exact)
    old = [(item[0], item[1], item[4], item[6]) for item in EXTRA]
    old.extend((t.rule_id, "информационные технологии", t.principle, t.recommendation) for t in TEMPLATES)
    for rule_id, domain, principle, description in old:
        ranked = sorted(
            ((token_set_ratio(normalize(description), normalize(entry["idea"])), entry)
             for entry in entries if entry["domain"] == domain and entry["principle"] == principle),
            key=lambda item: (-item[0], item[1]["id"]),
        )
        if ranked:
            score, entry = ranked[0]
            print(f"{rule_id}: {entry['id']} ({score:.1f}), {entry['idea']}")


if __name__ == "__main__":
    main()

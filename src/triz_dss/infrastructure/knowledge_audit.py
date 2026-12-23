"""Аудит базы знаний, качества эффектов и независимого контрольного набора."""

from __future__ import annotations

import json
from collections import Counter
from importlib.resources import files
from pathlib import Path
from typing import Any

from triz_dss.engine import standards
from triz_dss.infrastructure import (
    engineering_functions,
    knowledge_catalog,
    knowledge_dedup,
    knowledge_pack,
    knowledge_quality,
    knowledge_sources,
)

EXPECTED_EVAL_DOMAINS = frozenset(
    {
        "механика", "гидравлика", "пневматика", "термодинамика", "электротехника",
        "электроника", "акустика", "оптика", "химия", "материаловедение",
        "метрология", "производство", "автоматизация",
    }
)
KNOWN_EVAL_TOOLS = frozenset(
    {
        "functional_search", "cause_effect_analysis", "contradiction_matrix",
        "physical_contradiction", "effects_guide", "su_field_analysis",
        "inventive_standards", "functional_trimming", "resource_ikr",
        "multi_criteria_ranking",
    }
)


class EvalSetError(ValueError):
    """Некорректный независимый контрольный набор."""


def load_independent_eval_tasks(path: Path | None = None) -> dict[str, Any]:
    if path is None:
        resource = files("triz_dss.infrastructure").joinpath(
            "data", "independent_eval_tasks.json"
        )
        data = json.loads(resource.read_text(encoding="utf-8"))
    else:
        try:
            data = json.loads(Path(path).read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            raise EvalSetError(f"Не удалось прочитать контрольный набор: {exc}") from exc
    if not isinstance(data, dict) or not isinstance(data.get("tasks"), list):
        raise EvalSetError("Ожидался объект с массивом tasks")
    tasks = data["tasks"]
    seen: set[str] = set()
    for index, task in enumerate(tasks, start=1):
        where = f"tasks[{index}]"
        if not isinstance(task, dict):
            raise EvalSetError(f"{where}: задача должна быть объектом")
        task_id = str(task.get("id") or "")
        if not task_id or task_id in seen:
            raise EvalSetError(f"{where}: пустой или повторный id")
        seen.add(task_id)
        if str(task.get("domain") or "") not in EXPECTED_EVAL_DOMAINS:
            raise EvalSetError(f"{where}: неизвестная предметная область")
        if not str(task.get("task") or "").strip():
            raise EvalSetError(f"{where}: пустой текст задачи")
        constraints = task.get("constraints")
        if not isinstance(constraints, list) or not constraints:
            raise EvalSetError(f"{where}: нужны ограничения")
        for key in ("allowed_functions", "allowed_method_ids", "required_clarifications"):
            if not isinstance(task.get(key), list):
                raise EvalSetError(f"{where}: {key} должен быть списком")
        expected_tools = task.get("expected_tools")
        if expected_tools is not None and (
            not isinstance(expected_tools, list)
            or not expected_tools
            or any(str(item) not in KNOWN_EVAL_TOOLS for item in expected_tools)
        ):
            raise EvalSetError(f"{where}: expected_tools содержит неизвестный инструмент")
        if not task["allowed_method_ids"] and not expected_tools:
            raise EvalSetError(
                f"{where}: нужен хотя бы один допустимый метод или expected_tools"
            )
        forbidden = set(task.get("forbidden_method_ids") or [])
        if forbidden & set(task["allowed_method_ids"]):
            raise EvalSetError(f"{where}: метод не может быть одновременно разрешён и запрещён")
        status = str(task.get("expert_review_status") or "")
        if status not in {"pending_independent_expert", "independently_reviewed"}:
            raise EvalSetError(f"{where}: недопустимый статус экспертной проверки")
        if not isinstance(task.get("reference_sources"), list) or not task["reference_sources"]:
            raise EvalSetError(f"{where}: укажите источник эталонной постановки")
    if not EXPECTED_EVAL_DOMAINS <= {str(task["domain"]) for task in tasks}:
        raise EvalSetError("Контрольный набор должен покрывать все заявленные области")
    return data


def audit_eval_set(path: Path | None = None) -> dict[str, Any]:
    data = load_independent_eval_tasks(path)
    domains = Counter(str(task["domain"]) for task in data["tasks"])
    statuses = Counter(str(task["expert_review_status"]) for task in data["tasks"])
    task_types = Counter(str(task.get("task_type") or "unspecified") for task in data["tasks"])
    return {
        "version": data.get("version", ""),
        "tasks": len(data["tasks"]),
        "domains": dict(sorted(domains.items())),
        "statuses": dict(statuses),
        "task_types": dict(sorted(task_types.items())),
        "with_expected_tools": sum(1 for task in data["tasks"] if task.get("expected_tools")),
        "expert_verified": statuses.get("independently_reviewed", 0),
        "notice": data.get("notice", ""),
    }


def audit_knowledge(db_path: Path | None = None) -> dict[str, Any]:
    snapshot = knowledge_catalog.load_catalog_snapshot(db_path=db_path)
    cards = list(snapshot.cards)
    dedup_report = knowledge_dedup.find_duplicates(cards)
    kinds = Counter(str(card.get("kind")) for card in cards)
    statuses = Counter(str(card.get("status")) for card in cards)
    effect_cards = [card for card in cards if card.get("kind") == "effect"]
    reference_only_effects = [
        card for card in effect_cards if card.get("reference_only")
    ]
    effects_with_original_conditions = sum(
        1
        for card in effect_cards
        if str((card.get("record") or {}).get("original", {}).get("conditions", "")).strip()
        or (card.get("record") or {}).get("conditions")
    )
    function_coverage = __import__(
        "triz_dss.application.knowledge_search", fromlist=["search_function_coverage"]
    ).search_function_coverage(cards)
    packages = knowledge_pack.load_bundled_packages()
    pack_summary = [
        {
            "package_id": package.package_id,
            "version": package.version,
            "license": package.license,
            "entries": len(package.entries),
            "reference_only": sum(
                1 for entry in package.entries if entry.get("reference_only")
            ),
            "checksum": package.checksum,
            "kinds": dict(Counter(entry["kind"] for entry in package.entries)),
        }
        for package in packages
    ]
    try:
        archive = knowledge_sources.source_summary()
    except knowledge_sources.SourceArchiveError as exc:
        archive = {"ok": False, "error": str(exc), "sources_total": 0, "sources": []}
    try:
        standards_structure = standards.load_standards_structure().summary()
    except (OSError, ValueError) as exc:
        standards_structure = {"error": str(exc)}
    return {
        "snapshot": snapshot.stats(),
        "cards_by_kind": dict(sorted(kinds.items())),
        "cards_by_status": dict(sorted(statuses.items())),
        "effects_quality": {
            "effects": len(effect_cards),
            "reference_only_effects": len(reference_only_effects),
            "complete_effects": len(effect_cards) - len(reference_only_effects),
            "with_conditions_or_original_conditions": effects_with_original_conditions,
            "missing_conditions": len(effect_cards) - effects_with_original_conditions,
            "license_preserved": all(
                card.get("license") for card in effect_cards if card.get("id") not in {
                    entry["id"] for p in packages for entry in p.entries
                }
            ),
        },
        "function_coverage": function_coverage,
        "deduplication": {
            **dedup_report.summary(),
            "items": [finding.to_dict() for finding in dedup_report.findings[:100]],
            "truncated": len(dedup_report.findings) > 100,
        },
        "maturity": knowledge_quality.maturity_summary(cards),
        "standards_structure": standards_structure,
        "packages": pack_summary,
        "source_archive": archive,
        "independent_eval": audit_eval_set(),
        "builtin_files": {
            "workbook_rules": len(json.loads(knowledge_catalog.WORKBOOK_PATH.read_text(encoding="utf-8"))["rules"]),
            "licensed_effects": len(
                json.loads(knowledge_catalog.EFFECTS_PATH.read_text(encoding="utf-8"))["cards"]
            ),
            "effects_version": json.loads(
                knowledge_catalog.EFFECTS_PATH.read_text(encoding="utf-8")
            ).get("version", ""),
            "engineering_functions": len(engineering_functions.function_keys()),
        },
    }


def render_audit_markdown(audit: dict[str, Any]) -> str:
    dedup = audit["deduplication"]
    coverage = audit["function_coverage"]
    eval_info = audit["independent_eval"]
    lines = [
        "# Аудит базы знаний TRIZ DSS",
        "",
        f"- Карточек в актуальном снимке: {audit['snapshot']['cards_total']} ({audit['snapshot']['kinds']})",
        f"- Источник снимка: {audit['snapshot']['source']}; digest: {audit['snapshot']['digest'][:16]}...",
        f"- По типам: {audit['cards_by_kind']}",
        f"- По статусам: {audit['cards_by_status']}",
        f"- Лицензированный effects.json: {audit['builtin_files']['licensed_effects']} карточек, версия {audit['builtin_files']['effects_version']}",
        f"- Эффектов с условиями (включая исходные): {audit['effects_quality']['with_conditions_or_original_conditions']} из {audit['effects_quality']['effects']}",
        f"- Справочных эффектов reference_only: {audit['effects_quality']['reference_only_effects']}; полных карточек эффектов: {audit['effects_quality']['complete_effects']}",
        f"- Инженерных функций в таксономии: {audit['builtin_files']['engineering_functions']}; покрыто карточками: {len(coverage['covered'])}; не покрыто: {len(coverage['uncovered'])}",
        f"- Дедупликация: найдено {dedup['findings']} пар ({dedup['by_classification']}); ручной проверки требуют {dedup['manual_review']}",
        f"- Уровни зрелости знаний: {audit.get('maturity', {}).get('levels', {})}",
        (
            f"- Стандарты WUMM: узлов {audit.get('standards_structure', {}).get('nodes_total', '—')}; "
            f"самостоятельных стандартов {audit.get('standards_structure', {}).get('standalone_standards', '—')}; "
            f"классов/подразделов {audit.get('standards_structure', {}).get('class_and_section_nodes', '—')}"
        ),
        "",
        "## Пакеты знаний",
        "",
    ]
    for package in audit["packages"]:
        lines.append(
            f"- `{package['package_id']}` v{package['version']}: {package['entries']} записей "
            f"(reference_only {package.get('reference_only', 0)}) {package['kinds']}, "
            f"лицензия: {package['license']}"
        )
    archive = audit.get("source_archive", {})
    lines.extend(
        [
            "",
            "## Архив внешних источников",
            "",
            (
                f"- Записей источников: {archive.get('sources_total', 0)}; "
                f"файлов проверено: {archive.get('checked_files', 0)}; "
                f"SHA-256 манифеста: {'OK' if archive.get('ok') else 'ОШИБКА'}"
            ),
            (
                f"- Классы распространения: "
                f"{archive.get('license_policy', {}).get('counts', {})}"
            ),
        ]
    )
    lines.extend(
        [
            "",
            "## Независимый контрольный набор",
            "",
            f"- Задач: {eval_info['tasks']}; области: {eval_info['domains']}",
            f"- Экспертно подтверждено: {eval_info['expert_verified']}; статусы: {eval_info['statuses']}",
            f"- Примечание: {eval_info['notice']}",
            "",
            "## Ограничения аудита",
            "",
            ("- Автоматическая проверка не заменяет экспертную проверку применимости и не "
             "подтверждает лицензии внешних источников; для пакетов указаны заявленные лицензии и ссылки."),
        ]
    )
    return "\n".join(lines) + "\n"

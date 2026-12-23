"""Тесты единого слоя знаний, дедупликации, импорта и синхронизации каталога."""

from __future__ import annotations

import importlib.util
import json
import shutil
import sqlite3
import tempfile
from pathlib import Path
from types import ModuleType
from typing import Any

import pytest
from sqlalchemy.orm import Session

from triz_dss.application.knowledge_search import (
    fts5_available,
    search_function_coverage,
    search_knowledge,
)
from triz_dss.infrastructure import (
    engineering_functions,
    knowledge_catalog,
    knowledge_dedup,
    knowledge_pack,
    knowledge_sources,
)
from triz_dss.infrastructure.database import create_database_engine
from triz_dss.infrastructure.knowledge_audit import (
    EvalSetError,
    audit_eval_set,
    audit_knowledge,
    load_independent_eval_tasks,
)
from triz_dss.infrastructure.knowledge_import import (
    apply_package,
    knowledge_statistics,
    merge_db_entries,
    preview_package,
    restore_database,
    set_card_enabled,
)
from triz_dss.infrastructure.models import (
    ImportRun,
    KnowledgeAlias,
    KnowledgeEntry,
    KnowledgeHistory,
    KnowledgeOverride,
    KnowledgePackage,
    ProductionRule,
    SolutionTemplate,
)
from triz_dss.main import MainWindow, initialize_knowledge

ROOT = Path(__file__).resolve().parent.parent


def _engine(tmp_path: Path) -> Any:
    engine = create_database_engine(tmp_path / "knowledge.sqlite3")
    initialize_knowledge(engine)
    return engine


def _db_path(engine: Any) -> Path:
    return Path(engine.url.database)


def _package(
    *,
    package_id: str = "test-pack",
    version: str = "1.0.0",
    entry_id: str = "M-901",
    summary: str = "Преобразовать сигнал датчика в структурированное измерение.",
) -> dict[str, Any]:
    return {
        "format_version": 1,
        "package_id": package_id,
        "title": "Тестовый пакет измерений",
        "version": version,
        "license": "Test license (project original)",
        "source": "tests/test_knowledge_system.py",
        "entries": [
            {
                "id": entry_id,
                "kind": "method",
                "name": "Тестовый измерительный метод",
                "aliases": ["Test measurement method"],
                "domain": "метрология",
                "purpose": summary,
                "summary": summary,
                "functions": ["measure", "detect"],
                "conditions": ["Есть датчик с известной градуировкой."],
                "contraindications": ["Сильные электромагнитные помехи."],
                "steps": ["Подключить датчик.", "Снять и обработать сигнал."],
                "check": ["Сверить с эталонным прибором."],
                "sources": [
                    {
                        "title": "Test reference",
                        "url": "https://example.org/test-reference",
                        "license": "Test license",
                    }
                ],
                "status": "curated_public",
                "links": [{"to": "FX-001", "relation": "uses_effect"}],
            }
        ],
    }


def _load_dataset_module() -> ModuleType:
    spec = importlib.util.spec_from_file_location(
        "triz_dataset_knowledge_test", ROOT / "tools" / "triz_dataset.py"
    )
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_catalog_static_packs_and_db_overlay_reflect_user_changes(tmp_path: Path) -> None:
    static = knowledge_catalog.build_cards()
    ids = {card["id"] for card in static}
    assert {"FX-001", "M-009", "PH-001", "R-001", "P-01"} <= ids
    assert len(ids) == len(static)
    packages = knowledge_pack.load_bundled_packages()
    assert {pack.package_id for pack in packages} >= {
        "effects-database", "engineering-instrumentation",
        "triz-bytes-techniques", "wumm-standard-solutions",
    }
    for pack in packages:
        assert all(entry["id"] in ids for entry in pack.entries)

    engine = _engine(tmp_path)
    db = _db_path(engine)
    with Session(engine) as session:
        assert session.query(KnowledgePackage).count() == len(packages)
        assert session.query(KnowledgeEntry).count() == sum(
            len(pack.entries) for pack in packages
        )
        # Отключаем базовое правило и проверяем, что оно исчезает из RAG-каталога.
        rule = session.get(ProductionRule, "WB_R-001")
        assert rule is not None
        rule.enabled = False
        template = session.get(SolutionTemplate, "WB_S-002")
        assert template is not None
        template.title = "Новый пользовательский заголовок"
        template.recommendation = "Новая пользовательская рекомендация для поиска."
        session.add(
            KnowledgeOverride(
                card_id="acoustic-levitation",
                enabled=False,
                status=None,
                note="тест",
                updated_at="2026-12-23T00:00:00+00:00",
            )
        )
        session.add(
            KnowledgeAlias(
                card_id="M-009",
                alias="УЗК-диагностика",
                normalized_alias="узк-диагностика",
                language="ru",
            )
        )
        session.add(
            KnowledgeAlias(
                card_id="FX-001",
                alias="Doppler shift sensor",
                normalized_alias=knowledge_dedup.normalize_text("Doppler shift sensor"),
                language="en",
            )
        )
        session.commit()

    snapshot = knowledge_catalog.load_catalog_snapshot(db_path=db)
    cards = {card["id"]: card for card in snapshot.cards}
    assert snapshot.source == "sqlite"
    assert "R-001" not in cards
    assert "acoustic-levitation" not in cards
    assert "R-002" in cards
    assert "Новая пользовательская рекомендация для поиска." in cards["R-002"]["text"]
    assert "Новый пользовательский заголовок" in cards["R-002"]["aliases"]
    assert "УЗК-диагностика" in cards["M-009"]["aliases"]
    assert "Doppler shift sensor" in cards["FX-001"]["aliases"]
    assert any("M-009" == cid for cid in cards)
    assert cards["FX-001"]["license"].startswith("Original project compilation")
    assert cards["atomization"]["license"] == "Open Effects Catalog 2026.12.2"
    # Отключение записи пакета в БД (а не только статический флаг).
    with Session(engine) as session:
        set_card_enabled(session, "FX-001", False, note="тест отключения")
        session.commit()
    cards2 = {
        card["id"]
        for card in knowledge_catalog.load_catalog_snapshot(db_path=db).cards
    }
    assert "FX-001" not in cards2
    # Исходный лицензированный JSON не изменялся.
    effects = json.loads(
        knowledge_catalog.EFFECTS_PATH.read_text(encoding="utf-8")
    )
    assert effects["version"] == "2026.12.2"
    assert len(effects["cards"]) == 61
    engine.dispose()


def test_deduplication_classifies_without_merging_different_principles() -> None:
    base = {
        "kind": "method", "name": "Оптический метод контроля",
        "aliases": ["optical inspection"], "domain": "метрология",
        "summary": "Измеряет поверхность по отражённому свету.",
        "functions": ["measure", "detect"], "conditions": ["Есть оптический доступ."],
        "contraindications": ["Помехи."], "steps": ["Шаг 1"], "check": ["Проверка"],
    }
    exact = {**base, "id": "M-901"}
    exact_copy = {**base, "id": "M-902"}
    alias = {**base, "id": "M-903", "name": "Optical inspection",
             "conditions": ["Другое условие."]}
    related_rule = {**base, "id": "R-999", "kind": "rule", "name": "Оптический метод контроля",
                    "summary": "Правило оптического контроля."}
    principle_a = {"id": "P-09", "kind": "principle", "name": "Предварительное действие",
                   "summary": "Принцип", "domain": "ТРИЗ", "functions": [],
                   "conditions": [], "contraindications": [], "steps": [], "check": []}
    principle_b = {"id": "P-10", "kind": "principle", "name": "Предварительное антидействие",
                   "summary": "Принцип", "domain": "ТРИЗ", "functions": [],
                   "conditions": [], "contraindications": [], "steps": [], "check": []}
    report = knowledge_dedup.find_duplicates(
        [exact, exact_copy, alias, related_rule, principle_a, principle_b]
    )
    by_pair = {
        tuple(sorted((item.id_a, item.id_b))): item.classification
        for item in report.findings
    }
    assert by_pair[("M-901", "M-902")] == "exact_duplicate"
    assert by_pair[("M-901", "M-903")] != "exact_duplicate"
    assert ("R-999", "M-901") in by_pair or ("M-901", "R-999") in by_pair
    assert not any("P-09" in pair and "P-10" in pair for pair in by_pair)
    canonical = knowledge_dedup.choose_canonical(
        [{**exact, "status": "hypothesis"}, {**exact, "status": "reviewed"}]
    )
    assert canonical["status"] == "reviewed"
    merged, conflicts = knowledge_dedup.merge_missing_fields(
        {"summary": "Первое описание", "conditions": ["A"]},
        {"summary": "Другое описание", "conditions": ["A", "B"]},
    )
    assert conflicts == ["summary"]
    assert merged["summary"] == "Первое описание"
    assert merged["conditions"] == ["A", "B"]


def test_import_preview_apply_idempotent_backup_history_and_conflicts(tmp_path: Path) -> None:
    engine = _engine(tmp_path)
    db = _db_path(engine)
    raw = _package()
    package = knowledge_pack.validate_package(raw)
    with Session(engine) as session:
        plan = preview_package(package, session)
        assert plan.summary()["new"] == 1
        assert plan.summary()["duplicates"] == 0
        result = apply_package(
            package, session, origin="imported", backup_db_path=db, preview=plan
        )
        session.commit()
        assert result["added_ids"] == ["M-901"]
        entry = session.get(KnowledgeEntry, "M-901")
        assert entry is not None and entry.enabled and entry.package_id == "test-pack"
        assert session.query(KnowledgeHistory).filter_by(entity_id="M-901").count() == 1
        assert session.get(KnowledgePackage, "test-pack") is not None
        assert session.query(ImportRun).count() >= 1
    backups = list((db.parent / "backups").glob("*.sqlite3"))
    assert backups and backups[0].stat().st_size > 0
    cards = {card["id"]: card for card in knowledge_catalog.build_cards(db_path=db)}
    assert cards["M-901"]["name"] == "Тестовый измерительный метод"
    assert cards["M-901"]["source"].startswith("knowledge_entries#")
    # Повторный импорт идемпотентен.
    with Session(engine) as session:
        again = preview_package(package, session)
        assert again.summary()["new"] == 0
        assert again.summary()["unchanged"] == 1
        apply_package(package, session, origin="imported", preview=again)
        session.commit()
        assert session.query(KnowledgeEntry).filter_by(id="M-901").count() == 1
        assert session.query(KnowledgeHistory).filter_by(
            entity_id="M-901", action="imported"
        ).count() == 1
    # Изменённая версия обновляет ту же запись, а чужой пакет с тем же ID — конфликт.
    updated = knowledge_pack.validate_package(
        _package(version="1.0.1", summary="Обновлённое описание метода.")
    )
    with Session(engine) as session:
        plan_update = preview_package(updated, session)
        assert plan_update.summary()["updates"] == 1
        apply_package(updated, session, preview=plan_update)
        session.commit()
        assert session.get(KnowledgeEntry, "M-901").summary == "Обновлённое описание метода."
    foreign = knowledge_pack.validate_package(_package(package_id="other-pack", version="2.0"))
    with Session(engine) as session:
        conflict = preview_package(foreign, session)
        assert conflict.summary()["conflicts"] == 1
        assert conflict.new_entries == []
        stats = knowledge_statistics(session)
        assert stats["packages"] == len(knowledge_pack.load_bundled_packages()) + 1
    # Восстановление из копии в отдельный файл.
    copy_path = tmp_path / "restored.sqlite3"
    restore_database(backups[0], copy_path)
    with sqlite3.connect(str(copy_path)) as connection:
        assert connection.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
        assert connection.execute(
            "SELECT COUNT(*) FROM knowledge_entries WHERE id='M-901'"
        ).fetchone()[0] == 0
    engine.dispose()


def test_package_validation_rejects_unsafe_or_incomplete_data() -> None:
    raw = _package()
    broken = json.loads(json.dumps(raw))
    del broken["license"]
    with pytest.raises(knowledge_pack.PackageError):
        knowledge_pack.validate_package(broken)
    broken = json.loads(json.dumps(raw))
    broken["entries"][0]["sources"][0]["url"] = "file:///etc/passwd"
    with pytest.raises(knowledge_pack.PackageError):
        knowledge_pack.validate_package(broken)
    broken = json.loads(json.dumps(raw))
    dup = dict(broken["entries"][0])
    broken["entries"].append(dup)
    with pytest.raises(knowledge_pack.PackageError, match="повторный ID"):
        knowledge_pack.validate_package(broken)


def test_engineering_functions_and_offline_search(tmp_path: Path) -> None:
    assert {"measure", "determine_direction", "detect_defect"} <= set(
        engineering_functions.classify_text(
            "Измерение расхода и направления потока; обнаружение дефектов, NDT inspection"
        )
    )
    cards = knowledge_catalog.build_cards()
    result = search_knowledge(
        "Ультразвуковой неразрушающий контроль дефектов",
        cards,
        limit=5,
        kinds=("method", "effect"),
    )
    assert result["results"]
    ids = [item["id"] for item in result["results"]]
    assert "M-009" in ids
    assert all(item["requires_verification"] for item in result["results"])
    assert result["meta"]["note"]
    coverage = search_function_coverage(cards)
    assert "detect_defect" in coverage["covered"]
    assert "determine_direction" in coverage["covered"]
    assert isinstance(fts5_available(), bool)
    engine = _engine(tmp_path)
    with Session(engine) as session:
        entry = session.get(KnowledgeEntry, "M-009")
        assert entry is not None
        alias = KnowledgeAlias(
            card_id="M-009",
            alias="Ультразвуковой контроль УЗК",
            normalized_alias=knowledge_dedup.normalize_text("Ультразвуковой контроль УЗК"),
            language="ru",
        )
        session.add(alias)
        session.commit()
    db_cards = knowledge_catalog.build_cards(db_path=_db_path(engine))
    assert search_knowledge("УЗК", db_cards, limit=2)["results"]
    engine.dispose()


def test_manual_merge_of_db_entries_and_history(tmp_path: Path) -> None:
    engine = _engine(tmp_path)
    entries = []
    for entry_id, name in (("M-911", "Первый метод"), ("M-912", "Второй метод")):
        entries.append(
            {
                "id": entry_id, "kind": "method", "name": name, "aliases": [],
                "domain": "метрология", "summary": "Описание метода.",
                "functions": ["measure"], "conditions": ["Условие A"],
                "contraindications": ["Помехи"], "steps": ["Шаг"], "check": ["Сверка"],
                "sources": [{"title": "Ref", "url": "https://example.org/ref"}],
                "status": "curated_public",
                "links": [],
            }
        )
    raw = {
        "format_version": 1, "package_id": "merge-pack", "title": "Пакет",
        "version": "1", "license": "Test", "source": "tests", "entries": entries,
    }
    package = knowledge_pack.validate_package(raw)
    with Session(engine) as session:
        apply_package(package, session)
        session.commit()
        result = merge_db_entries(session, "M-911", "M-912")
        session.commit()
        assert result["merged"] is True
        primary = session.get(KnowledgeEntry, "M-911")
        secondary = session.get(KnowledgeEntry, "M-912")
        assert primary is not None and secondary is not None and not secondary.enabled
        assert any(
            row.action == "merged" for row in session.query(KnowledgeHistory).all()
        )
    engine.dispose()


def test_dataset_explicit_exclusion_manifest_stability_and_auxiliary_categories() -> None:
    module = _load_dataset_module()
    dataset = module.build_dataset(eval_ratio=0.2, seed=42)
    stats = dataset["stats"]
    assert stats["dataset_version"] == module.DATASET_VERSION
    assert stats["excluded_pipe_ids"] == ["R-067"]
    assert stats["exclusion_policy"]["regex_exclusion_used"] is False
    assert stats["exclusion_policy"]["explicit_rule_ids"] == {"R-067": "independent_test_task_control"}
    # Новое правило про трубопровод не исключается из-за слова «труб».
    context = module._load_triz_context()
    rules = [
        {
            "id": "R-999", "domain": "гидравлика", "object": "трубопровод",
            "goal": "Снизить потери давления", "principle": 1,
            "question": "Подтверждён ли режим течения?",
            "idea": "Секретная идея", "rationale": "Секретное обоснование",
            "benefit": "Выгода", "risks": "Риск", "steps": "1. Шаг",
            "metric": "Метрика", "criterion": "Критерий",
            "scenario_fact": "G-999", "condition_fact": "F-999",
        }
    ]
    synthetic = {
        "rules": rules, "effects": [], "effects_version": "",
        "principles": context.load_principles(),
    }
    built = module.build_dataset(synthetic, eval_ratio=0.0, seed=42)
    assert {r["rule_id"] for r in built["train"]} == {"R-999"}
    assert "трубопровод" in built["train"][0]["messages"][1]["content"]
    # Семантический дубль условия с тем же ответом удаляется, даже с другим ID.
    duplicate_rule = {
        **rules[0], "id": "R-998", "scenario_fact": "G-998", "condition_fact": "F-998",
        "object": "Трубопровод  ", "goal": "Снизить   потери давления",
    }
    built_dup = module.build_dataset(
        {**synthetic, "rules": [rules[0], duplicate_rule]}, eval_ratio=0.0, seed=42
    )
    assert len(built_dup["train"]) == 1
    assert built_dup["stats"]["semantic_duplicates_removed_ids"] == ["R-999"]
    # Стабильность eval-манифеста и запись manifest.json.
    second = module.build_dataset(eval_ratio=0.2, seed=42)
    assert stats["eval_manifest"] == second["stats"]["eval_manifest"]
    out_dir = Path(tempfile.mkdtemp())
    try:
        assert module.main(["--out-dir", str(out_dir), "--eval-ratio", "0.2", "--seed", "42"]) == 0
        manifest = json.loads((out_dir / "manifest.json").read_text(encoding="utf-8"))
        assert manifest["dataset_version"] == module.DATASET_VERSION
        assert manifest["user_knowledge_included"] is False
        assert manifest["draft_scores_used"] is False
        assert manifest["hashes"]["train_sha256"]
        assert len(manifest["eval_manifest"]["eval_groups"]) >= 1
        assert (out_dir / "eval.jsonl").is_file()
    finally:
        shutil.rmtree(out_dir, ignore_errors=True)
    # Дополнительные категории используют только проверенные карточки и явно включаются.
    auxiliary = module.build_dataset(
        eval_ratio=0.2, seed=42, include_auxiliary=True
    )
    assert auxiliary["stats"]["auxiliary"]["enabled"] is True
    assert set(auxiliary["stats"]["auxiliary"]["counts"]) >= {
        "function_recognition", "effect_matching", "applicability_conditions"
    }
    assert auxiliary["stats"]["train"] + auxiliary["stats"]["eval"] > 199


def test_independent_eval_tasks_are_honest_and_audit_reports_scope(tmp_path: Path) -> None:
    data = load_independent_eval_tasks()
    info = audit_eval_set()
    assert info["tasks"] == len(data["tasks"]) >= 10
    assert len(info["domains"]) == 13
    assert info["expert_verified"] == 0
    assert info["statuses"] == {"pending_independent_expert": len(data["tasks"])}
    with pytest.raises(EvalSetError):
        load_independent_eval_tasks(ROOT / "docs" / "does-not-exist.json")
    engine = _engine(tmp_path)
    audit = audit_knowledge(_db_path(engine))
    assert audit["snapshot"]["cards_total"] == 1396
    assert audit["effects_quality"]["effects"] == 1010
    assert audit["effects_quality"]["reference_only_effects"] == 939
    assert audit["effects_quality"]["complete_effects"] == 71
    assert audit["effects_quality"]["license_preserved"] is True
    assert audit["builtin_files"]["licensed_effects"] == 61
    assert audit["builtin_files"]["effects_version"] == "2026.12.2"
    packages_by_id = {item["package_id"]: item for item in audit["packages"]}
    assert packages_by_id["engineering-instrumentation"]["entries"] == 18
    assert packages_by_id["effects-database"]["entries"] == 939
    assert packages_by_id["effects-database"]["reference_only"] == 939
    assert packages_by_id["triz-bytes-techniques"]["entries"] == 4
    assert packages_by_id["wumm-standard-solutions"]["entries"] == 94
    assert audit["source_archive"]["ok"] is True
    assert audit["source_archive"]["sources_total"] == 8
    assert audit["independent_eval"]["expert_verified"] == 0
    engine.dispose()


def test_deterministic_mode_and_knowledge_dialog_use_database(
    qtbot: Any, tmp_path: Path
) -> None:

    from triz_dss.ui.knowledge_dialog import KnowledgeManagerDialog

    engine = _engine(tmp_path)
    window = MainWindow(engine)
    qtbot.addWidget(window)
    assert window.knowledge_stats_label.text()
    assert "пакетов 4" in window.knowledge_stats_label.text()
    window.mode_combo.setCurrentIndex(window.mode_combo.findData("no_ai"))
    window.input.setPlainText(
        "Необходимо обнаружить дефект металлической детали ультразвуковым неразрушающим контролем"
    )
    window.run_solutions()
    qtbot.waitUntil(lambda: not window.background.busy, timeout=10000)
    text = window.output.toPlainText()
    assert "Кандидаты из единого каталога знаний" in text
    assert "Ультразвуковой неразрушающий контроль" in text
    assert "экспертно подтверждённые 0" in window.knowledge_stats_label.text()
    dialog = KnowledgeManagerDialog(engine, window)
    qtbot.addWidget(dialog)
    dialog.show()
    assert "WUMM: 76 стандартов и 24 классов/подразделов" in dialog.stats_label.text()
    assert "экспертно проверенные 0" in dialog.stats_label.text()
    assert "База SQLite" in dialog.stats_label.text()
    qtbot.waitUntil(
        lambda: "потенциальных дубликатов:" in dialog.stats_label.text(), timeout=15000
    )
    assert "проверяются в фоне" not in dialog.stats_label.text()
    assert dialog.table.rowCount() == 1396
    dialog.search_edit.setText("M-009")
    assert dialog.table.rowCount() == 1
    dialog.table.selectRow(0)
    assert "M-009" in dialog.detail_label.text()
    dialog.kind_filter.setCurrentText("эффект")
    dialog.search_edit.clear()
    assert dialog.table.rowCount() == 1010
    dialog.search_edit.setText("Wiegand Effect")
    assert dialog.table.rowCount() == 1
    dialog.table.selectRow(0)
    assert "reference_only" in dialog.detail_label.text()
    dialog.close()
    window.close()
    engine.dispose()


def test_collected_sources_manifest_and_reference_packs_are_honest() -> None:
    verification = knowledge_sources.verify_manifest()
    assert verification["ok"] is True
    assert verification["checked_files"] >= 10
    assert verification["sources"] == 8

    raw_edb = json.loads(
        (knowledge_sources.sources_directory() / "effects_database.json").read_text(
            encoding="utf-8"
        )
    )
    assert len(raw_edb["records"]) == 972
    assert raw_edb["matched_existing_count"] == 33
    raw_wd = json.loads(
        (knowledge_sources.sources_directory() / "wikidata_effects.json").read_text(
            encoding="utf-8"
        )
    )
    assert sum(1 for item in raw_wd["titles"].values() if item) >= 600

    packages = {pack.package_id: pack for pack in knowledge_pack.load_bundled_packages()}
    edb = packages["effects-database"]
    assert len(edb.entries) == 939
    assert all(entry["reference_only"] for entry in edb.entries)
    assert all(entry["status"] == "source_checked" for entry in edb.entries)
    assert all(not entry["conditions"] and not entry["steps"] for entry in edb.entries)
    assert all(entry["notes"] or entry["source_queries"] for entry in edb.entries)
    assert not any(entry["id"] == "EDB-a326" for entry in edb.entries)

    triz = packages["triz-bytes-techniques"]
    assert {entry["id"] for entry in triz.entries} == {
        "TRIZ-TECH-01", "TRIZ-TECH-02", "TRIZ-TECH-03", "TRIZ-TECH-04"
    }
    assert all(entry["reference_only"] for entry in triz.entries)
    wumm = packages["wumm-standard-solutions"]
    assert len(wumm.entries) == 94
    assert all(entry["reference_only"] for entry in wumm.entries)
    assert all(entry["notes"] for entry in triz.entries if entry["id"] == "TRIZ-TECH-01")

    # Базовые приёмы обогащены TRIZ-bytes/WUMM без дублирования карточек.
    cards = {card["id"]: card for card in knowledge_catalog.build_static_cards()}
    assert "Segmentation" in cards["P-01"]["aliases"]
    assert "TRIZ-bytes:" in cards["P-01"]["text"]
    assert "WUMM рекомендации:" in cards["P-01"]["text"]
    assert {item["license"] for item in cards["P-01"]["record"]["source_enrichments"]} >= {
        "CC BY-NC 4.0",
        "Apache-2.0 repository license; RDF header malformed CC0 URL",
    }
    assert len({card["id"] for card in cards.values()}) == 1372


def test_reference_only_schema_allows_missing_fields_but_not_unsafe_values() -> None:
    raw = _package()
    raw["entries"][0]["reference_only"] = True
    raw["entries"][0]["conditions"] = []
    raw["entries"][0]["contraindications"] = []
    raw["entries"][0]["steps"] = []
    raw["entries"][0]["check"] = []
    raw["entries"][0]["functions"] = []
    raw["entries"][0]["notes"] = ["Примечание источника"]
    raw["entries"][0]["source_queries"] = ["Detect x Liquid"]
    raw["entries"][0]["sources"][0]["url"] = "https://example.org/test-reference"
    package = knowledge_pack.validate_package(raw)
    assert package.entries[0]["reference_only"] is True
    assert package.entries[0]["notes"] == ["Примечание источника"]
    assert package.entries[0]["source_queries"] == ["Detect x Liquid"]

    broken = json.loads(json.dumps(raw))
    broken["entries"][0]["reference_only"] = "yes"
    with pytest.raises(knowledge_pack.PackageError):
        knowledge_pack.validate_package(broken)

    strict = _package()
    strict["entries"][0]["conditions"] = []
    with pytest.raises(knowledge_pack.PackageError):
        knowledge_pack.validate_package(strict)


def test_collection_cli_verifies_archive_and_auxiliary_dataset_skips_reference_cards() -> None:
    import importlib.util

    spec = importlib.util.spec_from_file_location(
        "triz_knowledge_sources_cli", ROOT / "tools" / "triz_knowledge_sources.py"
    )
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    assert module.main([]) == 0

    dataset = _load_dataset_module()
    records, stats = dataset.build_auxiliary_examples()
    assert records and stats["included"] is True
    assert not any("EDB-" in record["id"] or "WUMM-" in record["id"] for record in records)
    assert all(record["category"] in stats["counts"] for record in records)

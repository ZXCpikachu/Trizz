"""Компактное управление базой знаний: статистика, поиск, импорт, дубликаты, backup."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QComboBox,
    QDialog,
    QFileDialog,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QSizePolicy,
    QTableWidget,
    QTableWidgetItem,
    QTextEdit,
    QVBoxLayout,
)
from sqlalchemy import select
from sqlalchemy.orm import Session

from triz_dss.engine import standards
from triz_dss.infrastructure import (
    knowledge_catalog,
    knowledge_dedup,
    knowledge_pack,
    knowledge_quality,
)
from triz_dss.infrastructure.knowledge_import import (
    apply_package,
    backup_database,
    knowledge_statistics,
    merge_db_entries,
    preview_package,
    restore_database,
    set_card_enabled,
)
from triz_dss.infrastructure.models import KnowledgeEntry, KnowledgeHistory
from triz_dss.ui.background_task import BackgroundTask


class KnowledgeManagerDialog(QDialog):
    """Единый компактный экран управления знаниями в дизайн-системе приложения."""

    def __init__(self, engine: Any, parent: Any = None) -> None:
        super().__init__(parent)
        self.engine = engine
        db_value = engine.url.database if engine is not None else None
        self.db_path = Path(db_value) if db_value else None
        self.setWindowTitle("Управление базой знаний")
        self.resize(980, 640)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 14, 16, 14)
        layout.setSpacing(10)
        heading = QLabel("База знаний")
        heading.setObjectName("heading")
        layout.addWidget(heading)
        self.stats_label = QLabel("")
        self.stats_label.setObjectName("hint")
        self.stats_label.setWordWrap(True)
        layout.addWidget(self.stats_label)
        controls = QHBoxLayout()
        controls.setSpacing(8)
        self.search_edit = QLineEdit()
        self.search_edit.setPlaceholderText("Поиск по ID, названию, области или источнику")
        self.search_edit.setClearButtonEnabled(True)
        self.search_edit.textChanged.connect(self.refresh_table)
        controls.addWidget(self.search_edit, 1)
        self.kind_filter = QComboBox()
        self.kind_filter.addItem("Все типы", "")
        for kind, label in knowledge_catalog.KIND_LABELS.items():
            self.kind_filter.addItem(label, kind)
        self.kind_filter.currentIndexChanged.connect(self.refresh_table)
        controls.addWidget(self.kind_filter)
        layout.addLayout(controls)
        self.table = QTableWidget(0, 6)
        self.table.setObjectName("comparisonTable")
        self.table.setHorizontalHeaderLabels(
            ["ID", "Тип", "Название", "Область", "Статус", "Источник"]
        )
        self.table.verticalHeader().hide()
        self.table.setAlternatingRowColors(True)
        self.table.setShowGrid(False)
        self.table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QTableWidget.SelectionMode.ExtendedSelection)
        self.table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.table.itemSelectionChanged.connect(self._show_selected_detail)
        header = self.table.horizontalHeader()
        header.setStretchLastSection(True)
        self.table.setColumnWidth(0, 120)
        self.table.setColumnWidth(1, 100)
        self.table.setColumnWidth(2, 300)
        self.table.setColumnWidth(3, 150)
        self.table.setColumnWidth(4, 120)
        layout.addWidget(self.table, 1)
        self.detail_label = QLabel("Выберите карточку для подробностей.")
        self.detail_label.setObjectName("hint")
        self.detail_label.setWordWrap(True)
        self.detail_label.setTextInteractionFlags(
            Qt.TextInteractionFlag.TextSelectableByMouse
        )
        layout.addWidget(self.detail_label)
        actions = QGridLayout()
        actions.setHorizontalSpacing(8)
        actions.setVerticalSpacing(8)
        actions.setColumnStretch(0, 1)
        actions.setColumnStretch(1, 1)
        self.import_button = QPushButton("Импорт пакета…")
        self.import_button.clicked.connect(self.import_package)
        self.duplicates_button = QPushButton("Проверить дубликаты")
        self.duplicates_button.clicked.connect(self.check_duplicates)
        self.merge_button = QPushButton("Объединить выбранные…")
        self.merge_button.clicked.connect(self.merge_selected)
        self.toggle_button = QPushButton("Отключить / включить")
        self.toggle_button.clicked.connect(self.toggle_selected)
        self.backup_button = QPushButton("Резервная копия")
        self.backup_button.clicked.connect(self.make_backup)
        self.restore_button = QPushButton("Восстановить…")
        self.restore_button.clicked.connect(self.restore_backup)
        self.history_button = QPushButton("История")
        self.history_button.clicked.connect(self.show_history)
        self.action_buttons = (
            self.import_button, self.duplicates_button, self.merge_button,
            self.toggle_button, self.backup_button, self.restore_button,
            self.history_button,
        )
        for index, button in enumerate(self.action_buttons):
            button.setMinimumHeight(36)
            button.setMinimumWidth(0)
            button.setSizePolicy(
                QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed
            )
            actions.addWidget(button, index // 2, index % 2)
        self.actions_layout = actions
        layout.addLayout(actions)
        self.cards: list[dict[str, Any]] = []
        self._visible_rows: list[dict[str, Any]] = []
        self._stats_base_text = ""
        self._duplicates_count: int | None = None
        self._cards_signature = ""
        self._duplicates_task = BackgroundTask(self)
        self._duplicates_task.succeeded.connect(self._duplicates_ready)
        self._refresh()
        if self.db_path is None or not self.db_path.is_file():
            self.import_button.setEnabled(False)
            self.backup_button.setEnabled(False)
            self.restore_button.setEnabled(False)
            self.merge_button.setEnabled(False)
            self.toggle_button.setEnabled(False)
            self.history_button.setEnabled(False)
            self.duplicates_button.setEnabled(False)
            self.stats_label.setText("Демо-режим: база данных не подключена.")
            self.import_button.setToolTip("Запустите приложение с локальной базой знаний.")

    def _refresh(self) -> None:
        self.cards = knowledge_catalog.build_cards(db_path=self.db_path)
        cards_signature = knowledge_catalog.cards_digest(self.cards)
        if cards_signature != self._cards_signature:
            self._cards_signature = cards_signature
            self._duplicates_count = None
        with Session(self.engine) as session:
            stats = knowledge_statistics(session)
        catalog_stats = knowledge_quality.catalog_statistics(self.cards)
        levels = catalog_stats["maturity"]
        wumm = standards.load_standards_structure().summary()
        db_size_text = "—"
        if self.db_path is not None and self.db_path.is_file():
            size_bytes = self.db_path.stat().st_size
            db_size_text = (
                f"{size_bytes / (1024 * 1024):.2f} МБ"
                if size_bytes >= 1024 * 1024
                else f"{size_bytes / 1024:.1f} КБ"
            )
        package_versions = stats.get("package_versions", {})
        package_versions_text = ", ".join(
            f"{name} v{version}" for name, version in sorted(package_versions.items())
        ) or "нет"
        duplicates_text = (
            f"потенциальных дубликатов: {self._duplicates_count}"
            if self._duplicates_count is not None
            else "потенциальные дубликаты: проверяются в фоне…"
        )
        self._stats_base_text = (
            f"Уникальных знаний: {catalog_stats['total']} · "
            f"методов и механизмов: {catalog_stats['methods_and_mechanisms']} · "
            f"эффектов: {catalog_stats['kinds'].get('effect', 0)} "
            f"(справочных: {catalog_stats['reference_effects']}, "
            f"структурированных: {catalog_stats['structured_effects']}) · "
            f"WUMM: {wumm['standalone_standards']} стандартов и "
            f"{wumm['class_and_section_nodes']} классов/подразделов. "
            f"Зрелость: справочные {levels['reference_only']} · "
            f"структурированные {levels['structured']} · "
            f"пригодные к проверке условий {levels['rule_ready']} · "
            f"экспертно проверенные {levels['expert_verified']}. "
            f"База SQLite {db_size_text} (схема 0013), пакетов: {stats['packages']} "
            f"[{package_versions_text}], записей БД: {stats['knowledge_entries_enabled']} "
            f"(отключено {stats['knowledge_entries_disabled']}, overrides {stats['overrides']}), "
            f"правил: {stats['production_rules_enabled']}, шаблонов: {stats['solution_templates_enabled']}, "
            f"источников: {len(stats['sources'])}, {duplicates_text}."
        )
        self.stats_label.setText(self._stats_base_text)
        self.refresh_table()
        if self.db_path is not None and self._duplicates_count is None:
            cards_snapshot = list(self.cards)
            self._duplicates_task.start(
                lambda: len(knowledge_dedup.find_duplicates(cards_snapshot).findings)
            )

    def _duplicates_ready(self, value: object) -> None:
        if isinstance(value, int):
            self._duplicates_count = value
            if self._stats_base_text:
                updated = self._stats_base_text.replace(
                    "потенциальные дубликаты: проверяются в фоне…",
                    f"потенциальных дубликатов: {value}",
                )
                self._stats_base_text = updated
                self.stats_label.setText(updated)

    def closeEvent(self, event: Any) -> None:
        self._duplicates_task.cancel()
        super().closeEvent(event)

    def refresh_table(self, *_args: object) -> None:
        query = self.search_edit.text().strip().casefold()
        kind = str(self.kind_filter.currentData() or "")
        rows = []
        for card in self.cards:
            if kind and card.get("kind") != kind:
                continue
            haystack = " ".join(
                str(card.get(key) or "")
                for key in ("id", "kind", "name", "summary", "source", "status")
            ).casefold()
            if query and query not in haystack:
                continue
            rows.append(card)
        self.table.setRowCount(len(rows))
        for row, card in enumerate(rows):
            raw_record = card.get("record")
            record: dict[str, Any] = raw_record if isinstance(raw_record, dict) else {}
            values = [
                str(card.get("id") or ""),
                knowledge_catalog.KIND_LABELS.get(str(card.get("kind")), str(card.get("kind"))),
                str(card.get("name") or ""),
                str(record.get("domain") or ""),
                str(card.get("status") or ""),
                str(card.get("source") or ""),
            ]
            for column, value in enumerate(values):
                item = QTableWidgetItem(value)
                item.setToolTip(value)
                self.table.setItem(row, column, item)
        self.table.resizeColumnsToContents()
        self.table.setColumnWidth(2, min(320, self.table.columnWidth(2)))
        self.table.setColumnWidth(5, min(280, self.table.columnWidth(5)))
        self._visible_rows = rows

    def _selected_ids(self) -> list[str]:
        rows = sorted({index.row() for index in self.table.selectionModel().selectedRows()})
        return [
            str(self._visible_rows[row]["id"])
            for row in rows
            if 0 <= row < len(getattr(self, "_visible_rows", []))
        ]

    def _show_selected_detail(self) -> None:
        ids = self._selected_ids()
        if not ids:
            self.detail_label.setText("Выберите карточку для подробностей.")
            return
        card = next((item for item in self.cards if item.get("id") == ids[0]), None)
        if card is None:
            return
        raw_record = card.get("record")
        record: dict[str, Any] = raw_record if isinstance(raw_record, dict) else {}
        raw_aliases = card.get("aliases")
        aliases_list: list[Any] = raw_aliases if isinstance(raw_aliases, list) else []
        aliases = ", ".join(str(a) for a in aliases_list[:8])
        raw_conditions = record.get("conditions")
        conditions_list: list[Any] = (
            raw_conditions if isinstance(raw_conditions, list) else []
        )
        conditions = "; ".join(str(x) for x in conditions_list[:5])
        raw_sources = record.get("sources")
        sources: list[Any] = raw_sources if isinstance(raw_sources, list) else []
        source_text = "; ".join(
            f"{item.get('title', '')} ({item.get('url', '')})"
            for item in sources[:3] if isinstance(item, dict)
        )
        raw_links = record.get("links")
        links: list[Any] = raw_links if isinstance(raw_links, list) else []
        link_text = "; ".join(
            f"{item.get('relation', '')} → {item.get('to', '')}"
            for item in links[:6] if isinstance(item, dict)
        )
        raw_notes = record.get("notes")
        notes_list: list[Any] = raw_notes if isinstance(raw_notes, list) else []
        notes_text = "; ".join(str(item) for item in notes_list[:4])
        raw_queries = record.get("source_queries")
        queries_list: list[Any] = raw_queries if isinstance(raw_queries, list) else []
        queries_text = "; ".join(str(item) for item in queries_list[:6])
        lines = [
            f"{card.get('id')} · {card.get('name')} · {card.get('status')}",
            (
                f"Зрелость: {knowledge_quality.card_maturity(card)} "
                f"({knowledge_quality.MATURITY_LABELS[knowledge_quality.card_maturity(card)]})"
            ),
            f"Источник: {card.get('source')}",
        ]
        summary = str(card.get("summary") or "").strip()
        if summary:
            lines.append(f"Описание: {summary[:500]}")
        if card.get("reference_only"):
            lines.append(
                "Режим: справочная запись (reference_only; условия/шаги источником не заданы)"
            )
        if aliases:
            lines.append(f"Алиасы: {aliases[:350]}")
        if conditions:
            lines.append(f"Условия: {conditions}")
        if notes_text:
            lines.append(f"Примечания: {notes_text[:500]}")
        if queries_text:
            lines.append(f"Запросы источника: {queries_text[:350]}")
        if link_text:
            lines.append(f"Связи: {link_text}")
        if source_text:
            lines.append(f"Публикации: {source_text[:500]}")
        if len(ids) > 1:
            lines.append(f"Выбрано записей: {len(ids)}")
        self.detail_label.setText("\n".join(lines))

    def import_package(self) -> None:
        path, _ = QFileDialog.getOpenFileName(
            self, "Выберите пакет знаний", "", "Пакеты знаний (*.json)"
        )
        if not path:
            return
        try:
            package = knowledge_pack.load_package(Path(path))
        except ValueError as exc:
            QMessageBox.warning(self, "Импорт пакета", str(exc))
            return
        with Session(self.engine) as session:
            plan = preview_package(package, session)
            summary = plan.summary()
            details = []
            if summary["duplicates"]:
                details.append("Дубликаты/кандидаты (пропущены): " + str(summary["duplicates"]))
            if summary.get("manual_review"):
                details.append(
                    "Неоднозначные совпадения (не блокируют импорт, проверьте вручную): "
                    + str(summary["manual_review"])
                )
            if summary["conflicts"]:
                details.append("Конфликты ID (не перезаписываются): " + str(summary["conflicts"]))
            text = (
                f"Пакет: {package.title} v{package.version}\n"
                f"Новых: {summary['new']}, обновлений: {summary['updates']}, "
                f"без изменений: {summary['unchanged']}, дубликатов: {summary['duplicates']}, "
                f"неоднозначных: {summary.get('manual_review', 0)}, "
                f"конфликтов: {summary['conflicts']}.\n"
                + "\n".join(details)
                + "\n\nПрименить изменения? Перед применением будет создана резервная копия БД."
            )
            if summary["new"] == 0 and summary["updates"] == 0:
                QMessageBox.information(self, "Импорт пакета", text)
                return
            answer = QMessageBox.question(
                self, "Импорт пакета", text,
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.No,
            )
            if answer != QMessageBox.StandardButton.Yes:
                return
            try:
                result = apply_package(
                    package, session, origin="imported",
                    backup_db_path=self.db_path, preview=plan,
                )
                session.commit()
            except Exception as exc:  # noqa: BLE001 — показываем пользователю понятную ошибку
                session.rollback()
                QMessageBox.warning(self, "Импорт пакета", f"Импорт не выполнен: {exc}")
                return
        QMessageBox.information(
            self, "Импорт пакета",
            f"Добавлено: {len(result['added_ids'])}, обновлено: {len(result['updated_ids'])}. "
            "Транзакция зафиксирована, резервная копия создана.",
        )
        self._refresh()

    def check_duplicates(self) -> None:
        self._duplicates_task.cancel()
        report = knowledge_dedup.find_duplicates(self.cards)
        self._duplicates_count = len(report.findings)
        self._duplicates_ready(self._duplicates_count)
        lines = [
            f"{item.classification}: {item.id_a} ↔ {item.id_b} "
            f"({item.confidence:.2f}) — {'; '.join(item.reasons)}"
            for item in report.findings[:30]
        ]
        if not lines:
            lines = ["Потенциальные дубликаты не найдены."]
        elif len(report.findings) > 30:
            lines.append(f"… и ещё {len(report.findings) - 30}")
        QMessageBox.information(
            self, "Проверка дубликатов",
            f"Всего пар: {len(report.findings)} (полные: {report.summary()['by_classification'].get('exact_duplicate', 0)}).\n\n"
            + "\n".join(lines),
        )

    def merge_selected(self) -> None:
        ids = self._selected_ids()
        if len(ids) != 2:
            QMessageBox.information(
                self, "Объединение", "Выберите ровно две записи БД одного типа."
            )
            return
        primary, secondary = ids
        answer = QMessageBox.question(
            self, "Объединение записей",
            f"Объединить {secondary} в {primary}? Второстепенная запись будет отключена, "
            "алиасы и недостающие поля перенесены; конфликтующие значения не перезаписываются.",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if answer != QMessageBox.StandardButton.Yes:
            return
        with Session(self.engine) as session:
            try:
                result = merge_db_entries(session, primary, secondary)
                if not result["merged"]:
                    session.rollback()
                    QMessageBox.warning(
                        self, "Объединение",
                        "Обнаружены конфликты полей, требуется ручное редактирование: "
                        + ", ".join(result["conflicts"]),
                    )
                    return
                session.commit()
            except ValueError as exc:
                session.rollback()
                QMessageBox.warning(self, "Объединение", str(exc))
                return
        self._refresh()

    def toggle_selected(self) -> None:
        ids = self._selected_ids()
        if not ids:
            return
        with Session(self.engine) as session:
            for card_id in ids:
                row = session.get(KnowledgeEntry, card_id)
                if row is not None:
                    new_value = not bool(row.enabled)
                else:
                    from triz_dss.infrastructure.models import KnowledgeOverride

                    override = session.get(KnowledgeOverride, card_id)
                    new_value = not bool(override.enabled) if override else False
                set_card_enabled(session, card_id, new_value, note="GUI")
            session.commit()
        self._refresh()

    def make_backup(self) -> None:
        if self.db_path is None:
            return
        try:
            path = backup_database(self.db_path)
        except Exception as exc:  # noqa: BLE001
            QMessageBox.warning(self, "Резервная копия", f"Не удалось создать копию: {exc}")
            return
        QMessageBox.information(self, "Резервная копия", f"Создана резервная копия:\n{path}")

    def restore_backup(self) -> None:
        if self.db_path is None:
            return
        path, _ = QFileDialog.getOpenFileName(
            self, "Выберите резервную копию", str(self.db_path.parent / "backups"),
            "SQLite (*.sqlite3 *.db *.sqlite *.bak);;Все файлы (*)",
        )
        if not path:
            return
        answer = QMessageBox.question(
            self, "Восстановление",
            "Восстановить базу из выбранной копии? Текущие данные будут заменены. "
            "После восстановления закройте и заново откройте приложение.",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if answer != QMessageBox.StandardButton.Yes:
            return
        try:
            restore_database(Path(path), self.db_path)
        except Exception as exc:  # noqa: BLE001
            QMessageBox.warning(self, "Восстановление", f"Не удалось восстановить: {exc}")
            return
        QMessageBox.information(
            self, "Восстановление", "База восстановлена. Перезапустите приложение."
        )

    def show_history(self) -> None:
        with Session(self.engine) as session:
            rows = list(
                session.scalars(
                    select(KnowledgeHistory)
                    .order_by(KnowledgeHistory.id.desc())
                    .limit(80)
                )
            )
        text = "\n".join(
            f"{row.created_at} · {row.entity_id}: {row.action} {row.details or ''}"
            for row in rows
        ) or "История изменений пуста."
        dialog = QDialog(self)
        dialog.setWindowTitle("История изменений знаний")
        dialog.resize(720, 420)
        layout = QVBoxLayout(dialog)
        view = QTextEdit()
        view.setReadOnly(True)
        view.setPlainText(text)
        layout.addWidget(view)
        dialog.exec()

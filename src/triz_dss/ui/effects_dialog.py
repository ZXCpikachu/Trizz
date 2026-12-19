"""Поиск по локальному справочнику физических эффектов."""

from html import escape

from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QPushButton,
    QSplitter,
    QTextBrowser,
    QVBoxLayout,
    QWidget,
)

from triz_dss.infrastructure.effects import ACTIONS, DOMAINS, OBJECTS, Catalog


def _filter(title: str, values: dict[str, str]) -> QComboBox:
    box = QComboBox()
    box.setAccessibleName(title)
    box.addItem(title, "")
    for key, name in sorted(values.items(), key=lambda pair: pair[1]):
        box.addItem(name, key)
    return box


class EffectsDialog(QDialog):
    def __init__(self, parent: QWidget, catalog: Catalog) -> None:
        super().__init__(parent)
        self.setWindowTitle("Физические эффекты")
        self.resize(930, 630)
        self.cards = sorted(catalog.cards, key=lambda card: card.name)
        self.search = QLineEdit()
        self.search.setAccessibleName("Поиск по справочнику")
        self.search.setPlaceholderText("Название, задача или код эффекта")
        self.search.setClearButtonEnabled(True)
        self.action = _filter("Все действия", ACTIONS)
        self.target = _filter("Все объекты", OBJECTS)
        self.reset = QPushButton("Сбросить")
        self.count = QLabel()
        self.original = QCheckBox("Показать оригинал на английском")
        self.results = QListWidget()
        self.results.setAccessibleName("Найденные эффекты")
        self.results.setWordWrap(True)
        self.results.setStyleSheet("""
            QListWidget { background: white; color: #102a45; border: 1px solid #d5e2ef;
                          border-radius: 8px; padding: 4px; }
            QListWidget::item { padding: 7px; border-radius: 5px; }
            QListWidget::item:hover { background: #edf5f9; }
            QListWidget::item:selected { background: #d3efea; color: #064e48; }
        """)
        self.detail = QTextBrowser()
        self.detail.setAccessibleName("Описание эффекта")
        self.detail.setOpenLinks(False)
        layout = QVBoxLayout(self)
        heading = QLabel("Физические эффекты")
        heading.setObjectName("heading")
        layout.addWidget(heading)
        note = QLabel("Справочные сведения. Проверьте применимость к своей задаче. "
                      "Выбор карточки не меняет рейтинг решений.")
        note.setWordWrap(True)
        layout.addWidget(note)
        filters = QHBoxLayout()
        filters.addWidget(self.search, 1)
        for widget in (self.action, self.target, self.reset):
            filters.addWidget(widget)
        layout.addLayout(filters)
        options = QHBoxLayout()
        options.addWidget(self.count)
        options.addStretch()
        options.addWidget(self.original)
        layout.addLayout(options)
        split = QSplitter()
        split.addWidget(self.results)
        split.addWidget(self.detail)
        split.setSizes([310, 580])
        layout.addWidget(split, 1)
        credit = QLabel(f"Open Effects Catalog {catalog.version} · MIT License\n"
                        "© 2026 Truinorva GmbH, TRIZ Consulting Group GmbH and contributors")
        credit.setWordWrap(True)
        layout.addWidget(credit)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
        buttons.button(QDialogButtonBox.StandardButton.Close).setText("Закрыть")
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)
        self.reset.setAutoDefault(False)
        self.search.textChanged.connect(self.refresh)
        self.action.currentIndexChanged.connect(self.refresh)
        self.target.currentIndexChanged.connect(self.refresh)
        self.reset.clicked.connect(self.clear_filters)
        self.results.currentRowChanged.connect(self.show_card)
        self.original.toggled.connect(self.show_card)
        self.refresh()
        self.search.setFocus()

    def clear_filters(self) -> None:
        self.search.clear()
        self.action.setCurrentIndex(0)
        self.target.setCurrentIndex(0)
        self.search.setFocus()

    def refresh(self) -> None:
        self.visible_cards = [
            card for card in self.cards
            if card.matches(self.search.text(), self.action.currentData(), self.target.currentData())
        ]
        self.count.setText(f"Найдено {len(self.visible_cards)} из {len(self.cards)}")
        self.results.clear()
        self.results.addItems([card.name for card in self.visible_cards])
        if self.visible_cards:
            self.results.setCurrentRow(0)
        else:
            self.detail.setPlainText("Совпадений нет. Измените запрос или сбросьте фильтры.")

    def show_card(self) -> None:
        row = self.results.currentRow()
        if row < 0:
            return
        card = self.visible_cards[row]
        parts = [f"<h2>{escape(card.name)}</h2>",
                 f"<p>{escape(DOMAINS[card.domain])} · {escape(card.id)}</p>"]
        for title, text in (("Задача", card.goal), ("Как работает", card.summary),
                            ("Что проверить", card.question)):
            parts.append(f"<p><b>{title}</b><br>{escape(text)}</p>")
        parts.append("<p><b>Функции каталога</b></p><ul>")
        for tag in card.functions:
            action, target = tag.split("|")
            parts.append(f"<li>{ACTIONS[action]} · {OBJECTS[target]}</li>")
        parts.append("</ul>")
        if self.original.isChecked():
            item = card.original
            parts.append(f"<h3>{escape(item.name)}</h3><p>{escape(item.description)}</p>")
            for title, value in (("Пример", item.example), ("Условия", item.conditions),
                                 ("Ограничения", item.limits), ("Побочные эффекты", item.sideEffects)):
                if value:
                    parts.append(f"<p><b>{title}</b><br>{escape(value)}</p>")
        parts.append("<p><b>Источники</b> · адреса можно скопировать</p>")
        parts.extend(f"<p>{escape(str(url))}</p>" for url in card.sources)
        self.detail.setHtml("".join(parts))

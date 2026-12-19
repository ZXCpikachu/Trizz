import json
from importlib.resources import files

import pytest
from PySide6.QtWidgets import QMessageBox, QPushButton

from triz_dss.infrastructure.effects import Catalog, load_catalog
from triz_dss.main import MainWindow
from triz_dss.ui.effects_dialog import EffectsDialog


def test_catalog_release_and_attribution():
    catalog = load_catalog()
    assert len({c.id for c in catalog.cards}) == 61
    assert all(c.status == "reviewed" and c.sources and c.question.endswith("?")
               for c in catalog.cards)
    for name in ("effects_LICENSE.txt", "effects_NOTICE.txt"):
        assert "Truinorva" in files("triz_dss.infrastructure").joinpath("data", name).read_text(
            encoding="utf-8"
        )


@pytest.mark.parametrize("error", ["repeat", "status", "function", "source", "missing"])
def test_invalid_catalog(error):
    data = json.loads(load_catalog().model_dump_json())
    cards = data["cards"]
    if error == "repeat":
        cards[1]["id"] = cards[0]["id"]
    elif error == "status":
        cards[0]["status"] = "unreviewed"
    elif error == "function":
        cards[0]["functions"] = ["hold|unknown"]
    elif error == "source":
        cards[0]["sources"] = ["file:///tmp/file"]
    else:
        cards.pop()
    with pytest.raises(ValueError):
        Catalog.model_validate(data)


def test_search_keeps_action_and_target_paired():
    card = next(c for c in load_catalog().cards if c.id == "acoustic-levitation")
    assert card.matches("ЛЕВИТ акуст", "hold", "liquid")
    assert card.matches("твердое", "orient", "solid")
    assert not card.matches("", "hold", "solid")


def test_effects_from_knowledge_tab(qtbot, monkeypatch):
    window = MainWindow()
    qtbot.addWidget(window)
    window.input.setPlainText("Повысить производительность сервера")
    window.run_analysis()
    qtbot.waitUntil(lambda: not window.background.busy)
    before = window.output.toPlainText()
    window.tabs.setCurrentIndex(3)
    button = next(b for b in window.tabs.currentWidget().findChildren(QPushButton)
                  if b.text() == "Физические эффекты")
    opened = []
    monkeypatch.setattr(EffectsDialog, "exec", lambda dialog: opened.append(dialog))
    button.click()
    dialog = opened[0]
    dialog.show()
    assert dialog.results.count() == 61
    dialog.search.setText("перистальтический насос")
    dialog.action.setCurrentIndex(dialog.action.findData("move"))
    dialog.target.setCurrentIndex(dialog.target.findData("liquid"))
    assert dialog.results.count() == 1
    assert "schlauchpumpe" in dialog.detail.toPlainText()
    assert "https://" in dialog.detail.toPlainText()
    assert not dialog.detail.openExternalLinks()
    assert "This pumping principle" not in dialog.detail.toPlainText()
    dialog.original.click()
    assert "This pumping principle" in dialog.detail.toPlainText()
    dialog.target.setCurrentIndex(dialog.target.findData("gas"))
    assert dialog.results.count() == 0
    assert "Совпадений нет" in dialog.detail.toPlainText()
    dialog.reset.click()
    assert dialog.results.count() == 61
    dialog.close()
    assert window.output.toPlainText() == before


def test_unavailable_effects_do_not_break_window(qtbot, monkeypatch):
    window = MainWindow()
    qtbot.addWidget(window)
    messages = []

    def unavailable():
        raise FileNotFoundError

    monkeypatch.setattr("triz_dss.infrastructure.effects.load_catalog", unavailable)
    monkeypatch.setattr(QMessageBox, "warning", lambda *args: messages.append(args[-1]))
    window.open_effects()
    assert "Не удалось прочитать" in messages[0]

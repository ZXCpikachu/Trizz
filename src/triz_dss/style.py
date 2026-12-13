STYLE = """
#root { background: #f4f7fb; }
QMainWindow { background: #f4f7fb; }
QWidget { color: #12263a; font-family: "Segoe UI"; font-size: 14px; }

#banner { background: #0b1f33; border-radius: 14px; }
#brand { color: #ffffff; font-size: 22px; font-weight: 700; }
#subtitle { color: #b7c9da; font-size: 13px; }
#badge { background: #173b57; color: #d7e7f3; border-radius: 10px;
         padding: 5px 10px; font-size: 11px; font-weight: 600; }

#leftPanel, #taskScroll, #pageScroll { background: transparent; border: none; }
#panel, QTabWidget::pane { background: #ffffff; border: 1px solid #dce5ef; border-radius: 12px; }
#heading { color: #16324a; font-size: 18px; font-weight: 700; }
#hint { color: #5b6b7c; font-size: 12px; }
#status { background: #e7f6f3; color: #0b5e57; padding: 10px 12px;
          border-radius: 8px; font-weight: 600; }
#actionBar { background: transparent; }

QTextEdit, QLineEdit, QComboBox, QDoubleSpinBox, QTableWidget {
    background: #ffffff; border: 1px solid #dce5ef; border-radius: 8px;
    selection-background-color: #0f766e; selection-color: #ffffff; padding: 7px 9px;
}
QTextEdit:read-only { background: #fbfdff; }
QTextEdit:focus, QLineEdit:focus, QComboBox:focus, QDoubleSpinBox:focus {
    border-color: #0f766e;
}
QComboBox QAbstractItemView { background: #ffffff; color: #12263a; padding: 4px; }
QComboBox QLineEdit { padding: 0; border: none; background: transparent; }

QPushButton { background: #e8f0f7; border: 1px solid transparent; border-radius: 8px;
              color: #1b3a57; padding: 8px 14px; font-weight: 600; }
QPushButton:hover { background: #d7e5f1; }
QPushButton:pressed { background: #c9dbea; }
QPushButton#primary { background: #0f766e; color: #ffffff; }
QPushButton#primary:hover { background: #0b5e57; }
QPushButton#primary:pressed { background: #094c46; }
QPushButton:focus { border-color: #2563eb; }
QPushButton:disabled { background: #edf2f7; color: #8a9aad; }

QTabWidget { background: transparent; }
QTabWidget::pane { top: -1px; background: #ffffff; }
QTabBar { background: transparent; qproperty-drawBase: 0; }
QTabBar::tab { background: transparent; color: #5b6b7c; padding: 9px 13px;
               margin-right: 3px; border-radius: 8px; }
QTabBar::tab:selected { background: #e7f3f2; color: #0b5e57; font-weight: 600; }
QTabBar::tab:hover { background: #eef4f8; }
QTabBar::tab:disabled { color: #aab8c6; }

QHeaderView::section { background: #f1f6fb; color: #324a60; padding: 8px;
                       border: none; border-bottom: 1px solid #dce5ef; font-weight: 600; }
QTableWidget { alternate-background-color: #f8fbfe; background: #ffffff; gridline-color: transparent; }
QTableWidget::item { padding: 7px; }
QTableWidget::item:selected { background: #dff1ef; color: #12263a; }

QScrollArea, QScrollArea > QWidget > QWidget { border: none; background: transparent; }
QScrollBar:vertical { background: #eef3f8; width: 12px; margin: 1px; border-radius: 6px; }
QScrollBar::handle:vertical { background: #b8c9d8; border-radius: 5px; min-height: 28px; }
QScrollBar::handle:vertical:hover { background: #93aec5; }
QScrollBar:horizontal { background: transparent; height: 10px; margin: 2px; }
QScrollBar::handle:horizontal { background: #c5d5e3; border-radius: 5px; min-width: 28px; }
QScrollBar::handle:horizontal:hover { background: #a9bfd2; }
QScrollBar::add-line, QScrollBar::sub-line { width: 0; height: 0; }
QScrollBar::add-page, QScrollBar::sub-page { background: transparent; }

QGroupBox { background: #ffffff; border: 1px solid #dce5ef; border-radius: 12px;
            padding: 42px 14px 14px; font-size: 15px; font-weight: 600; color: #16324a; }
QGroupBox::title { subcontrol-origin: border; left: 16px; top: 14px;
                   padding: 0 6px; background: #ffffff; }
QLineEdit, QComboBox, QDoubleSpinBox { min-height: 22px; color: #183753; }

QSplitter::handle { background: #dce5ef; }
QSplitter::handle:horizontal { width: 8px; border-radius: 4px; }
QSplitter::handle:hover { background: #c5d5e3; }

QStatusBar { background: transparent; color: #5b6b7c; border-top: 1px solid #dce5ef;
             font-size: 12px; }
QStatusBar::item { border: none; }
QToolTip { background: #0b1f33; color: #ffffff; border: none; padding: 6px 8px;
           border-radius: 6px; }
"""

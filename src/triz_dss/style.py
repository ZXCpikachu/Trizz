STYLE = """
#root { background: #eef3f8 }
QWidget { color: #172f49; font-size: 14px }
#banner { background: #102b46; border-radius: 14px }
#brand { color: white; font-size: 23px; font-weight: bold }
#subtitle { color: #b6d2e4 }
#panel, QTabWidget::pane { background: white; border: 1px solid #d5e0eb; border-radius: 12px }
#heading { color: #163853; font-weight: bold; font-size: 17px }
#hint { color: #506781 }
#status { background: #def4f0; color: #096259; padding: 9px; border-radius: 7px }
QTextEdit, QLineEdit, QComboBox, QDoubleSpinBox, QTableWidget {
 background: #f7fafc; border: 1px solid #ccd9e5; border-radius: 7px;
 selection-background-color: #166c80; selection-color: white; padding: 6px }
QComboBox QAbstractItemView { background: white; color: #172f49 }
QTextEdit:focus, QLineEdit:focus, QComboBox:focus, QDoubleSpinBox:focus { border-color: #008477 }
QPushButton { background: #e5eef8; border: 1px solid transparent; border-radius: 8px;
 color: #1c4871; padding: 10px 15px; font-weight: bold }
QPushButton:hover { background: #cfe2f5 }
QPushButton#primary { background: #00796e; color: white }
QPushButton#primary:hover { background: #006258 }
QPushButton:focus { border-color: #4ea8ce }
QPushButton:disabled { background: #e6ecf1; color: #73869b }
QTabBar::tab { padding: 11px 10px; color: #506781; border-bottom: 3px solid transparent }
QTabBar::tab:selected { color: #006d64; border-color: #00877a; font-weight: bold }
QHeaderView::section { background: #e5eef8; padding: 6px; border: none }
QTableWidget { alternate-background-color: #edf4fa; background: white }
QScrollArea, QScrollArea > QWidget > QWidget { border: none; background: transparent }

QGroupBox { background: white; border: 1px solid #d5e0eb; border-radius: 12px;
 padding: 41px 9px 10px; font-size: 17px; font-weight: bold; color: #163853 }
QGroupBox::title { subcontrol-origin: border; left: 18px; top: 14px }
QLineEdit, QComboBox, QDoubleSpinBox { min-height: 20px; color: #183753 }
QComboBox QLineEdit { padding: 0; border: none }
QPushButton#primary { min-height: 24px }
QTabWidget::pane { padding: 4px }
"""

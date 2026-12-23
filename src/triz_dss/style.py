"""Централизованная дизайн-система TRIZ DSS (цвета, типографика, отступы и QSS).

Все визуальные константы собраны здесь; интерфейсные модули используют объектные
имена и свойства состояний из этого файла. Размеры заданы в логических пикселях,
поэтому корректно масштабируются Qt при DPI 100–200%. Шрифтовая семья содержит
кроссплатформенный резервный список (Windows Segoe UI, Linux Noto/DejaVu).
"""

from __future__ import annotations

from pathlib import Path
from typing import Final

_ICONS = Path(__file__).resolve().parent / "resources" / "icons"

FONT_FAMILIES: Final[tuple[str, ...]] = (
    "Segoe UI",
    "Noto Sans",
    "DejaVu Sans",
    "Liberation Sans",
    "Arial",
)
FONT_STACK: Final[str] = ", ".join(f'"{name}"' for name in FONT_FAMILIES) + ", sans-serif"

COLORS: Final[dict[str, str]] = {
    "bg": "#f3f6fa",
    "surface": "#ffffff",
    "surface_alt": "#f8fafc",
    "surface_hover": "#eef4f8",
    "border": "#d9e2ec",
    "border_strong": "#bcccdc",
    "text": "#102a43",
    "text_secondary": "#486581",
    "text_muted": "#627d98",
    "primary": "#0f766e",
    "primary_hover": "#0b5e57",
    "primary_pressed": "#094c46",
    "primary_soft": "#e6f4f1",
    "focus": "#2563eb",
    "blue": "#1d4ed8",
    "blue_soft": "#dbeafe",
    "green": "#166534",
    "green_soft": "#dcfce7",
    "yellow": "#92400e",
    "yellow_soft": "#fef3c7",
    "red": "#b91c1c",
    "red_soft": "#fee2e2",
    "gray": "#475569",
    "gray_soft": "#e8eef5",
    "banner": "#0b1f33",
    "banner_soft": "#173b57",
    "banner_text": "#ffffff",
    "banner_muted": "#c6d6e4",
    "disabled_bg": "#edf2f7",
    "disabled_text": "#8a9aad",
}

SPACING: Final[dict[str, int]] = {
    "xs": 4,
    "sm": 8,
    "md": 12,
    "lg": 16,
    "xl": 20,
    "xxl": 24,
}
RADIUS: Final[dict[str, int]] = {"sm": 6, "md": 8, "lg": 12, "pill": 999}
TYPE_SCALE: Final[dict[str, str]] = {
    "caption": "12px",
    "body": "14px",
    "label": "13px",
    "subtitle": "13px",
    "heading": "18px",
    "title": "22px",
}

_FONT = FONT_STACK


def build_stylesheet() -> str:
    """Собрать QSS из токенов дизайн-системы."""
    c = COLORS
    return f"""
/* ---------- Базовые поверхности и типографика ---------- */
#root {{ background: {c['bg']}; }}
QMainWindow {{ background: {c['bg']}; }}
QDialog {{ background: {c['bg']}; }}
QWidget {{ color: {c['text']}; font-family: {_FONT}; font-size: {TYPE_SCALE['body']}; }}
QToolTip {{ background: {c['banner']}; color: {c['banner_text']}; border: none;
            padding: 6px 8px; border-radius: {RADIUS['sm']}px; }}

/* ---------- Верхняя панель ---------- */
#banner {{ background: {c['banner']}; border-radius: {RADIUS['lg']}px; }}
#brand {{ color: {c['banner_text']}; font-size: {TYPE_SCALE['title']}; font-weight: 700; }}
#subtitle {{ color: {c['banner_muted']}; font-size: {TYPE_SCALE['subtitle']}; }}
#badge {{ background: {c['banner_soft']}; color: {c['banner_muted']};
          border-radius: {RADIUS['sm']}px; padding: 5px 10px; font-size: 11px; font-weight: 600; }}
#sidebarToggle {{ background: transparent; color: {c['banner_muted']};
                  border: 1px solid {c['banner_soft']}; border-radius: {RADIUS['sm']}px;
                  padding: 5px 10px; font-weight: 600; }}
#sidebarToggle:hover {{ background: {c['banner_soft']}; color: {c['banner_text']}; }}
QPushButton#bannerAction {{ background: {c['banner_soft']}; color: {c['banner_text']};
                           border: 1px solid {c['banner_soft']}; border-radius: {RADIUS['sm']}px;
                           padding: 6px 12px; font-weight: 600; }}
QPushButton#bannerAction:hover {{ background: #214b6d; }}
QPushButton#bannerAction:pressed {{ background: #2b5d85; }}

/* ---------- Левая панель и факты ---------- */
#leftPanel, #taskScroll, #pageScroll {{ background: transparent; border: none; }}
#questionCard {{ background: {c['surface']}; border: 1px solid {c['border']};
                border-radius: {RADIUS['lg']}px; }}
QToolButton#extraFacts {{ background: transparent; border: none; color: {c['primary']};
                          font-size: {TYPE_SCALE['caption']}; font-weight: 600;
                          padding: 4px 6px; text-align: left; }}
QToolButton#extraFacts:hover {{ color: {c['primary_hover']}; text-decoration: underline; }}
#factCard {{ background: {c['surface_alt']}; border: 1px solid {c['border']};
            border-radius: {RADIUS['md']}px; }}
#factLabel {{ color: {c['text_secondary']}; font-size: {TYPE_SCALE['caption']}; font-weight: 600; }}
#factStatus {{ border-radius: {RADIUS['sm']}px; padding: 2px 8px; font-size: 11px;
              font-weight: 600; }}
#factStatus[state="assumption"] {{ background: {c['yellow_soft']}; color: {c['yellow']}; }}
#factStatus[state="confirmed"] {{ background: {c['green_soft']}; color: {c['green']}; }}
#factStatus[state="unknown"] {{ background: {c['gray_soft']}; color: {c['text_secondary']}; }}
QToolButton#factClear {{ border: none; background: transparent; color: {c['text_muted']};
                        font-size: 17px; padding: 0; }}
QToolButton#factClear:hover {{ color: {c['red']}; background: {c['red_soft']};
                              border-radius: {RADIUS['sm']}px; }}

/* ---------- Карточки, панели, заголовки ---------- */
#panel, QTabWidget::pane {{ background: {c['surface']}; border: 1px solid {c['border']};
                           border-radius: {RADIUS['lg']}px; }}
#heading {{ color: {c['text']}; font-size: {TYPE_SCALE['heading']}; font-weight: 700; }}
#subheading {{ color: {c['text']}; font-size: 15px; font-weight: 700; }}
#hint {{ color: {c['text_muted']}; font-size: {TYPE_SCALE['caption']}; }}
#questionHeader {{ color: {c['text']}; font-size: 15px; font-weight: 700; }}
#clarificationMeta {{ color: {c['text_secondary']}; font-size: {TYPE_SCALE['label']};
                       font-weight: 600; }}
#clarificationNote {{ color: {c['text_secondary']}; font-size: {TYPE_SCALE['label']};
                       background: {c['surface_alt']}; border: 1px solid {c['border']};
                       border-radius: {RADIUS['md']}px; padding: 8px 10px; }}
#clarificationCard {{ background: {c['surface']}; border: 1px solid {c['border']};
                       border-radius: {RADIUS['lg']}px; }}
#clarificationCard:hover {{ border-color: {c['border_strong']}; }}
#clarificationMethod {{ color: {c['text']}; font-size: 14px; font-weight: 700; }}
#clarificationCount {{ background: {c['primary_soft']}; color: {c['primary']};
                        border-radius: {RADIUS['sm']}px; padding: 2px 8px; font-size: 11px;
                        font-weight: 600; }}
#clarificationQuestionRow {{ background: {c['surface_alt']}; border: 1px solid {c['border']};
                             border-radius: {RADIUS['md']}px; }}
#clarificationQuestion {{ color: {c['text']}; font-size: 14px; font-weight: 600; }}
QRadioButton#answerRadio {{ color: {c['text_secondary']}; padding: 4px 10px 4px 6px;
                            border: 1px solid transparent; border-radius: {RADIUS['sm']}px; }}
QRadioButton#answerRadio:hover {{ background: {c['primary_soft']}; color: {c['primary']}; }}
QRadioButton#answerRadio:checked {{ background: {c['primary_soft']}; color: {c['primary']};
                                    border-color: #b7dfd9; font-weight: 700; }}
#questionCategory {{ background: {c['primary_soft']}; color: {c['primary']};
                    border-radius: {RADIUS['sm']}px; padding: 2px 8px; font-size: 11px;
                    font-weight: 600; }}
QProgressBar#questionProgress {{ background: {c['gray_soft']}; border: none;
                                border-radius: 3px; }}
QProgressBar#questionProgress::chunk {{ background: {c['primary']}; border-radius: 3px; }}
#status {{ background: {c['primary_soft']}; color: {c['primary']}; padding: 10px 12px;
          border-radius: {RADIUS['md']}px; font-weight: 600; }}
#status[tone="warning"] {{ background: {c['yellow_soft']}; color: {c['yellow']}; }}
#status[tone="error"] {{ background: {c['red_soft']}; color: {c['red']}; }}
#status[tone="info"] {{ background: {c['blue_soft']}; color: {c['blue']}; }}
#actionBar {{ background: transparent; }}

/* ---------- Сводка результатов ---------- */
#summaryStrip {{ background: transparent; }}
#statCard {{ background: {c['surface']}; border: 1px solid {c['border']};
            border-radius: {RADIUS['md']}px; }}
#statCard[tone="green"] {{ border-color: #a7d7b0; background: #f4fbf5; }}
#statCard[tone="yellow"] {{ border-color: #f1d08a; background: #fffaf0; }}
#statCard[tone="red"] {{ border-color: #e7a6a6; background: #fff5f5; }}
#statCard[tone="blue"] {{ border-color: #b3cdf5; background: #f5f8ff; }}
#statLabel {{ color: {c['text_muted']}; font-size: 11px; font-weight: 600; }}
#statValue {{ color: {c['text']}; font-size: 17px; font-weight: 700; }}
#statNote {{ color: {c['text_secondary']}; font-size: {TYPE_SCALE['caption']}; }}
#technicalBox {{ background: {c['surface_alt']}; border: 1px solid {c['border']};
                border-radius: {RADIUS['md']}px; }}
#statusBadge {{ border-radius: {RADIUS['sm']}px; padding: 2px 8px; font-size: 11px;
               font-weight: 700; }}
#statusBadge[state="green"] {{ background: {c['green_soft']}; color: {c['green']}; }}
#statusBadge[state="yellow"] {{ background: {c['yellow_soft']}; color: {c['yellow']}; }}
#statusBadge[state="red"] {{ background: {c['red_soft']}; color: {c['red']}; }}
#statusBadge[state="blue"] {{ background: {c['blue_soft']}; color: {c['blue']}; }}
#statusBadge[state="gray"] {{ background: {c['gray_soft']}; color: {c['text_secondary']}; }}
#hardwareSummary {{ background: {c['surface_alt']}; border: 1px solid {c['border']};
                   border-radius: {RADIUS['md']}px; padding: 10px 12px; font-weight: 600; }}
#hardwareDetail {{ color: {c['text_secondary']}; font-size: {TYPE_SCALE['caption']}; }}
#methodBrief {{ color: {c['text_secondary']}; font-size: {TYPE_SCALE['label']}; }}
QTabWidget#methodDetailsTabs::pane {{ background: transparent; border: 1px solid {c['border']};
                                      border-radius: {RADIUS['md']}px; }}
QTabWidget#methodDetailsTabs QTabBar::tab {{ padding: 6px 10px; font-size: 12px; }}
#detailCard {{ background: {c['surface_alt']}; border: 1px solid {c['border']};
              border-radius: {RADIUS['md']}px; }}
#detailText {{ color: {c['text']}; font-size: 13px; }}
QToolButton#detailToggle {{ background: transparent; border: none; color: {c['primary']};
                            font-size: 13px; font-weight: 600; padding: 5px 4px;
                            text-align: left; }}
QToolButton#detailToggle:hover {{ color: {c['primary_hover']}; text-decoration: underline; }}

/* ---------- Поля ввода и выпадающие списки ---------- */
QTextEdit, QLineEdit, QComboBox, QDoubleSpinBox, QSpinBox, QTableWidget {{
    background: {c['surface']}; border: 1px solid {c['border']}; border-radius: {RADIUS['md']}px;
    selection-background-color: {c['primary']}; selection-color: #ffffff; padding: 6px 8px;
}}
QTextEdit:read-only {{ background: #fbfdff; }}
QTextEdit:focus, QLineEdit:focus, QComboBox:focus, QDoubleSpinBox:focus, QSpinBox:focus {{
    border-color: {c['focus']};
}}
QLineEdit:disabled, QTextEdit:disabled, QComboBox:disabled, QDoubleSpinBox:disabled {{
    background: {c['disabled_bg']}; color: {c['disabled_text']};
}}
QLineEdit {{ min-height: 20px; color: {c['text']}; }}
QComboBox {{ padding-right: 30px; min-height: 20px; color: {c['text']}; }}
QComboBox QAbstractItemView {{ background: {c['surface']}; color: {c['text']}; padding: 4px;
                              border: 1px solid {c['border']}; border-radius: {RADIUS['md']}px;
                              selection-background-color: {c['primary_soft']};
                              selection-color: {c['primary']}; }}
QComboBox QAbstractItemView::item {{ min-height: 28px; padding: 4px 8px; }}
QComboBox QLineEdit {{ padding: 0; border: none; background: transparent; }}
QComboBox::drop-down {{ subcontrol-origin: padding; subcontrol-position: top right;
                       width: 28px; border-left: 1px solid {c['border']}; background: #f1f6fb;
                       border-top-right-radius: {RADIUS['md']}px;
                       border-bottom-right-radius: {RADIUS['md']}px; }}
QComboBox::drop-down:hover {{ background: #e3eef7; }}
QComboBox::drop-down:pressed {{ background: #d7e5f1; }}
QComboBox::down-arrow {{ image: url("__CHEVRON_DOWN__"); width: 12px; height: 12px; }}

QDoubleSpinBox, QSpinBox {{ padding-right: 30px; }}
QDoubleSpinBox::up-button, QSpinBox::up-button,
QDoubleSpinBox::down-button, QSpinBox::down-button {{
    subcontrol-origin: border; width: 24px; background: #f1f6fb;
    border-left: 1px solid {c['border']};
}}
QDoubleSpinBox::up-button, QSpinBox::up-button {{
    subcontrol-position: top right; border-bottom: 1px solid {c['border']};
    border-top-right-radius: {RADIUS['md']}px;
}}
QDoubleSpinBox::down-button, QSpinBox::down-button {{
    subcontrol-position: bottom right; border-bottom-right-radius: {RADIUS['md']}px;
}}
QDoubleSpinBox::up-button:hover, QSpinBox::up-button:hover,
QDoubleSpinBox::down-button:hover, QSpinBox::down-button:hover {{ background: #e3eef7; }}
QDoubleSpinBox::up-button:pressed, QSpinBox::up-button:pressed,
QDoubleSpinBox::down-button:pressed, QSpinBox::down-button:pressed {{ background: #d7e5f1; }}
QDoubleSpinBox::up-arrow, QSpinBox::up-arrow {{
    image: url("__CHEVRON_UP__"); width: 9px; height: 9px;
}}
QDoubleSpinBox::down-arrow, QSpinBox::down-arrow {{
    image: url("__CHEVRON_DOWN__"); width: 9px; height: 9px;
}}

/* ---------- Кнопки ---------- */
QPushButton {{ background: #e8f0f7; border: 1px solid transparent; border-radius: {RADIUS['md']}px;
              color: #1b3a57; padding: 7px 14px; font-weight: 600; min-height: 20px; }}
QPushButton:hover {{ background: #d7e5f1; }}
QPushButton:pressed {{ background: #c9dbea; }}
QPushButton#primary, QPushButton[variant="primary"] {{ background: {c['primary']};
                                                       color: #ffffff; }}
QPushButton#primary:hover, QPushButton[variant="primary"]:hover {{ background: {c['primary_hover']}; }}
QPushButton#primary:pressed, QPushButton[variant="primary"]:pressed {{
    background: {c['primary_pressed']};
}}
QPushButton[variant="secondary"] {{ background: transparent; border: 1px solid {c['border_strong']};
                                   color: {c['primary']}; }}
QPushButton[variant="secondary"]:hover {{ background: {c['primary_soft']}; }}
QPushButton[variant="ghost"] {{ background: transparent; border: none; color: {c['primary']};
                               padding: 5px 8px; }}
QPushButton[variant="ghost"]:hover {{ background: {c['primary_soft']}; }}
QPushButton[variant="danger"] {{ background: {c['red_soft']}; color: {c['red']};
                                border: 1px solid #f3b4b4; }}
QPushButton[variant="danger"]:hover {{ background: #fecaca; }}
QPushButton:focus {{ border-color: {c['focus']}; }}
QPushButton:disabled {{ background: {c['disabled_bg']}; color: {c['disabled_text']};
                        border-color: transparent; }}
QCheckBox, QRadioButton {{ spacing: 7px; color: {c['text']}; }}
QCheckBox:disabled, QRadioButton:disabled {{ color: {c['disabled_text']}; }}
QCheckBox::indicator, QRadioButton::indicator {{ width: 16px; height: 16px; }}
QCheckBox::indicator {{
    background: {c['surface']}; border: 1.5px solid {c['border_strong']};
    border-radius: 4px;
}}
QCheckBox::indicator:hover {{ border-color: {c['primary']}; }}
QCheckBox::indicator:checked {{
    background: {c['primary']}; border-color: {c['primary']};
    image: url("__CHECK__");
}}
QCheckBox::indicator:checked:hover {{ background: {c['primary_hover']};
                                     border-color: {c['primary_hover']}; }}
QCheckBox::indicator:disabled {{ background: {c['disabled_bg']};
                                 border-color: {c['border']}; }}
QCheckBox::indicator:checked:disabled {{ background: #9db4c0; border-color: #9db4c0;
                                        image: url("__CHECK__"); }}
QRadioButton::indicator {{
    background: transparent; border: none;
    image: url("__RADIO_OFF__");
}}
QRadioButton::indicator:checked {{ image: url("__RADIO_ON__"); }}
QRadioButton::indicator:disabled {{ image: url("__RADIO_OFF_DISABLED__"); }}

/* ---------- Вкладки ---------- */
QTabWidget {{ background: transparent; }}
QTabWidget::pane {{ top: -1px; background: {c['surface']}; }}
QTabBar {{ background: transparent; qproperty-drawBase: 0; }}
QTabBar::tab {{ background: transparent; color: {c['text_secondary']}; padding: 8px 13px;
               margin-right: 3px; border-radius: {RADIUS['md']}px; }}
QTabBar::tab:selected {{ background: {c['primary_soft']}; color: {c['primary']}; font-weight: 600; }}
QTabBar::tab:hover {{ background: {c['surface_hover']}; }}
QTabBar::tab:disabled {{ color: #aab8c6; }}

/* ---------- Таблицы и заголовки ---------- */
QHeaderView::section {{ background: #f1f6fb; color: {c['text_secondary']}; padding: 7px 8px;
                       border: none; border-bottom: 1px solid {c['border']}; font-weight: 600; }}
QTableWidget {{ alternate-background-color: {c['surface_alt']}; background: {c['surface']};
               gridline-color: transparent; }}
QTableWidget::item {{ padding: 6px; }}
QTableWidget::item:selected {{ background: #dff1ef; color: {c['text']}; }}
QTableCornerButton::section {{ background: #f1f6fb; border: none; }}
QTableWidget#comparisonTable {{ background: {c['surface']}; border: 1px solid {c['border']};
                                border-radius: {RADIUS['md']}px; }}

/* ---------- Прокрутка ---------- */
QScrollArea, QScrollArea > QWidget > QWidget {{ border: none; background: transparent; }}
QScrollBar:vertical {{ background: #eef3f8; width: 12px; margin: 1px; border-radius: 6px; }}
QScrollBar::handle:vertical {{ background: #b8c9d8; border-radius: 5px; min-height: 28px; }}
QScrollBar::handle:vertical:hover {{ background: #93aec5; }}
QScrollBar:horizontal {{ background: transparent; height: 10px; margin: 2px; }}
QScrollBar::handle:horizontal {{ background: #c5d5e3; border-radius: 5px; min-width: 28px; }}
QScrollBar::handle:horizontal:hover {{ background: #a9bfd2; }}
QScrollBar::add-line, QScrollBar::sub-line {{ width: 0; height: 0; }}
QScrollBar::add-page, QScrollBar::sub-page {{ background: transparent; }}

/* ---------- Группы и разделители ---------- */
QGroupBox {{ background: {c['surface']}; border: 1px solid {c['border']};
            border-radius: {RADIUS['lg']}px; padding: 40px 14px 14px;
            font-size: 15px; font-weight: 600; color: {c['text']}; margin-top: 2px; }}
QGroupBox::title {{ subcontrol-origin: border; left: 16px; top: 12px; padding: 0 6px;
                   background: {c['surface']}; }}
QGroupBox[compact="true"] {{ padding: 34px 12px 10px; background: {c['surface_alt']}; }}
QSplitter::handle {{ background: {c['border']}; }}
QSplitter::handle:horizontal {{ width: 8px; border-radius: 4px; }}
QSplitter::handle:hover {{ background: {c['border_strong']}; }}
QStatusBar {{ background: transparent; color: {c['text_muted']};
             border-top: 1px solid {c['border']}; font-size: 12px; }}
QStatusBar::item {{ border: none; }}
QMenu {{ background: {c['surface']}; color: {c['text']}; border: 1px solid {c['border']};
        padding: 4px; }}
QMenu::item {{ padding: 6px 12px; border-radius: {RADIUS['sm']}px; }}
QMenu::item:selected {{ background: {c['primary_soft']}; color: {c['primary']}; }}

/* ---------- Прогресс и служебные индикаторы ---------- */
QProgressBar {{ background: {c['gray_soft']}; border: none; border-radius: {RADIUS['sm']}px;
               text-align: center; color: {c['text_secondary']}; min-height: 16px; }}
QProgressBar::chunk {{ background: {c['primary']}; border-radius: {RADIUS['sm']}px; }}
#nodeAlert {{ background: {c['yellow_soft']}; color: {c['yellow']}; padding: 8px 10px;
             border-radius: {RADIUS['md']}px; }}
#nodeAlert[tone="error"] {{ background: {c['red_soft']}; color: {c['red']}; }}
#nodeAlert[tone="ok"] {{ background: {c['green_soft']}; color: {c['green']}; }}
"""


STYLE = (build_stylesheet()
         .replace("__CHEVRON_DOWN__", (_ICONS / "chevron-down.svg").as_posix())
         .replace("__CHEVRON_UP__", (_ICONS / "chevron-up.svg").as_posix())
         .replace("__CHECK__", (_ICONS / "check.svg").as_posix())
         .replace("__RADIO_OFF__", (_ICONS / "radio-unchecked.svg").as_posix())
         .replace("__RADIO_ON__", (_ICONS / "radio-checked.svg").as_posix())
         .replace("__RADIO_OFF_DISABLED__",
                  (_ICONS / "radio-unchecked-disabled.svg").as_posix()))


def apply_theme(app: object) -> None:
    """Применить единый стиль, Fusion и кроссплатформенный шрифт к QApplication."""
    from PySide6.QtGui import QFont, QFontDatabase
    from PySide6.QtWidgets import QApplication

    if not isinstance(app, QApplication):
        return
    app.setStyle("Fusion")
    available = set(QFontDatabase.families())
    family = next((name for name in FONT_FAMILIES if name in available), None)
    font = QFont(family) if family else QFont()
    if family is None:
        font.setStyleHint(QFont.StyleHint.SansSerif)
    font.setPointSize(10)
    app.setFont(font)
    app.setStyleSheet(STYLE)

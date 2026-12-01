# -*- coding: utf-8 -*-
"""Bảng màu và QSS theo phong cách Andes Workbench gốc (cổ điển, rõ nét)."""

# Tông màu xanh-xám đặc trưng thanh trên & khung Tutor của Andes3/Andes2
CHROME_BG = "#D8E4F0"
CHROME_DARK = "#B8C9DC"
STRIP_BG = "#ECEFF4"
BG = "#E6ECF2"
PANEL = "#FFFFFF"
BORDER = "#A9B8C9"
SUBTLE_BORDER = "#CDD7E2"
TEXT = "#141A24"
MUTED = "#516075"
ACCENT = "#1D5FB8"
ACCENT_DARK = "#164A91"
CORRECT = "#0B8A3E"
INCORRECT = "#C92A2A"
WARN = "#B4690E"


def build_qss(font_size: int = 13) -> str:
    return f"""
* {{
    font-family: "Segoe UI", Arial, sans-serif;
    font-size: {font_size}px;
    color: {TEXT};
}}
QMainWindow, QDialog {{
    background: {BG};
}}
QWidget#Central {{
    background: {BG};
}}
QMenuBar {{
    background: {CHROME_BG};
    border-bottom: 1px solid {BORDER};
    padding: 1px 4px;
}}
QMenuBar::item {{
    background: transparent;
    padding: 4px 10px;
}}
QMenuBar::item:selected {{
    background: #C4D6E8;
    border-radius: 3px;
}}
QMenu {{
    background: {PANEL};
    border: 1px solid {BORDER};
    padding: 4px;
}}
QMenu::item {{
    padding: 5px 22px 5px 12px;
}}
QMenu::item:selected {{
    background: #D8E6F7;
    color: {TEXT};
}}
QFrame#AndesTopBar {{
    background: {CHROME_BG};
    border-bottom: 1px solid {BORDER};
}}
QLabel#ProblemCodeBadge {{
    font-family: "Consolas", "Courier New", monospace;
    font-size: {font_size + 2}px;
    font-weight: 700;
    color: #111827;
    padding: 2px 6px;
}}
QLabel#ModeBadgeManual {{
    background: #EEF2F6;
    border: 1px solid {BORDER};
    border-radius: 3px;
    padding: 2px 8px;
    color: {MUTED};
    font-size: {max(11, font_size - 1)}px;
}}
QLabel#ModeBadgeInstant {{
    background: #E3F6EA;
    border: 1px solid #68B886;
    border-radius: 3px;
    padding: 2px 8px;
    color: {CORRECT};
    font-weight: 600;
    font-size: {max(11, font_size - 1)}px;
}}
QToolBar#AndesToolStrip {{
    background: {STRIP_BG};
    border-right: 1px solid {BORDER};
    spacing: 4px;
    padding: 6px 5px;
}}
QToolBar#AndesToolStrip QToolButton {{
    background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #FFFFFF, stop:1 #E3E7EE);
    border: 1px solid #A7B4C4;
    border-radius: 4px;
    padding: 4px;
    min-width: 34px;
    min-height: 32px;
}}
QToolBar#AndesToolStrip QToolButton:hover {{
    background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #FFFFFF, stop:1 #D5E4F5);
    border: 1px solid {ACCENT};
}}
QToolBar#AndesToolStrip QToolButton:checked {{
    background: #C7DDF6;
    border: 2px solid {ACCENT};
}}
QPushButton {{
    background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #FFFFFF, stop:1 #E5E9F0);
    border: 1px solid #9AA9BC;
    border-radius: 4px;
    padding: 5px 12px;
    color: {TEXT};
}}
QPushButton:hover {{
    background: #DCE8F7;
    border-color: {ACCENT};
}}
QPushButton:pressed {{
    background: #C5D9F1;
}}
QPushButton#SubmitButton {{
    background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #F6F9FC, stop:1 #DCE5F0);
    border: 1px solid #6F86A1;
    font-weight: 700;
    padding: 5px 16px;
}}
QPushButton#SubmitButton:hover {{
    background: #CEE0F5;
    border-color: {ACCENT};
}}
QPushButton#PrimaryButton {{
    background: {ACCENT};
    border: 1px solid {ACCENT_DARK};
    color: #FFFFFF;
    font-weight: 600;
    padding: 6px 14px;
}}
QPushButton#PrimaryButton:hover {{
    background: {ACCENT_DARK};
}}
QPushButton#SymbolBtn {{
    padding: 2px 7px;
    min-width: 24px;
    font-size: {max(11, font_size - 1)}px;
}}
QFrame#PaneFrame {{
    background: {PANEL};
    border: 1px solid {BORDER};
}}
QFrame#PaneHeader {{
    background: {CHROME_BG};
    border-bottom: 1px solid {BORDER};
}}
QLabel#PaneHeaderTitle {{
    font-weight: 700;
    color: #162233;
}}
QLabel#ScoreLabel {{
    font-weight: 700;
    color: #162233;
}}
QFrame#StatementBox {{
    background: #FAFCFF;
    border-bottom: 1px solid {SUBTLE_BORDER};
}}
QLabel#ProblemTitle {{
    font-size: {font_size + 1}px;
    font-weight: 700;
    color: #10243E;
}}
QLabel#Muted {{
    color: {MUTED};
    font-size: {max(11, font_size - 1)}px;
}}
QLineEdit, QSpinBox, QDoubleSpinBox, QComboBox, QTextEdit, QPlainTextEdit {{
    background: {PANEL};
    border: 1px solid {BORDER};
    border-radius: 3px;
    padding: 4px 7px;
    selection-background-color: #BDD6F6;
}}
QLineEdit:focus, QSpinBox:focus, QDoubleSpinBox:focus, QComboBox:focus, QTextEdit:focus {{
    border: 1px solid {ACCENT};
}}
QTextBrowser {{
    background: {PANEL};
    border: none;
    padding: 6px;
}}
QTableWidget {{
    background: {PANEL};
    border: none;
    gridline-color: #E2E8F0;
}}
QHeaderView::section {{
    background: #EEF3F8;
    border: none;
    border-right: 1px solid {SUBTLE_BORDER};
    border-bottom: 1px solid {BORDER};
    padding: 4px 6px;
    font-weight: 600;
}}
QProgressBar {{
    background: #E6ECF2;
    border: 1px solid {SUBTLE_BORDER};
    border-radius: 3px;
    max-height: 10px;
    min-height: 10px;
}}
QProgressBar::chunk {{
    background: {ACCENT};
}}
QSplitter::handle {{
    background: {CHROME_DARK};
}}
QStatusBar {{
    background: {CHROME_BG};
    border-top: 1px solid {BORDER};
}}
"""


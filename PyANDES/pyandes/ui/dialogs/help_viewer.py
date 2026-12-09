# -*- coding: utf-8 -*-
"""Hộp thoại xem tài liệu dự án trong ứng dụng (KB spec, glossary, catalog, hướng dẫn).

Cho phép người dùng đọc trực tiếp các tệp `docs/*.md` mà không cần mở trình soạn thảo ngoài.
"""
from __future__ import annotations

from pathlib import Path
from typing import List, Optional, Tuple

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (
    QDialog,
    QDialogButtonBox,
    QHBoxLayout,
    QListWidget,
    QListWidgetItem,
    QTextBrowser,
    QVBoxLayout,
)

from ...core.i18n import tr

# Các tài liệu hiển thị, theo thứ tự ưu tiên; khóa i18n cho tên hiển thị.
_DOCS: List[Tuple[str, str]] = [
    ("GLOSSARY.md", "dlg.help.doc.glossary"),
    ("KB_CATALOG.md", "dlg.help.doc.catalog"),
    ("RULE_AUTHORING_GUIDE.md", "dlg.help.doc.authoring"),
    ("KNOWLEDGE_BASE_SPEC.md", "dlg.help.doc.spec"),
    ("ANDES_MAPPING.md", "dlg.help.doc.mapping"),
    ("KB_CHANGELOG.md", "dlg.help.doc.changelog"),
]


def default_docs_dir() -> Path:
    """Thư mục `docs/` của dự án PyANDES (…/PyANDES/docs)."""
    return Path(__file__).resolve().parents[3] / "docs"


class HelpViewerDialog(QDialog):
    """Trình xem tài liệu: danh sách bên trái, nội dung markdown bên phải."""

    def __init__(self, parent=None, docs_dir: Optional[Path] = None) -> None:
        super().__init__(parent)
        self.setWindowTitle(tr("dlg.help.title"))
        self.resize(900, 640)
        self._dir = Path(docs_dir) if docs_dir else default_docs_dir()

        root = QVBoxLayout(self)
        row = QHBoxLayout()

        self.list = QListWidget()
        self.list.setFixedWidth(250)
        self.viewer = QTextBrowser()
        self.viewer.setOpenExternalLinks(False)
        row.addWidget(self.list)
        row.addWidget(self.viewer, 1)
        root.addLayout(row, 1)

        self._items: List[QListWidgetItem] = []
        for filename, key in _DOCS:
            path = self._dir / filename
            if path.exists():
                item = QListWidgetItem(tr(key))
                item.setData(Qt.ItemDataRole.UserRole, str(path))
                self.list.addItem(item)
                self._items.append(item)

        self.list.currentItemChanged.connect(self._show_item)
        if self._items:
            self.list.setCurrentItem(self._items[0])
        else:
            self.viewer.setPlainText(tr("dlg.help.empty"))

        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
        buttons.rejected.connect(self.reject)
        buttons.accepted.connect(self.accept)
        root.addWidget(buttons)

    def _show_item(self, current: Optional[QListWidgetItem], _previous=None) -> None:
        if current is None:
            return
        path = Path(str(current.data(Qt.ItemDataRole.UserRole)))
        try:
            text = path.read_text(encoding="utf-8")
        except Exception:
            text = tr("dlg.help.read_error")
        self.viewer.setMarkdown(text)
# -*- coding: utf-8 -*-
"""Hộp thoại Tra cứu Vật lý (Nguyên lý, Đại lượng, Đơn vị, Hằng số)."""
from __future__ import annotations

from PyQt6.QtWidgets import (
    QAbstractItemView,
    QDialog,
    QDialogButtonBox,
    QHeaderView,
    QLabel,
    QLineEdit,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
)

from ...core.i18n import tr
from .common import _localize_button_box

class CatalogDialog(QDialog):
    def __init__(self, title: str, headers, rows, parent=None) -> None:
        super().__init__(parent)
        self.setWindowTitle(tr("dlg.catalog.title", section=title))
        self.setModal(True)
        self.resize(740, 430)

        layout = QVBoxLayout(self)
        hint = QLabel(tr("dlg.catalog.hint"))
        hint.setObjectName("Muted")
        layout.addWidget(hint)

        self.search = QLineEdit()
        self.search.setPlaceholderText(tr("dlg.catalog.search_placeholder"))
        self.search.textChanged.connect(self._apply_filter)
        layout.addWidget(self.search)

        table = QTableWidget(len(rows), len(headers))
        self._table = table
        table.setHorizontalHeaderLabels(list(headers))
        table.verticalHeader().setVisible(False)
        table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        table.setAlternatingRowColors(True)
        for r, row in enumerate(rows):
            for c, val in enumerate(row):
                table.setItem(r, c, QTableWidgetItem(str(val)))
        table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        layout.addWidget(table, 1)

        buttons = _localize_button_box(
            QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
        )
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def _apply_filter(self, text: str) -> None:
        """Lọc bảng tra cứu theo từ khóa (tìm trong mọi ô)."""
        needle = (text or "").strip().lower()
        for r in range(self._table.rowCount()):
            if not needle:
                self._table.setRowHidden(r, False)
                continue
            visible = False
            for c in range(self._table.columnCount()):
                item = self._table.item(r, c)
                if item is not None and needle in item.text().lower():
                    visible = True
                    break
            self._table.setRowHidden(r, not visible)

# -*- coding: utf-8 -*-
"""Hộp thoại Thư viện Bài tập (tìm kiếm, lọc chủ đề, xem trước đề bài)."""
from __future__ import annotations

from typing import List, Optional, Set

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QColor
from PyQt6.QtWidgets import (
    QAbstractItemView,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QTableWidget,
    QTableWidgetItem,
    QTextEdit,
    QVBoxLayout,
)

from ...core.i18n import tr
from ...core.protocol import ProblemSummary
from .. import theme
from .common import _localize_button_box

class ProblemBrowserDialog(QDialog):
    def __init__(
        self,
        summaries: List[ProblemSummary],
        solved_ids: Set[str],
        current_id: str,
        parent=None,
    ) -> None:
        super().__init__(parent)
        self.setWindowTitle(tr("dlg.browser.title"))
        self.setModal(True)
        self.resize(760, 440)
        self._summaries = summaries
        self._selected_id: Optional[str] = current_id
        self._solved_ids = solved_ids

        layout = QVBoxLayout(self)

        top = QHBoxLayout()
        self.search_edit = QLineEdit()
        self.search_edit.setPlaceholderText(tr("dlg.browser.search_ph"))
        self.search_edit.textChanged.connect(self._filter)
        top.addWidget(QLabel(tr("dlg.browser.filter")))
        top.addWidget(self.search_edit, 1)
        layout.addLayout(top)

        self.table = QTableWidget(0, 5)
        self.table.setHorizontalHeaderLabels([
            tr("dlg.browser.col.id"),
            tr("dlg.browser.col.title"),
            tr("dlg.browser.col.topic"),
            tr("dlg.browser.col.diff"),
            tr("dlg.browser.col.status"),
        ])
        self.table.verticalHeader().setVisible(False)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        self.table.itemSelectionChanged.connect(self._on_select)
        self.table.cellDoubleClicked.connect(lambda _r, _c: self.accept())
        layout.addWidget(self.table, 1)

        self.preview_lbl = QLabel("")
        self.preview_lbl.setWordWrap(True)
        self.preview_lbl.setObjectName("Muted")
        layout.addWidget(self.preview_lbl)

        buttons = _localize_button_box(
            QDialogButtonBox(
                QDialogButtonBox.StandardButton.Open | QDialogButtonBox.StandardButton.Cancel
            )
        )
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

        self._filter("")

    def _filter(self, keyword: str) -> None:
        kw = keyword.strip().lower()
        filtered = [
            s
            for s in self._summaries
            if not kw
            or kw in s.id.lower()
            or kw in s.title.lower()
            or kw in s.topic.lower()
        ]
        self._filtered = filtered
        self.table.setRowCount(len(filtered))
        for r, s in enumerate(filtered):
            status = (
                tr("dlg.browser.status.done")
                if s.id in self._solved_ids
                else tr("dlg.browser.status.todo")
            )
            for c, val in enumerate([s.id, s.title, s.topic, s.difficulty, status]):
                item = QTableWidgetItem(val)
                if c == 4 and s.id in self._solved_ids:
                    item.setForeground(QColor(theme.CORRECT))
                self.table.setItem(r, c, item)
        if filtered:
            self.table.selectRow(0)

    def _on_select(self) -> None:
        row = self.table.currentRow()
        if 0 <= row < len(self._filtered):
            s = self._filtered[row]
            self._selected_id = s.id
            self.preview_lbl.setText(tr("dlg.browser.preview", statement=s.statement))

    def selected_problem_id(self) -> Optional[str]:
        return self._selected_id

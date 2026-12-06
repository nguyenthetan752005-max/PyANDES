# -*- coding: utf-8 -*-
"""Hộp thoại Lịch sử & Tiến trình học tập (đọc từ SQLite)."""
from __future__ import annotations

from typing import List, Optional

from PyQt6.QtGui import QColor
from PyQt6.QtWidgets import (
    QAbstractItemView,
    QDialog,
    QDialogButtonBox,
    QHeaderView,
    QLabel,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
)

from ...core.i18n import i18n, tr
from ...core.protocol import HistoryRecord
from ...storage.problem_repo import ProblemRepository
from .. import theme
from .common import _localize_button_box

class HistoryDialog(QDialog):
    def __init__(
        self,
        records: List[HistoryRecord],
        topic_avgs: dict,
        problem_repo: Optional[ProblemRepository] = None,
        parent=None,
    ) -> None:
        super().__init__(parent)
        self.setWindowTitle(tr("dlg.history.title"))
        self.setModal(True)
        self.resize(780, 440)

        lang = i18n.language()

        def _loc_title_topic(rec: HistoryRecord) -> tuple[str, str]:
            if problem_repo is not None:
                try:
                    p = problem_repo.get(rec.problem_id)
                    if p.id == rec.problem_id:
                        return p.get_title(lang), p.get_topic(lang)
                except Exception:
                    pass
            return rec.problem_title, rec.topic

        layout = QVBoxLayout(self)

        # Tính lại trung bình theo chủ đề đã dịch theo ngôn ngữ hiện tại
        loc_scores: dict[str, list[int]] = {}
        for rec in records:
            _t, top = _loc_title_topic(rec)
            loc_scores.setdefault(top, []).append(rec.score_percent)

        if loc_scores:
            summary = "  |  ".join(
                f"{topic}: {int(round(sum(vals) / len(vals)))}%"
                for topic, vals in loc_scores.items()
            )
            lbl = QLabel(tr("dlg.history.avg", summary=summary))
            lbl.setStyleSheet("font-weight: 600;")
            layout.addWidget(lbl)
        elif topic_avgs:
            summary = "  |  ".join(
                f"{topic}: {int(round(val * 100))}%"
                for topic, val in topic_avgs.items()
            )
            lbl = QLabel(tr("dlg.history.avg", summary=summary))
            lbl.setStyleSheet("font-weight: 600;")
            layout.addWidget(lbl)
        else:
            lbl = QLabel(tr("dlg.history.empty"))
            lbl.setObjectName("Muted")
            layout.addWidget(lbl)

        table = QTableWidget(len(records), 7)
        table.setHorizontalHeaderLabels([
            tr("dlg.history.col.time"),
            tr("dlg.history.col.problem"),
            tr("dlg.history.col.topic"),
            tr("dlg.history.col.score"),
            tr("dlg.history.col.result"),
            tr("dlg.history.col.hints"),
            tr("dlg.history.col.elapsed"),
        ])
        table.verticalHeader().setVisible(False)
        table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        table.setAlternatingRowColors(True)

        for r, rec in enumerate(records):
            m, s = divmod(rec.elapsed_sec, 60)
            loc_title, loc_topic = _loc_title_topic(rec)
            vals = [
                rec.timestamp,
                f"{loc_title} ({rec.problem_id})",
                loc_topic,
                f"{rec.score_percent}%",
                tr("dlg.history.solved") if rec.solved else tr("dlg.history.unsolved"),
                str(rec.hints_used),
                f"{m:02d}:{s:02d}",
            ]
            for c, val in enumerate(vals):
                item = QTableWidgetItem(val)
                if c == 4:
                    item.setForeground(
                        QColor(theme.CORRECT if rec.solved else theme.INCORRECT)
                    )
                table.setItem(r, c, item)

        table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        layout.addWidget(table, 1)

        buttons = _localize_button_box(
            QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
        )
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

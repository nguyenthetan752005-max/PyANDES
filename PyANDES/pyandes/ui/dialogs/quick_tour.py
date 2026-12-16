# -*- coding: utf-8 -*-
"""Hộp thoại "Hướng dẫn nhanh" — dẫn quy trình giải một bài tập trong PyAndes.

Giải quyết điểm yếu "khó tiếp cận": hiển thị 6 bước cốt lõi (mở bài → đọc đề →
lập phương trình → vẽ vectơ nếu có → nhập đáp số → kiểm tra/gợi ý).
"""
from __future__ import annotations

from PyQt6.QtWidgets import QDialog, QDialogButtonBox, QTextBrowser, QVBoxLayout

from ...core.i18n import tr

_TOUR_STEPS = 6


class QuickTourDialog(QDialog):
    """Trình bày tuần tự các bước giải bài; chỉ để đọc, có nút Đóng."""

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setWindowTitle(tr("dlg.tour.title"))
        self.resize(560, 470)

        root = QVBoxLayout(self)
        self.viewer = QTextBrowser()
        self.viewer.setOpenExternalLinks(False)
        root.addWidget(self.viewer, 1)

        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
        buttons.rejected.connect(self.reject)
        buttons.accepted.connect(self.accept)
        root.addWidget(buttons)

        self._render()

    def _render(self) -> None:
        steps = [tr(f"dlg.tour.step{i}") for i in range(1, _TOUR_STEPS + 1)]
        items = "".join(f"<li>{step}</li>" for step in steps)
        self.viewer.setHtml(f"<p>{tr('dlg.tour.intro')}</p><ol>{items}</ol>")
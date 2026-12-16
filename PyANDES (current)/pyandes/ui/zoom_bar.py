# -*- coding: utf-8 -*-
"""Thanh điều khiển Zoom nổi (floating) góc dưới-phải Canvas — thiết kế theo PyPAKMA_2.

Gồm:  [−] [==== thanh trượt % ====] [ô nhập %] [+] [Vừa khung] [100%]
Đồng bộ 2 chiều với `CanvasView` (slider / nhập % / Ctrl+Cuộn chuột / Fit / 100%).
"""
from __future__ import annotations

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QFrame, QHBoxLayout, QPushButton, QSlider, QSpinBox

from ..core.i18n import tr

ZOOM_MIN = 25
ZOOM_MAX = 300


class ZoomControlBar(QFrame):
    """Bảng điều khiển zoom nổi góc dưới-phải Canvas kiểu PyPAKMA."""

    def __init__(self, view, parent=None) -> None:
        super().__init__(parent)
        self._view = view
        self._syncing = False

        self.setObjectName("ZoomControlBar")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)

        lay = QHBoxLayout(self)
        lay.setContentsMargins(6, 3, 6, 3)
        lay.setSpacing(4)

        self.btn_out = QPushButton("−", self)
        self.btn_out.setObjectName("ZoomStepBtn")
        self.btn_out.setFixedSize(24, 24)
        self.btn_out.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.btn_out.setCursor(Qt.CursorShape.PointingHandCursor)

        self.slider = QSlider(Qt.Orientation.Horizontal, self)
        self.slider.setRange(ZOOM_MIN, ZOOM_MAX)
        self.slider.setSingleStep(5)
        self.slider.setPageStep(25)
        self.slider.setFixedWidth(92)
        self.slider.setFocusPolicy(Qt.FocusPolicy.NoFocus)

        self.edit = QSpinBox(self)
        self.edit.setObjectName("ZoomPercentEdit")
        self.edit.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.edit.setButtonSymbols(QSpinBox.ButtonSymbols.NoButtons)
        self.edit.setRange(ZOOM_MIN, ZOOM_MAX)
        self.edit.setSuffix("%")
        self.edit.setMinimumWidth(52)

        self.btn_in = QPushButton("+", self)
        self.btn_in.setObjectName("ZoomStepBtn")
        self.btn_in.setFixedSize(24, 24)
        self.btn_in.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.btn_in.setCursor(Qt.CursorShape.PointingHandCursor)

        self.btn_fit = QPushButton(self)
        self.btn_fit.setObjectName("ZoomActionBtn")
        self.btn_fit.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.btn_fit.setCursor(Qt.CursorShape.PointingHandCursor)

        self.btn_reset = QPushButton("", self)
        self.btn_reset.setObjectName("ZoomActionBtn")
        self.btn_reset.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.btn_reset.setCursor(Qt.CursorShape.PointingHandCursor)

        lay.addWidget(self.btn_out)
        lay.addWidget(self.slider)
        lay.addWidget(self.edit)
        lay.addWidget(self.btn_in)
        lay.addWidget(self.btn_fit)
        lay.addWidget(self.btn_reset)

        self.btn_out.clicked.connect(self._view.zoom_out)
        self.btn_in.clicked.connect(self._view.zoom_in)
        self.slider.valueChanged.connect(self._on_slider)
        self.edit.valueChanged.connect(self._on_edit)
        self.btn_fit.clicked.connect(self._view.fit_view)
        self.btn_reset.clicked.connect(self._view.zoom_reset)
        self._view.zoom_changed.connect(self.sync_percent)

        self.retranslate_ui()
        self.sync_percent(self._view.zoom_percent())

    def retranslate_ui(self) -> None:
        self.btn_out.setToolTip(tr("zoom.out_tip"))
        self.btn_in.setToolTip(tr("zoom.in_tip"))
        self.edit.setToolTip(tr("zoom.edit_tip"))
        self.btn_fit.setText(tr("zoom.fit"))
        self.btn_fit.setToolTip(tr("zoom.fit_tip"))
        # Nhãn "1:1" thay vì "100%" để không trùng với ô nhập % ngay bên trái.
        self.btn_reset.setText(tr("zoom.reset_label"))
        self.btn_reset.setToolTip(tr("zoom.reset_tip"))
        self.adjustSize()

    def _on_slider(self, pct: int) -> None:
        if self._syncing:
            return
        self._view.set_zoom_percent(pct)

    def _on_edit(self, pct: int) -> None:
        if self._syncing:
            return
        self._view.set_zoom_percent(pct)

    def sync_percent(self, pct: int) -> None:
        clamped = max(ZOOM_MIN, min(ZOOM_MAX, int(pct)))
        self._syncing = True
        self.slider.setValue(clamped)
        self.edit.setValue(clamped)
        self._syncing = False


# -*- coding: utf-8 -*-
"""Hộp thoại Cài đặt hệ thống (Ngôn ngữ Anh–Việt, Chế độ chấm, Canvas, Hiển thị)."""
from __future__ import annotations

from PyQt6.QtGui import QColor
from PyQt6.QtWidgets import (
    QCheckBox,
    QColorDialog,
    QComboBox,
    QDialog,
    QFormLayout,
    QGroupBox,
    QHBoxLayout,
    QPushButton,
    QRadioButton,
    QSpinBox,
    QVBoxLayout,
)

from ...core.i18n import i18n, tr
from ...core.schemas import CheckMode
from .. import theme
from ..options import AppOptions
from .common import _qt_lit

class OptionsDialog(QDialog):
    """Hộp thoại Cài đặt cho cả hệ thống: Ngôn ngữ Anh–Việt, Chế độ chấm, Canvas, Hiển thị."""

    def __init__(self, options: AppOptions, parent=None) -> None:
        super().__init__(parent)
        self.setWindowTitle(tr("settings.title"))
        self.setModal(True)
        self.resize(480, 480)

        self._correct = options.color_correct
        self._incorrect = options.color_incorrect
        self._unknown = options.color_unknown
        self._z_axis = options.z_axis_vector

        layout = QVBoxLayout(self)
        layout.setSpacing(10)

        # 1) Nhóm Ngôn ngữ & Giao diện
        gen_group = QGroupBox(_qt_lit(tr("settings.group.general")))
        gen_form = QFormLayout(gen_group)
        gen_form.setSpacing(8)

        self.lang_combo = QComboBox()
        langs = i18n.available_languages()
        for code, display in langs.items():
            self.lang_combo.addItem(f"{display} ({code.upper()})", code)
        cur_idx = self.lang_combo.findData(options.language)
        if cur_idx >= 0:
            self.lang_combo.setCurrentIndex(cur_idx)
        gen_form.addRow(tr("settings.language"), self.lang_combo)

        self.font_size = QSpinBox()
        self.font_size.setRange(10, 20)
        self.font_size.setSingleStep(1)
        self.font_size.setSuffix(" px")
        self.font_size.setValue(int(options.font_size))
        gen_form.addRow(tr("settings.font_size"), self.font_size)

        self.correct_btn = QPushButton()
        self.correct_btn.setFixedWidth(120)
        self.correct_btn.clicked.connect(lambda: self._pick("correct"))
        self._paint_btn(self.correct_btn, self._correct)
        gen_form.addRow(tr("settings.color_correct"), self.correct_btn)

        self.incorrect_btn = QPushButton()
        self.incorrect_btn.setFixedWidth(120)
        self.incorrect_btn.clicked.connect(lambda: self._pick("incorrect"))
        self._paint_btn(self.incorrect_btn, self._incorrect)
        gen_form.addRow(tr("settings.color_incorrect"), self.incorrect_btn)

        layout.addWidget(gen_group)

        # 2) Nhóm Chế độ chấm bài
        mode_group = QGroupBox(_qt_lit(tr("settings.group.grading")))
        mode_layout = QVBoxLayout(mode_group)
        self.rb_manual = QRadioButton(tr("settings.mode.manual"))
        self.rb_instant = QRadioButton(tr("settings.mode.instant"))
        if options.check_mode == CheckMode.INSTANT:
            self.rb_instant.setChecked(True)
        else:
            self.rb_manual.setChecked(True)
        mode_layout.addWidget(self.rb_manual)
        mode_layout.addWidget(self.rb_instant)
        layout.addWidget(mode_group)

        # 3) Nhóm Canvas & Vẽ sơ đồ
        canvas_group = QGroupBox(_qt_lit(tr("settings.group.canvas")))
        c_form = QFormLayout(canvas_group)
        c_form.setSpacing(8)

        self.auto_vec_dlg = QCheckBox(tr("settings.auto_vec_dlg"))
        self.auto_vec_dlg.setChecked(bool(options.auto_open_vector_dialog))
        c_form.addRow("", self.auto_vec_dlg)

        self.snap = QSpinBox()
        self.snap.setRange(0, 90)
        self.snap.setSingleStep(5)
        self.snap.setSuffix("°")
        self.snap.setSpecialValueText(tr("settings.snap_off"))
        self.snap.setValue(int(options.angle_snap))
        c_form.addRow(tr("settings.angle_snap"), self.snap)

        self.grid = QCheckBox(tr("settings.show_grid"))
        self.grid.setChecked(bool(options.show_grid))
        c_form.addRow("", self.grid)

        self.timer = QCheckBox(tr("settings.show_timer"))
        self.timer.setChecked(bool(options.show_timer))
        c_form.addRow("", self.timer)
        layout.addWidget(canvas_group)

        layout.addStretch(1)

        # Nút Reset mặc định + Áp dụng & Lưu / Hủy
        btn_row = QHBoxLayout()
        self.reset_btn = QPushButton(_qt_lit(tr("settings.reset_defaults")))
        self.reset_btn.clicked.connect(self._reset_defaults)
        self.ok_btn = QPushButton(_qt_lit(tr("settings.ok")))
        self.ok_btn.setObjectName("PrimaryButton")
        self.ok_btn.clicked.connect(self.accept)
        self.cancel_btn = QPushButton(_qt_lit(tr("settings.cancel")))
        self.cancel_btn.clicked.connect(self.reject)
        btn_row.addWidget(self.reset_btn)
        btn_row.addStretch(1)
        btn_row.addWidget(self.ok_btn)
        btn_row.addWidget(self.cancel_btn)
        layout.addLayout(btn_row)

    def _reset_defaults(self) -> None:
        d = AppOptions()
        idx = self.lang_combo.findData(d.language)
        if idx >= 0:
            self.lang_combo.setCurrentIndex(idx)
        self.rb_manual.setChecked(True)
        self.auto_vec_dlg.setChecked(d.auto_open_vector_dialog)
        self.snap.setValue(d.angle_snap)
        self.grid.setChecked(d.show_grid)
        self.timer.setChecked(d.show_timer)
        self.font_size.setValue(d.font_size)
        self._correct = d.color_correct
        self._incorrect = d.color_incorrect
        self._paint_btn(self.correct_btn, self._correct)
        self._paint_btn(self.incorrect_btn, self._incorrect)

    def _pick(self, which: str) -> None:
        cur = self._correct if which == "correct" else self._incorrect
        color = QColorDialog.getColor(QColor(cur), self, tr("settings.pick_color"))
        if not color.isValid():
            return
        if which == "correct":
            self._correct = color.name()
            self._paint_btn(self.correct_btn, self._correct)
        else:
            self._incorrect = color.name()
            self._paint_btn(self.incorrect_btn, self._incorrect)

    @staticmethod
    def _paint_btn(btn: QPushButton, color: str) -> None:
        c = QColor(color)
        fg = "#FFFFFF" if c.lightness() < 140 else "#111827"
        btn.setText(color.upper())
        btn.setStyleSheet(
            f"QPushButton {{ background: {color}; color: {fg}; "
            f"border: 1px solid {theme.BORDER}; padding: 4px 10px; }}"
        )

    def result_options(self) -> AppOptions:
        return AppOptions(
            language=str(self.lang_combo.currentData() or "vi"),
            check_mode=(
                CheckMode.INSTANT if self.rb_instant.isChecked() else CheckMode.MANUAL
            ),
            auto_open_vector_dialog=self.auto_vec_dlg.isChecked(),
            z_axis_vector=self._z_axis,
            angle_snap=int(self.snap.value()),
            show_grid=self.grid.isChecked(),
            show_timer=self.timer.isChecked(),
            font_size=int(self.font_size.value()),
            color_unknown=self._unknown,
            color_correct=self._correct,
            color_incorrect=self._incorrect,
        )

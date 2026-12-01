# -*- coding: utf-8 -*-
"""Hệ thống hộp thoại của PyAndes (hỗ trợ đầy đủ đa ngôn ngữ Anh – Việt qua `tr()`)."""
from __future__ import annotations

import json
from typing import List, Optional, Set

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QColor
from PyQt6.QtWidgets import (
    QAbstractItemView,
    QCheckBox,
    QColorDialog,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QDoubleSpinBox,
    QFormLayout,
    QGroupBox,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPlainTextEdit,
    QPushButton,
    QRadioButton,
    QSpinBox,
    QTableWidget,
    QTableWidgetItem,
    QTabWidget,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from ..core.i18n import i18n, tr
from ..core.protocol import HistoryRecord, ProblemSummary
from ..core.schemas import (
    CheckMode,
    GivenData,
    ProblemData,
    QuantityKind,
    StepSpec,
    VectorSpec,
)
from ..storage.problem_repo import ProblemRepository, validate_problem_dict
from . import theme
from .options import AppOptions


# --------------------------------------------------------------------------
# 1. Hộp thoại Cài đặt hệ thống (Nút Bánh răng ⚙)
# --------------------------------------------------------------------------

def _qt_lit(text: str) -> str:
    """Escape dấu '&' cho QGroupBox/QPushButton/QTabWidget để Qt không ẩn thành phím tắt Alt."""
    return text.replace("&", "&&")


def _localize_button_box(box: QDialogButtonBox) -> QDialogButtonBox:
    """Việt/Anh hóa các nút chuẩn của QDialogButtonBox (OK/Cancel/Close/Open)."""
    mapping = (
        (QDialogButtonBox.StandardButton.Ok, "btn.ok"),
        (QDialogButtonBox.StandardButton.Cancel, "btn.cancel"),
        (QDialogButtonBox.StandardButton.Close, "btn.close"),
        (QDialogButtonBox.StandardButton.Open, "btn.open"),
    )
    for std_btn, key in mapping:
        btn = box.button(std_btn)
        if btn is not None:
            btn.setText(_qt_lit(tr(key)))
    return box


_QTY_KEYS = (
    (QuantityKind.FORCE.value, "qty.force"),
    (QuantityKind.VELOCITY.value, "qty.velocity"),
    (QuantityKind.ACCELERATION.value, "qty.acceleration"),
    (QuantityKind.DISPLACEMENT.value, "qty.displacement"),
    (QuantityKind.MOMENTUM.value, "qty.momentum"),
    (QuantityKind.OTHER.value, "qty.other"),
)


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


# --------------------------------------------------------------------------
# 2. Hộp thoại Thuộc tính Vectơ & Hệ trục
# --------------------------------------------------------------------------

class VectorPropertiesDialog(QDialog):
    def __init__(
        self,
        label: str,
        quantity_kind: str,
        body: str,
        angle_deg: float,
        length: float,
        z_axis: bool = False,
        z_dir: str = "out",
        parent=None,
    ) -> None:
        super().__init__(parent)
        self.setWindowTitle(tr("dlg.vector.title"))
        self.setModal(True)
        self.resize(360, 260)

        layout = QVBoxLayout(self)
        form = QFormLayout()
        form.setSpacing(8)

        self.kind_combo = QComboBox()
        for canonical, key in _QTY_KEYS:
            self.kind_combo.addItem(tr(key), canonical)
        idx = self.kind_combo.findData(quantity_kind)
        if idx >= 0:
            self.kind_combo.setCurrentIndex(idx)
        form.addRow(tr("dlg.vector.kind"), self.kind_combo)

        self.label_edit = QLineEdit(label)
        self.label_edit.setPlaceholderText(tr("dlg.vector.symbol_ph"))
        form.addRow(tr("dlg.vector.symbol"), self.label_edit)

        self.body_edit = QLineEdit(
            tr("dlg.vector.body_default") if body in ("", "vật", "block") else body
        )
        form.addRow(tr("dlg.vector.body"), self.body_edit)

        self.angle_spin = QDoubleSpinBox()
        self.angle_spin.setRange(0.0, 359.9)
        self.angle_spin.setDecimals(1)
        self.angle_spin.setSuffix("°")
        self.angle_spin.setValue(angle_deg % 360.0)
        form.addRow(tr("dlg.vector.angle"), self.angle_spin)

        self.length_spin = QDoubleSpinBox()
        self.length_spin.setRange(20.0, 400.0)
        self.length_spin.setDecimals(0)
        self.length_spin.setSuffix(" px")
        self.length_spin.setValue(max(20.0, length))
        form.addRow(tr("dlg.vector.length"), self.length_spin)

        self.z_check = QCheckBox(tr("dlg.vector.z_axis"))
        self.z_check.setChecked(z_axis)
        form.addRow("", self.z_check)

        self.z_dir_combo = QComboBox()
        self.z_dir_combo.addItem(tr("dlg.vector.z_out"), "out")
        self.z_dir_combo.addItem(tr("dlg.vector.z_in"), "in")
        z_idx = self.z_dir_combo.findData(z_dir)
        if z_idx >= 0:
            self.z_dir_combo.setCurrentIndex(z_idx)
        self.z_dir_combo.setEnabled(z_axis)
        self.angle_spin.setEnabled(not z_axis)
        self.length_spin.setEnabled(not z_axis)
        self.z_check.toggled.connect(self.z_dir_combo.setEnabled)
        self.z_check.toggled.connect(lambda on: self.angle_spin.setEnabled(not on))
        self.z_check.toggled.connect(lambda on: self.length_spin.setEnabled(not on))
        form.addRow(tr("dlg.vector.z_dir"), self.z_dir_combo)

        layout.addLayout(form)
        buttons = _localize_button_box(
            QDialogButtonBox(
                QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
            )
        )
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)
        self.label_edit.selectAll()
        self.label_edit.setFocus()

    def values(self) -> dict:
        return {
            "quantity_kind": str(self.kind_combo.currentData() or QuantityKind.FORCE.value),
            "label": self.label_edit.text().strip() or "F",
            "body": self.body_edit.text().strip() or "vật",
            "angle_deg": float(self.angle_spin.value()),
            "length": float(self.length_spin.value()),
            "z_axis": self.z_check.isChecked(),
            "z_dir": str(self.z_dir_combo.currentData() or "out"),
        }


class AxesPropertiesDialog(QDialog):
    def __init__(
        self, angle_deg: float, x_label: str, y_label: str, parent=None
    ) -> None:
        super().__init__(parent)
        self.setWindowTitle(tr("dlg.axes.title"))
        self.setModal(True)
        self.resize(320, 180)

        layout = QVBoxLayout(self)
        form = QFormLayout()
        self.angle_spin = QDoubleSpinBox()
        self.angle_spin.setRange(-180.0, 180.0)
        self.angle_spin.setDecimals(1)
        self.angle_spin.setSuffix("°")
        self.angle_spin.setValue(angle_deg)
        form.addRow(tr("dlg.axes.angle"), self.angle_spin)

        self.x_edit = QLineEdit(x_label)
        form.addRow(tr("dlg.axes.x_label"), self.x_edit)

        self.y_edit = QLineEdit(y_label)
        form.addRow(tr("dlg.axes.y_label"), self.y_edit)
        layout.addLayout(form)

        buttons = _localize_button_box(
            QDialogButtonBox(
                QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
            )
        )
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def values(self) -> tuple[float, str, str]:
        return (
            float(self.angle_spin.value()),
            self.x_edit.text().strip() or "x",
            self.y_edit.text().strip() or "y",
        )


# --------------------------------------------------------------------------
# 3. Hộp thoại Tra cứu Vật lý (Physics Catalog)
# --------------------------------------------------------------------------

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

        table = QTableWidget(len(rows), len(headers))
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


# --------------------------------------------------------------------------
# 4. Thư viện Bài tập JSON (Problem Browser)
# --------------------------------------------------------------------------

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


# --------------------------------------------------------------------------
# 5. Trình Biên soạn & Validate Bài tập JSON (Giảng viên)
# --------------------------------------------------------------------------

class ProblemAuthorDialog(QDialog):
    def __init__(
        self,
        repo: ProblemRepository,
        initial: Optional[ProblemData] = None,
        parent=None,
    ) -> None:
        super().__init__(parent)
        self.repo = repo
        self.setWindowTitle(tr("dlg.author.title"))
        self.setModal(True)
        self.resize(780, 600)
        self.saved_problem_id: Optional[str] = None

        root = QVBoxLayout(self)
        form = QFormLayout()
        form.setSpacing(6)

        row1 = QHBoxLayout()
        lang = i18n.language()
        self.id_edit = QLineEdit(initial.id if initial else tr("dlg.author.default_id"))
        self.topic_edit = QLineEdit(
            initial.get_topic(lang) if initial else tr("dlg.author.default_topic")
        )
        self.diff_combo = QComboBox()
        for val, key in (("Cơ bản", "diff.basic"), ("Trung bình", "diff.medium"), ("Nâng cao", "diff.advanced")):
            self.diff_combo.addItem(tr(key), val)
        if initial:
            idx = self.diff_combo.findData(initial.difficulty)
            if idx >= 0:
                self.diff_combo.setCurrentIndex(idx)
        row1.addWidget(QLabel(tr("dlg.author.code")))
        row1.addWidget(self.id_edit)
        row1.addWidget(QLabel(tr("dlg.author.topic")))
        row1.addWidget(self.topic_edit)
        row1.addWidget(QLabel(tr("dlg.author.diff")))
        row1.addWidget(self.diff_combo)
        form.addRow(tr("dlg.author.id_row"), row1)

        self.title_edit = QLineEdit(initial.title if initial else "")
        self.title_edit.setPlaceholderText(tr("dlg.author.title_ph"))
        form.addRow(tr("dlg.author.title_lbl"), self.title_edit)

        self.statement_edit = QTextEdit(initial.statement if initial else "")
        self.statement_edit.setFixedHeight(75)
        form.addRow(tr("dlg.author.statement"), self.statement_edit)

        row_ans = QHBoxLayout()
        self.target_edit = QLineEdit(initial.target if initial else "a")
        self.answer_spin = QDoubleSpinBox()
        self.answer_spin.setRange(-1e9, 1e9)
        self.answer_spin.setDecimals(3)
        self.answer_spin.setValue(initial.answer if initial else 0.0)
        self.unit_edit = QLineEdit(initial.unit if initial else "m/s²")
        self.tol_spin = QDoubleSpinBox()
        self.tol_spin.setRange(0.001, 100.0)
        self.tol_spin.setDecimals(3)
        self.tol_spin.setValue(initial.tolerance if initial else 0.05)
        row_ans.addWidget(QLabel(tr("dlg.author.var")))
        row_ans.addWidget(self.target_edit)
        row_ans.addWidget(QLabel(tr("dlg.author.answer")))
        row_ans.addWidget(self.answer_spin)
        row_ans.addWidget(QLabel(tr("dlg.author.unit")))
        row_ans.addWidget(self.unit_edit)
        row_ans.addWidget(QLabel(tr("dlg.author.tol")))
        row_ans.addWidget(self.tol_spin)
        form.addRow(tr("dlg.author.target_row"), row_ans)

        self.givens_edit = QLineEdit(
            "; ".join(f"{g.name}={g.value:g} {g.unit}".strip() for g in initial.givens)
            if initial
            else "m=2 kg; F=10 N"
        )
        form.addRow(tr("dlg.author.givens"), self.givens_edit)

        self.vec_edit = QLineEdit(
            "; ".join(f"{v.label}:{v.direction}" for v in initial.vector_specs)
            if initial
            else "F:right"
        )
        form.addRow(tr("dlg.author.vectors"), self.vec_edit)

        self.eq_edit = QLineEdit(
            "; ".join(initial.equation_patterns) if initial else "F=m*a; a=F/m"
        )
        form.addRow(tr("dlg.author.equations"), self.eq_edit)
        root.addLayout(form)

        json_bar = QHBoxLayout()
        json_bar.addWidget(QLabel(tr("dlg.author.json_label")))
        sync_btn = QPushButton(tr("dlg.author.sync_btn"))
        sync_btn.clicked.connect(self._sync_form_to_json)
        val_btn = QPushButton(tr("dlg.author.validate_btn"))
        val_btn.clicked.connect(self._validate_json)
        json_bar.addStretch(1)
        json_bar.addWidget(sync_btn)
        json_bar.addWidget(val_btn)
        root.addLayout(json_bar)

        self.json_edit = QPlainTextEdit()
        self.json_edit.setStyleSheet('font-family: "Consolas", monospace;')
        root.addWidget(self.json_edit, 1)

        btn_row = QHBoxLayout()
        save_btn = QPushButton(tr("dlg.author.save_btn"))
        save_btn.setObjectName("PrimaryButton")
        save_btn.clicked.connect(self._save)
        cancel_btn = QPushButton(tr("dlg.author.close_btn"))
        cancel_btn.clicked.connect(self.reject)
        btn_row.addStretch(1)
        btn_row.addWidget(save_btn)
        btn_row.addWidget(cancel_btn)
        root.addLayout(btn_row)

        if initial:
            self.json_edit.setPlainText(
                json.dumps(initial.to_dict(), ensure_ascii=False, indent=2)
            )
        else:
            self._sync_form_to_json()

    def _build_problem_from_form(self) -> ProblemData:
        givens: List[GivenData] = []
        for part in self.givens_edit.text().split(";"):
            part = part.strip()
            if "=" not in part:
                continue
            name, rest = part.split("=", 1)
            tokens = rest.strip().split()
            if not tokens:
                continue
            val = float(tokens[0].replace(",", "."))
            unit = " ".join(tokens[1:]) if len(tokens) > 1 else ""
            givens.append(GivenData(name=name.strip(), value=val, unit=unit))

        vec_specs: List[VectorSpec] = []
        for part in self.vec_edit.text().split(";"):
            part = part.strip()
            if not part:
                continue
            if ":" in part:
                lbl, d = part.split(":", 1)
                vec_specs.append(VectorSpec(label=lbl.strip(), direction=d.strip()))
            else:
                vec_specs.append(VectorSpec(label=part, direction="any"))

        eq_patterns = [p.strip() for p in self.eq_edit.text().split(";") if p.strip()]
        steps = [
            StepSpec("vectors", "Biểu diễn vectơ", ["Xác định và vẽ các vectơ đại lượng tác dụng lên vật."]),
            StepSpec("equation", "Lập phương trình", ["Áp dụng định luật Vật lý phù hợp để lập phương trình."]),
            StepSpec("answer", "Tính đáp số", ["Thay số đã cho vào phương trình và kiểm tra đơn vị."]),
        ]
        return ProblemData(
            id=self.id_edit.text().strip(),
            title=self.title_edit.text().strip() or tr("dlg.author.default_title"),
            topic=self.topic_edit.text().strip() or tr("dlg.author.default_topic"),
            difficulty=str(self.diff_combo.currentData() or "Cơ bản"),
            statement=self.statement_edit.toPlainText().strip() or tr("dlg.author.default_statement"),
            givens=givens,
            target=self.target_edit.text().strip() or "x",
            unit=self.unit_edit.text().strip(),
            answer=float(self.answer_spin.value()),
            tolerance=float(self.tol_spin.value()),
            steps=steps,
            vector_specs=vec_specs,
            equation_patterns=eq_patterns,
        )

    def _sync_form_to_json(self) -> None:
        try:
            prob = self._build_problem_from_form()
            self.json_edit.setPlainText(
                json.dumps(prob.to_dict(), ensure_ascii=False, indent=2)
            )
        except Exception as exc:
            QMessageBox.warning(self, tr("dlg.author.err_form"), str(exc))

    def _validate_json(self) -> Optional[dict]:
        try:
            raw = json.loads(self.json_edit.toPlainText())
        except json.JSONDecodeError as exc:
            QMessageBox.warning(self, tr("dlg.author.err_json"), str(exc))
            return None
        errs = validate_problem_dict(raw)
        if errs:
            QMessageBox.warning(self, tr("dlg.author.err_valid"), "\n• ".join([""] + errs))
            return None
        QMessageBox.information(
            self, tr("dlg.author.valid_title"), tr("dlg.author.valid_msg")
        )
        return raw

    def _save(self) -> None:
        try:
            raw = json.loads(self.json_edit.toPlainText())
        except json.JSONDecodeError as exc:
            QMessageBox.warning(self, tr("dlg.author.err_json"), str(exc))
            return
        errs = validate_problem_dict(raw)
        if errs:
            QMessageBox.warning(self, tr("dlg.author.err_valid"), "\n• ".join([""] + errs))
            return
        prob = ProblemData.from_dict(raw)
        path = self.repo.save(prob)
        self.saved_problem_id = prob.id
        QMessageBox.information(
            self, tr("dlg.author.saved_title"), tr("dlg.author.saved_msg", path=path)
        )
        self.accept()


# --------------------------------------------------------------------------
# 6. Lịch sử & Tiến trình học tập (SQLite)
# --------------------------------------------------------------------------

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


# --------------------------------------------------------------------------
# 7. Trình xem Suy luận Hệ chuyên gia (CLIPSpy + SymPy — Demo trực quan)
# --------------------------------------------------------------------------

class ExpertTraceDialog(QDialog):
    """Hiển thị trực tiếp Facts đầu vào, Vết luật CLIPSpy, Nghiệm SymPy và Thử nghiệm đại số."""

    def __init__(self, problem: ProblemData, graph, kb_rules_path=None, parent=None) -> None:
        super().__init__(parent)
        self.problem = problem
        self.graph = graph
        self.setWindowTitle(
            tr("dlg.kb.title", title=problem.get_title(i18n.language()), id=problem.id)
        )
        self.setModal(True)
        self.resize(840, 560)

        root = QVBoxLayout(self)
        tabs = QTabWidget()
        root.addWidget(tabs, 1)

        # ---- Tab 1: Vết suy luận CLIPSpy & SolutionGraph ----
        tab1 = QWidget()
        t1_layout = QVBoxLayout(tab1)

        if graph is None or not graph.has_inferred_solution:
            t1_layout.addWidget(QLabel(tr("dlg.kb.no_match")))
        else:
            info = QLabel(
                tr(
                    "dlg.kb.summary",
                    scenario=graph.scenario_kind,
                    rules=len(graph.trace),
                    eqs=len(graph.equations),
                )
            )
            t1_layout.addWidget(info)

            t1_layout.addWidget(QLabel(tr("dlg.kb.sec1")))
            facts_box = QPlainTextEdit("\n".join(graph.input_facts))
            facts_box.setReadOnly(True)
            facts_box.setFixedHeight(110)
            facts_box.setStyleSheet('font-family: "Consolas", monospace;')
            t1_layout.addWidget(facts_box)

            t1_layout.addWidget(QLabel(tr("dlg.kb.sec2")))
            trace_tbl = QTableWidget(len(graph.trace), 4)
            trace_tbl.setHorizontalHeaderLabels([
                tr("dlg.kb.col.step"),
                tr("dlg.kb.col.rule"),
                tr("dlg.kb.col.principle"),
                tr("dlg.kb.col.detail"),
            ])
            trace_tbl.verticalHeader().setVisible(False)
            trace_tbl.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
            for r, t in enumerate(graph.trace):
                for c, val in enumerate([str(t.step_no), t.rule, t.principle, t.detail]):
                    trace_tbl.setItem(r, c, QTableWidgetItem(val))
            trace_tbl.horizontalHeader().setSectionResizeMode(3, QHeaderView.ResizeMode.Stretch)
            trace_tbl.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
            trace_tbl.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeMode.ResizeToContents)
            t1_layout.addWidget(trace_tbl, 1)

            sym_str = ",  ".join(f"{k} = {v}" for k, v in graph.symbolic_solutions.items())
            ans_str = (
                f"{problem.target} = {graph.derived_answer:.4g} {problem.unit}"
                if graph.derived_answer is not None
                else tr("dlg.kb.no_num")
            )
            sym_lbl = QLabel(
                tr("dlg.kb.sec3", syms=sym_str, color=theme.CORRECT, ans=ans_str)
            )
            sym_lbl.setWordWrap(True)
            t1_layout.addWidget(sym_lbl)

        tabs.addTab(tab1, _qt_lit(tr("dlg.kb.tab.trace")))

        # ---- Tab 2: Mã nguồn tập luật CLIPSpy (mechanics.clp) ----
        tab2 = QWidget()
        t2_layout = QVBoxLayout(tab2)
        t2_layout.addWidget(QLabel(tr("dlg.kb.rules_desc")))
        rules_view = QPlainTextEdit()
        rules_view.setReadOnly(True)
        rules_view.setStyleSheet('font-family: "Consolas", monospace;')
        if kb_rules_path and kb_rules_path.exists():
            rules_view.setPlainText(kb_rules_path.read_text(encoding="utf-8"))
        else:
            rules_view.setPlainText(tr("dlg.kb.rules_missing"))
        t2_layout.addWidget(rules_view, 1)
        tabs.addTab(tab2, _qt_lit(tr("dlg.kb.tab.rules")))

        # ---- Tab 3: Thử nhanh SymPy tương đương đại số & chẩn đoán lỗi ----
        tab3 = QWidget()
        t3_layout = QVBoxLayout(tab3)
        t3_layout.addWidget(QLabel(tr("dlg.kb.alg_desc")))
        row = QHBoxLayout()
        self.test_eq_edit = QLineEdit()
        sample_eq = (
            graph.equations[-1].expr if (graph and graph.equations) else "F = m * a"
        )
        self.test_eq_edit.setPlaceholderText(tr("dlg.kb.alg_ph", sample=sample_eq))
        self.test_eq_edit.returnPressed.connect(self._run_algebra_test)
        test_btn = QPushButton(tr("dlg.kb.alg_btn"))
        test_btn.setObjectName("PrimaryButton")
        test_btn.clicked.connect(self._run_algebra_test)
        row.addWidget(self.test_eq_edit, 1)
        row.addWidget(test_btn)
        t3_layout.addLayout(row)

        self.test_result_lbl = QLabel(tr("dlg.kb.alg_prompt"))
        self.test_result_lbl.setWordWrap(True)
        self.test_result_lbl.setStyleSheet("padding: 8px; background: #F8FAFC; border: 1px solid #CBD5E1;")
        t3_layout.addWidget(self.test_result_lbl)
        t3_layout.addStretch(1)
        tabs.addTab(tab3, _qt_lit(tr("dlg.kb.tab.algebra")))

        buttons = _localize_button_box(
            QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
        )
        buttons.rejected.connect(self.reject)
        root.addWidget(buttons)

    def _run_algebra_test(self) -> None:
        from ..engine.algebra import check_student_equation

        raw = self.test_eq_edit.text().strip()
        if not raw:
            return
        if not self.graph or not self.graph.has_inferred_solution:
            self.test_result_lbl.setText(tr("dlg.kb.alg_no_kb"))
            return
        givens_map = {g.name: g.value for g in self.problem.givens}
        units_map = {g.name: g.unit for g in self.problem.givens}
        res = check_student_equation(
            raw,
            self.graph.equation_expressions(),
            givens_map,
            self.problem.target,
            angle_units=units_map,
            target_unit=self.problem.unit,
        )
        if res.valid:
            self.test_result_lbl.setText(tr("dlg.kb.alg_ok", reason=res.reason))
            self.test_result_lbl.setStyleSheet(
                f"padding: 8px; background: #EFFAF3; color: {theme.CORRECT}; border: 1px solid {theme.CORRECT}; font-weight: 600;"
            )
        else:
            tag = f" [{res.error_kind}]" if res.error_kind else ""
            self.test_result_lbl.setText(tr("dlg.kb.alg_fail", tag=tag, reason=res.reason))
            self.test_result_lbl.setStyleSheet(
                f"padding: 8px; background: #FEF2F2; color: {theme.INCORRECT}; border: 1px solid {theme.INCORRECT}; font-weight: 600;"
            )

# -*- coding: utf-8 -*-
"""Các panel bên phải chuẩn Andes Desktop/Web (hỗ trợ hot-switch đa ngôn ngữ):
- `VariablePanel`: Vùng khai báo biến.
- `EquationPanel`: Khung nhập phương trình nhiều dòng kèm thanh ký hiệu nhanh.
- `TutorPanel`: Khung Gia sư kiểu Andes.
"""
from __future__ import annotations

import html
from dataclasses import dataclass
from typing import Dict, List

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QColor
from PyQt6.QtWidgets import (
    QAbstractItemView,
    QFrame,
    QHBoxLayout,
    QHeaderView,
    QInputDialog,
    QLabel,
    QLineEdit,
    QProgressBar,
    QPushButton,
    QScrollArea,
    QTableWidget,
    QTableWidgetItem,
    QTextBrowser,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

from ..core.i18n import tr
from ..core.principle_tree import PRINCIPLE_TREE
from ..core.protocol import EntryUpdate, FeedbackMessage
from ..core.schemas import EntryStatus, EquationEntry, GivenData, QuantityKind, VariableEntry
from . import theme
from .icons import make_tool_icon
from .options import AppOptions


def _make_pane_header(
    title: str, right_widget: QWidget | None = None
) -> tuple[QFrame, QLabel]:
    header = QFrame()
    header.setObjectName("PaneHeader")
    layout = QHBoxLayout(header)
    layout.setContentsMargins(8, 4, 8, 4)
    lbl = QLabel(title)
    lbl.setObjectName("PaneHeaderTitle")
    layout.addWidget(lbl)
    layout.addStretch(1)
    if right_widget is not None:
        layout.addWidget(right_widget)
    return header, lbl


# --------------------------------------------------------------------------
# 1. Vùng Khai báo Biến (Variables Window)
# --------------------------------------------------------------------------

class VariablePanel(QFrame):
    variable_committed = pyqtSignal(object)  # VariableEntry

    def __init__(self, options: AppOptions, parent=None, embedded: bool = False) -> None:
        super().__init__(parent)
        self.options = options
        self._embedded = embedded
        self.setObjectName("TabPaneBody" if embedded else "PaneFrame")
        self._counter = 0
        self._entries: List[VariableEntry] = []

        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        self.add_btn = QPushButton()
        self.add_btn.setObjectName("SymbolBtn")
        self.add_btn.clicked.connect(self._on_add_variable)
        self.del_btn = QPushButton("−")
        self.del_btn.setObjectName("SymbolBtn")
        self.del_btn.clicked.connect(self._on_delete_variable)

        if embedded:
            self._title_lbl = None
            bar = QFrame()
            bar.setObjectName("TabSubBar")
            bar_row = QHBoxLayout(bar)
            bar_row.setContentsMargins(10, 6, 10, 6)
            bar_row.setSpacing(6)
            bar_row.addStretch(1)
            bar_row.addWidget(self.add_btn)
            bar_row.addWidget(self.del_btn)
            root.addWidget(bar)
        else:
            btn_box = QWidget()
            btn_row = QHBoxLayout(btn_box)
            btn_row.setContentsMargins(0, 0, 0, 0)
            btn_row.setSpacing(4)
            btn_row.addWidget(self.add_btn)
            btn_row.addWidget(self.del_btn)
            header, self._title_lbl = _make_pane_header("", btn_box)
            root.addWidget(header)

        self.table = QTableWidget(0, 4)
        self.table.verticalHeader().setVisible(False)
        self.table.verticalHeader().setDefaultSectionSize(28)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeMode.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(3, QHeaderView.ResizeMode.Stretch)
        self.table.itemSelectionChanged.connect(self._update_del_btn_state)
        self.del_btn.setEnabled(False)
        root.addWidget(self.table, 1)

        # Bảng Vectơ đã vẽ trên Canvas (Hướng / X-Comp / Y-Comp) — parity Andes gốc.
        # TÁCH RIÊNG khỏi bảng biến vô hướng để không đổi số dòng/nội dung bảng biến.
        self._vec_title = QLabel()
        self._vec_title.setObjectName("Muted")
        self._vec_title.setContentsMargins(8, 6, 8, 2)
        root.addWidget(self._vec_title)

        self.vector_table = QTableWidget(0, 5)
        self.vector_table.verticalHeader().setVisible(False)
        self.vector_table.verticalHeader().setDefaultSectionSize(24)
        self.vector_table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.vector_table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.vector_table.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.vector_table.setMaximumHeight(150)
        for col in range(4):
            self.vector_table.horizontalHeader().setSectionResizeMode(
                col, QHeaderView.ResizeMode.ResizeToContents
            )
        self.vector_table.horizontalHeader().setSectionResizeMode(
            4, QHeaderView.ResizeMode.Stretch
        )
        root.addWidget(self.vector_table)
        self._vec_title.setVisible(False)
        self.vector_table.setVisible(False)

        self.retranslate_ui()

    def retranslate_ui(self) -> None:
        if self._title_lbl is not None:
            self._title_lbl.setText(tr("panel.variables.title"))
        self.add_btn.setText(tr("panel.variables.add"))
        self.del_btn.setToolTip(tr("panel.variables.del_tip"))
        self.table.setHorizontalHeaderLabels([
            tr("panel.variables.col.symbol"),
            tr("panel.variables.col.value"),
            tr("panel.variables.col.unit"),
            tr("panel.variables.col.desc"),
        ])
        self._vec_title.setText(tr("panel.variables.vectors_title"))
        self.vector_table.setHorizontalHeaderLabels([
            tr("panel.variables.col.vec_symbol"),
            tr("panel.variables.col.vec_kind"),
            tr("panel.variables.col.vec_dir"),
            tr("panel.variables.col.vec_x"),
            tr("panel.variables.col.vec_y"),
        ])

    def set_vectors(self, vectors) -> None:
        """Đổ danh sách vectơ đang vẽ lên Canvas vào bảng Vectơ (ẩn khi rỗng)."""
        rows = list(vectors or [])
        has_rows = bool(rows)
        self._vec_title.setVisible(has_rows)
        self.vector_table.setVisible(has_rows)
        self.vector_table.setRowCount(len(rows))
        if not has_rows:
            return
        for r, v in enumerate(rows):
            if getattr(v, "z_axis", False):
                direction = (
                    tr("panel.variables.vec_z_out")
                    if getattr(v, "z_dir", "out") == "out"
                    else tr("panel.variables.vec_z_in")
                )
                x_comp, y_comp = "—", "—"
            else:
                direction = f"{v.math_angle_deg:.0f}°"
                x_comp, y_comp = f"{v.dx:.1f}", f"{-v.dy:.1f}"
            kind = tr(f"qty.{QuantityKind.normalize(v.quantity_kind)}")
            vals = [v.label, kind, direction, x_comp, y_comp]
            for c, val in enumerate(vals):
                self.vector_table.setItem(r, c, QTableWidgetItem(str(val)))

    def load_givens(self, givens: List[GivenData], target: str, target_unit: str) -> None:
        self._entries.clear()
        self._counter = 0
        for g in givens:
            self._counter += 1
            self._entries.append(
                VariableEntry(
                    entry_id=f"var_{self._counter}",
                    symbol=g.name,
                    value=f"{g.value:g}",
                    unit=g.unit,
                    description=g.description or tr("panel.variables.given_default"),
                    is_given=True,
                )
            )
        self._counter += 1
        self._entries.append(
            VariableEntry(
                entry_id=f"var_{self._counter}",
                symbol=target,
                value="?",
                unit=target_unit,
                description=tr("panel.variables.target_desc"),
                is_given=True,
            )
        )
        self._refresh_table()
        self._update_del_btn_state()

    def update_given_descriptions(
        self, givens: List[GivenData], target: str
    ) -> None:
        """Cập nhật mô tả biến đã cho & mục tiêu khi đổi ngôn ngữ (giữ nguyên biến SV thêm)."""
        desc_by_sym = {g.name: (g.description or tr("panel.variables.given_default")) for g in givens}
        for entry in self._entries:
            if not entry.is_given:
                continue
            if entry.symbol in desc_by_sym:
                entry.description = desc_by_sym[entry.symbol]
            elif entry.symbol == target:
                entry.description = tr("panel.variables.target_desc")
        self._refresh_table()

    def _refresh_table(self) -> None:
        self.table.setRowCount(len(self._entries))
        for r, entry in enumerate(self._entries):
            vals = [entry.symbol, entry.value or "?", entry.unit, entry.description]
            for c, val in enumerate(vals):
                item = QTableWidgetItem(val)
                if entry.is_given:
                    item.setForeground(QColor("#334155"))
                self.table.setItem(r, c, item)

    def add_user_variable(
        self, symbol: str, description: str = "", unit: str = ""
    ) -> VariableEntry:
        """Thêm biến mới do sinh viên khai báo (dùng chung cho hộp thoại và kiểm thử)."""
        self._counter += 1
        entry = VariableEntry(
            entry_id=f"var_{self._counter}",
            symbol=symbol.strip(),
            value=tr("panel.variables.unknown_val"),
            unit=unit.strip(),
            description=description.strip() or tr("panel.variables.user_default"),
            is_given=False,
        )
        self._entries.append(entry)
        self._refresh_table()
        self._update_del_btn_state()
        self.variable_committed.emit(entry)
        return entry

    def _on_add_variable(self) -> None:
        symbol, ok = QInputDialog.getText(
            self,
            tr("panel.variables.dlg_symbol_title"),
            tr("panel.variables.dlg_symbol_prompt"),
        )
        if not ok or not symbol.strip():
            return
        sym = symbol.strip()
        desc, _ = QInputDialog.getText(
            self,
            tr("panel.variables.dlg_desc_title"),
            tr("panel.variables.dlg_desc_prompt", symbol=sym),
        )
        unit, _ = QInputDialog.getText(
            self,
            tr("panel.variables.dlg_unit_title"),
            tr("panel.variables.dlg_unit_prompt", symbol=sym),
        )
        self.add_user_variable(sym, desc, unit)

    def _update_del_btn_state(self) -> None:
        row = self.table.currentRow()
        can_del = 0 <= row < len(self._entries) and not self._entries[row].is_given
        self.del_btn.setEnabled(can_del)

    def _on_delete_variable(self) -> None:
        row = self.table.currentRow()
        if 0 <= row < len(self._entries) and not self._entries[row].is_given:
            self._entries.pop(row)
            self._refresh_table()
        self._update_del_btn_state()

    def variables(self) -> List[VariableEntry]:
        return list(self._entries)

    def user_variables_state(self) -> List[Dict[str, str]]:
        """Xuat danh sach bien nguoi hoc tu khai bao (de luu WorkspaceState v2.0)."""
        return [
            {
                "symbol": v.symbol,
                "description": v.description,
                "unit": v.unit,
            }
            for v in self._entries
            if not v.is_given and v.symbol.strip()
        ]

    def restore_user_variables(self, records: List[Dict[str, str]]) -> None:
        """Khoi phuc bien nguoi hoc tu khai bao ma khong phat tin hieu cham tuc thoi."""
        for rec in records or []:
            if not isinstance(rec, dict):
                continue
            sym = str(rec.get("symbol", "")).strip()
            if not sym:
                continue
            self._counter += 1
            self._entries.append(
                VariableEntry(
                    entry_id=f"var_{self._counter}",
                    symbol=sym,
                    value=tr("panel.variables.unknown_val"),
                    unit=str(rec.get("unit", "")).strip(),
                    description=str(rec.get("description", "")).strip()
                    or tr("panel.variables.user_default"),
                    is_given=False,
                )
            )
        self._refresh_table()
        self._update_del_btn_state()


# --------------------------------------------------------------------------
# 2. Khung nhập Phương trình nhiều dòng (Equation Window)
# --------------------------------------------------------------------------

@dataclass(eq=False)
class _EquationRow:
    """Một dòng phương trình: số thứ tự + ô nhập + nút trạng thái/chấm + nút xoá."""

    container: QWidget
    number: QLabel
    edit: QLineEdit
    status_btn: QToolButton
    delete_btn: QToolButton


class EquationPanel(QFrame):
    equation_committed = pyqtSignal(object)  # EquationEntry
    validate_requested = pyqtSignal(object)  # EquationEntry (chấm riêng 1 công thức)

    def __init__(self, options: AppOptions, parent=None, embedded: bool = False) -> None:
        super().__init__(parent)
        self.options = options
        self._embedded = embedded
        self.setObjectName("TabPaneBody" if embedded else "PaneFrame")
        self._rows: List["_EquationRow"] = []
        self._active_edit: QLineEdit | None = None

        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        self.add_btn = QPushButton()
        self.add_btn.setObjectName("SymbolBtn")
        self.add_btn.clicked.connect(self.add_line)

        if embedded:
            self._title_lbl = None
        else:
            header, self._title_lbl = _make_pane_header("", self.add_btn)
            root.addWidget(header)

        sym_bar = QFrame()
        sym_bar.setObjectName("TabSubBar")
        self._sym_layout = QHBoxLayout(sym_bar)
        self._sym_layout.setContentsMargins(10, 6, 10, 6)
        self._sym_layout.setSpacing(4)
        self._sym_buttons: List[QPushButton] = []
        self._placeholder_key = "panel.equations.placeholder"
        self._sym_layout.addStretch(1)
        if embedded:
            self._sym_layout.addWidget(self.add_btn)
        root.addWidget(sym_bar)
        self.set_symbol_buttons(
            (
                ("α", "alpha"),
                ("θ", "theta"),
                ("·", " * "),
                ("=", " = "),
                ("sin", "sin("),
                ("cos", "cos("),
                ("√", "sqrt("),
            ),
            placeholder_key="panel.equations.placeholder",
        )

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setStyleSheet("QScrollArea { background: #FFFFFF; border: none; }")
        container = QWidget()
        container.setStyleSheet("background: #FFFFFF;")
        self._lines_layout = QVBoxLayout(container)
        self._lines_layout.setContentsMargins(10, 8, 10, 10)
        self._lines_layout.setSpacing(6)
        self._lines_layout.addStretch(1)
        scroll.setWidget(container)
        root.addWidget(scroll, 1)

        self.reset_lines(4)
        self.retranslate_ui()

    def set_symbol_buttons(
        self,
        buttons: tuple[tuple[str, str], ...],
        placeholder_key: str = "panel.equations.placeholder",
        variable_symbols: tuple[str, ...] = (),
    ) -> None:
        """Cập nhật thanh ký hiệu nhanh & placeholder theo hồ sơ môn học.

        Khi biết `variable_symbols` (biến của đề), các biến này được ưu tiên lên đầu
        thanh và các nút chữ cái đơn lẻ không liên quan (vd `x`,`y`) được lược bớt để
        thanh ký hiệu bám sát bài đang làm mà không bị tràn.
        """
        self._placeholder_key = placeholder_key
        var_list = [s for s in variable_symbols if s]
        var_set = set(var_list)
        merged: List[tuple[str, str]] = [(s, s) for s in var_list]
        seen = set(var_set)
        for label, insert_txt in buttons:
            if label in seen:
                continue
            if (
                var_list
                and len(label) == 1
                and label.isascii()
                and label.isalpha()
                and label not in var_set
            ):
                continue
            seen.add(label)
            merged.append((label, insert_txt))
        for b in self._sym_buttons:
            self._sym_layout.removeWidget(b)
            b.setParent(None)
            b.deleteLater()
        self._sym_buttons.clear()
        for idx, (label, insert_txt) in enumerate(merged):
            b = QPushButton(label)
            b.setObjectName("SymbolBtn")
            b.clicked.connect(lambda _c=False, t=insert_txt: self._insert_symbol(t))
            self._sym_layout.insertWidget(idx, b)
            self._sym_buttons.append(b)
        if self._rows:
            self._rows[0].edit.setPlaceholderText(tr(self._placeholder_key))

    def retranslate_ui(self) -> None:
        if self._title_lbl is not None:
            self._title_lbl.setText(tr("panel.equations.title"))
        self.add_btn.setText(tr("panel.equations.add_line"))
        self.add_btn.setToolTip(tr("panel.equations.add_tip"))
        if self._rows:
            self._rows[0].edit.setPlaceholderText(tr(self._placeholder_key))
        for row in self._rows:
            row.delete_btn.setToolTip(tr("panel.equations.delete_tip"))
            if row.status_btn.property("state") in (None, "unknown"):
                row.status_btn.setToolTip(tr("panel.equations.check_tip"))

    # -- Quản lý dòng -------------------------------------------------------

    def _entry_id(self, index0: int) -> str:
        return f"eq_{index0 + 1}"

    def _line_index(self, edit: QLineEdit) -> int:
        for i, row in enumerate(self._rows):
            if row.edit is edit:
                return i
        return -1

    def _renumber(self) -> None:
        for i, row in enumerate(self._rows, 1):
            row.number.setText(f"{i}.")
        if self._rows:
            self._rows[0].edit.setPlaceholderText(tr(self._placeholder_key))

    def _reset_status_visual(self, row: "_EquationRow") -> None:
        row.edit.setStyleSheet("")
        row.edit.setToolTip("")
        row.status_btn.setProperty("state", "unknown")
        row.status_btn.setText("?")
        row.status_btn.setStyleSheet(
            "color: #94A3B8; border: 1px solid #CBD5E1; border-radius: 10px;"
            " background: #F8FAFC; font-weight: 700;"
        )
        row.status_btn.setToolTip(tr("panel.equations.check_tip"))

    def _set_status_visual(self, row: "_EquationRow", state: str, tooltip: str) -> None:
        row.status_btn.setProperty("state", state)
        if state == "correct":
            color = self.options.color_correct
            row.edit.setStyleSheet(
                f"QLineEdit {{ border: 1.5px solid {color}; background: #EFFAF3; }}"
            )
            row.status_btn.setText("✓")
            row.status_btn.setStyleSheet(
                f"color: {color}; border: 1px solid {color}; border-radius: 10px;"
                " background: #E7F6EC; font-weight: 700;"
            )
        elif state == "incorrect":
            color = self.options.color_incorrect
            row.edit.setStyleSheet(
                f"QLineEdit {{ border: 1.5px solid {color}; background: #FEF2F2; }}"
            )
            row.status_btn.setText("✗")
            row.status_btn.setStyleSheet(
                f"color: {color}; border: 1px solid {color}; border-radius: 10px;"
                " background: #FBEAEA; font-weight: 700;"
            )
        else:
            row.edit.setStyleSheet("")
            row.status_btn.setText("?")
            row.status_btn.setStyleSheet(
                "color: #94A3B8; border: 1px solid #CBD5E1; border-radius: 10px;"
                " background: #F8FAFC; font-weight: 700;"
            )
        row.status_btn.setToolTip(tooltip or tr("panel.equations.check_tip"))
        row.edit.setToolTip(tooltip)

    def _detach_row(self, row: "_EquationRow") -> None:
        if row in self._rows:
            self._rows.remove(row)
        self._lines_layout.removeWidget(row.container)
        row.container.setParent(None)
        row.container.deleteLater()

    def _remove_row(self, row: "_EquationRow") -> None:
        was_active = self._active_edit is row.edit
        self._detach_row(row)
        if was_active:
            self._active_edit = None
        if not self._rows:
            self.add_line()
            return
        # Xoá dòng làm đổi số thứ tự/eid của các dòng sau → đưa trạng thái về "chưa chấm".
        for remaining in self._rows:
            self._reset_status_visual(remaining)
        self._renumber()

    def reset_lines(self, count: int = 4) -> None:
        while self._rows:
            self._detach_row(self._rows[0])
        self._active_edit = None
        for _ in range(count):
            self.add_line()

    def add_line(self) -> QLineEdit:
        row_w = QWidget()
        row_layout = QHBoxLayout(row_w)
        row_layout.setContentsMargins(0, 0, 0, 0)
        row_layout.setSpacing(5)

        num_lbl = QLabel("")
        num_lbl.setFixedWidth(20)
        num_lbl.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        num_lbl.setObjectName("Muted")

        edit = QLineEdit()
        edit.returnPressed.connect(lambda ed=edit: self._emit_line(ed))

        orig_focus = edit.focusInEvent
        def _on_focus(ev, ed=edit, orig=orig_focus):
            self._active_edit = ed
            orig(ev)
        edit.focusInEvent = _on_focus

        # Nút trạng thái = nút chấm riêng: ? (chưa chấm) → ✓/✗ (sau khi kiểm tra).
        status_btn = QToolButton()
        status_btn.setObjectName("SymbolBtn")
        status_btn.setFixedSize(22, 22)
        status_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        status_btn.clicked.connect(lambda _c=False, ed=edit: self._emit_validate(ed))

        delete_btn = QToolButton()
        delete_btn.setObjectName("SymbolBtn")
        delete_btn.setText("✕")
        delete_btn.setFixedSize(22, 22)
        delete_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        delete_btn.setToolTip(tr("panel.equations.delete_tip"))

        row = _EquationRow(row_w, num_lbl, edit, status_btn, delete_btn)
        delete_btn.clicked.connect(lambda _c=False, r=row: self._remove_row(r))

        row_layout.addWidget(num_lbl)
        row_layout.addWidget(edit, 1)
        row_layout.addWidget(status_btn)
        row_layout.addWidget(delete_btn)

        self._lines_layout.insertWidget(self._lines_layout.count() - 1, row_w)
        self._rows.append(row)
        self._reset_status_visual(row)
        self._renumber()
        if self._active_edit is None:
            self._active_edit = edit
        return edit

    def _emit_line(self, edit: QLineEdit) -> None:
        index0 = self._line_index(edit)
        if index0 < 0:
            return
        self.equation_committed.emit(
            EquationEntry(self._entry_id(index0), index0 + 1, edit.text())
        )

    def _emit_validate(self, edit: QLineEdit) -> None:
        index0 = self._line_index(edit)
        if index0 < 0:
            return
        self.validate_requested.emit(
            EquationEntry(self._entry_id(index0), index0 + 1, edit.text())
        )

    def _insert_symbol(self, token: str) -> None:
        target = self._active_edit or (self._rows[0].edit if self._rows else None)
        if target is None:
            return
        target.insert(token)
        target.setFocus()

    def equations(self) -> List[EquationEntry]:
        out: List[EquationEntry] = []
        for index0, row in enumerate(self._rows):
            text = row.edit.text().strip()
            if text:
                out.append(EquationEntry(self._entry_id(index0), index0 + 1, text))
        return out

    def set_first_equation(self, text: str) -> None:
        if self._rows:
            self._rows[0].edit.setText(text)

    def set_equations(self, texts: List[str], min_lines: int = 2) -> None:
        """Khôi phục danh sách phương trình đã lưu mà vẫn đảm bảo đủ số dòng tối thiểu."""
        clean = [str(t) for t in texts]
        count = max(min_lines, len(clean))
        self.reset_lines(count)
        for idx, text in enumerate(clean):
            self._rows[idx].edit.setText(text)

    def apply_updates(self, updates: List[EntryUpdate]) -> None:
        by_id = {u.entry_id: u for u in updates}
        for index0, row in enumerate(self._rows):
            update = by_id.get(self._entry_id(index0))
            if update is None:
                continue
            if update.status == EntryStatus.CORRECT:
                self._set_status_visual(row, "correct", update.tooltip)
            elif update.status == EntryStatus.INCORRECT:
                self._set_status_visual(row, "incorrect", update.tooltip)
            else:
                self._set_status_visual(row, "unknown", update.tooltip)


# --------------------------------------------------------------------------
# 3. Panel Tiến trình Kỹ năng (tách riêng sang Tab để khung Gia sư rộng thoáng)
# --------------------------------------------------------------------------

class SkillPanel(QFrame):
    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setObjectName("TabPaneBody")
        self._last_skills: Dict[str, float] = {}
        self._last_principle_skills: Dict[str, float] = {}

        root = QVBoxLayout(self)
        root.setContentsMargins(12, 10, 12, 10)
        root.setSpacing(8)

        self._skills_box = QVBoxLayout()
        self._skills_box.setSpacing(6)
        root.addLayout(self._skills_box)
        root.addStretch(1)
        self.retranslate_ui()

    def retranslate_ui(self) -> None:
        if self._last_principle_skills:
            self.set_principle_skills(self._last_principle_skills)
        else:
            self.set_skills(self._last_skills)

    def _clear(self) -> None:
        while self._skills_box.count():
            item = self._skills_box.takeAt(0)
            w = item.widget()
            if w is not None:
                w.setParent(None)
                w.deleteLater()

    def _add_row(self, name: str, val: float, bold: bool = False, indent: bool = False) -> None:
        pct = max(0, min(100, int(round(val * 100))))
        row = QWidget()
        rl = QHBoxLayout(row)
        rl.setContentsMargins(14 if indent else 0, 0, 0, 0)
        rl.setSpacing(8)
        lbl = QLabel(name)
        lbl.setWordWrap(True)
        if bold:
            lbl.setStyleSheet("font-weight: 600;")
        pct_lbl = QLabel(f"{pct}%")
        pct_lbl.setObjectName("Muted")
        pct_lbl.setFixedWidth(36)
        pct_lbl.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        bar = QProgressBar()
        bar.setRange(0, 100)
        bar.setValue(pct)
        bar.setTextVisible(False)
        bar.setFixedWidth(100)
        rl.addWidget(lbl, 1)
        rl.addWidget(bar)
        rl.addWidget(pct_lbl)
        self._skills_box.addWidget(row)

    def set_skills(self, skills: Dict[str, float]) -> None:
        self._last_skills = dict(skills)
        self._clear()
        if not skills:
            ph = QLabel(tr("panel.tutor.skills_empty"))
            ph.setObjectName("Muted")
            ph.setWordWrap(True)
            self._skills_box.addWidget(ph)
            return
        for name, val in skills.items():
            self._add_row(name, val)

    def set_principle_skills(self, mastery: Dict[str, float]) -> None:
        """Hiển thị cây nguyên lý 2 cấp (nhóm cha → nguyên lý con) với % nắm vững."""
        self._last_principle_skills = dict(mastery)
        self._clear()
        if not mastery:
            ph = QLabel(tr("panel.tutor.skills_empty"))
            ph.setObjectName("Muted")
            ph.setWordWrap(True)
            self._skills_box.addWidget(ph)
            return
        for group in PRINCIPLE_TREE:
            children = [(c, mastery[c]) for c in group.children if c in mastery]
            if not children:
                continue
            group_val = sum(v for _, v in children) / len(children)
            self._add_row(tr(group.label_key), group_val, bold=True)
            for child, val in children:
                self._add_row(tr(child), val, indent=True)


# --------------------------------------------------------------------------
# 4. Panel Gia sư (Tutor Pane)
# --------------------------------------------------------------------------

class TutorPanel(QFrame):
    check_requested = pyqtSignal()
    hint_requested = pyqtSignal()
    question_asked = pyqtSignal(str)

    def __init__(
        self,
        options: AppOptions,
        parent=None,
        skill_panel: SkillPanel | None = None,
    ) -> None:
        super().__init__(parent)
        self.options = options
        self._skill_panel = skill_panel
        self.setObjectName("PaneFrame")
        self._last_score = 0
        self._last_skills: Dict[str, float] = {}
        self._quick_buttons: List[QPushButton] = []

        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        self.score_label = QLabel()
        self.score_label.setObjectName("ScoreLabel")
        self.score_label.setVisible(False)  # chỉ hiện sau lần Kiểm tra đầu tiên
        header, self._title_lbl = _make_pane_header("", self.score_label)
        root.addWidget(header)

        self.history = QTextBrowser()
        self.history.setMinimumHeight(130)
        root.addWidget(self.history, 1)

        # Hàng nút hỏi nhanh Socratic (giải thích đề / ý nghĩa biến / cách bắt đầu)
        self._quick_bar = QFrame()
        self._quick_bar.setObjectName("TabSubBar")
        self._quick_layout = QHBoxLayout(self._quick_bar)
        self._quick_layout.setContentsMargins(8, 4, 8, 4)
        self._quick_layout.setSpacing(4)
        self._quick_layout.addStretch(1)
        self._quick_bar.setVisible(False)
        root.addWidget(self._quick_bar)

        # Ô người học tự đặt câu hỏi cho Gia sư Socratic (giới hạn trong bài hiện tại)
        ask_bar = QFrame()
        ask_bar.setObjectName("AskBar")
        ask_bar.setStyleSheet(
            f"QFrame#AskBar {{ border-top: 1px solid {theme.SUBTLE_BORDER}; background: #FAFBFD; }}"
        )
        ask_row = QHBoxLayout(ask_bar)
        ask_row.setContentsMargins(10, 5, 10, 5)
        ask_row.setSpacing(6)
        self.ask_edit = QLineEdit()
        self.ask_edit.returnPressed.connect(self._emit_question)
        self.ask_button = QPushButton()
        self.ask_button.setObjectName("SymbolBtn")
        self.ask_button.clicked.connect(self._emit_question)
        ask_row.addWidget(self.ask_edit, 1)
        ask_row.addWidget(self.ask_button)
        root.addWidget(ask_bar)

        self._bottom = QFrame()
        self._bottom.setObjectName("TutorBottom")
        self.set_check_state("")
        b_layout = QVBoxLayout(self._bottom)
        b_layout.setContentsMargins(10, 8, 10, 9)
        b_layout.setSpacing(7)

        ans_row = QHBoxLayout()
        ans_row.setSpacing(6)
        self.target_label = QLabel("=")
        self.target_label.setStyleSheet("font-weight: 600;")
        self.answer_edit = QLineEdit()
        self.answer_edit.returnPressed.connect(self.check_requested.emit)
        self.unit_label = QLabel("")
        self.unit_label.setObjectName("Muted")
        ans_row.addWidget(self.target_label)
        ans_row.addWidget(self.answer_edit, 1)
        ans_row.addWidget(self.unit_label)
        b_layout.addLayout(ans_row)

        btn_row = QHBoxLayout()
        btn_row.setSpacing(6)
        self.check_button = QPushButton()
        self.check_button.setObjectName("PrimaryButton")
        self.check_button.clicked.connect(self.check_requested.emit)
        self.hint_button = QPushButton()
        self.hint_button.clicked.connect(self.hint_requested.emit)
        btn_row.addWidget(self.check_button, 1)
        btn_row.addWidget(self.hint_button)
        b_layout.addLayout(btn_row)

        root.addWidget(self._bottom)
        self.retranslate_ui()

    def _emit_question(self) -> None:
        q = self.ask_edit.text().strip()
        if not q:
            return
        self.ask_edit.clear()
        self.question_asked.emit(q)

    def set_quick_prompts(self, prompts: List[str]) -> None:
        for b in self._quick_buttons:
            self._quick_layout.removeWidget(b)
            b.setParent(None)
            b.deleteLater()
        self._quick_buttons.clear()
        for idx, text in enumerate(prompts):
            btn = QPushButton(text.replace("&", "&&"))
            btn.setObjectName("SymbolBtn")
            btn.clicked.connect(lambda _c=False, t=text: self.question_asked.emit(t))
            self._quick_layout.insertWidget(idx, btn)
            self._quick_buttons.append(btn)
        self._quick_bar.setVisible(bool(prompts))

    def say_student(self, text: str) -> None:
        body = html.escape(text).replace("\n", "<br/>")
        role = html.escape(tr("panel.tutor.role_student"))
        self.history.append(
            '<table width="100%" cellspacing="0" cellpadding="0"><tr><td align="right">'
            '<table cellspacing="0" cellpadding="6" bgcolor="#1D5FB8"><tr>'
            f'<td><font color="#FFFFFF"><b>{role}</b><br/>{body}</font></td>'
            "</tr></table></td></tr></table>"
        )
        bar = self.history.verticalScrollBar()
        bar.setValue(bar.maximum())

    def retranslate_ui(self) -> None:
        self._title_lbl.setText(tr("panel.tutor.title"))
        self.score_label.setText(tr("panel.tutor.score", score=self._last_score))
        self.ask_edit.setPlaceholderText(tr("panel.tutor.ask_placeholder"))
        self.ask_button.setText(tr("panel.tutor.ask_btn"))
        self.answer_edit.setPlaceholderText(tr("panel.tutor.answer_placeholder"))
        self.check_button.setText(tr("panel.tutor.check"))
        self.hint_button.setText(tr("panel.tutor.hint"))
        self.hint_button.setIcon(make_tool_icon("hint"))
        self.hint_button.setToolTip(tr("panel.tutor.hint_tip"))
        self.check_button.setToolTip(tr("panel.tutor.check_tip"))
        self.ask_edit.setToolTip(tr("panel.tutor.ask_tip"))
        if self._skill_panel is not None:
            self._skill_panel.retranslate_ui()

    def say(self, msg: FeedbackMessage) -> None:
        colors = {
            "info": theme.MUTED,
            "correct": self.options.color_correct,
            "error": self.options.color_incorrect,
            "hint": theme.WARN,
            "warning": theme.WARN,
        }
        backgrounds = {
            "info": "#F1F5F9",
            "correct": "#E7F6EC",
            "error": "#FBEAEA",
            "hint": "#FFF7E6",
            "warning": "#FFF7E6",
        }
        color = colors.get(msg.kind, theme.TEXT)
        bg = backgrounds.get(msg.kind, "#F1F5F9")
        body = html.escape(msg.text).replace("\n", "<br/>")
        role = html.escape(tr("panel.tutor.role_tutor"))
        self.history.append(
            '<table width="100%" cellspacing="0" cellpadding="0"><tr><td align="left">'
            f'<table cellspacing="0" cellpadding="6" bgcolor="{bg}"><tr>'
            f'<td><font color="{color}"><b>{role}</b><br/>{body}</font></td>'
            "</tr></table></td></tr></table>"
        )
        bar = self.history.verticalScrollBar()
        bar.setValue(bar.maximum())

    def set_score(self, score_percent: int) -> None:
        self._last_score = int(score_percent)
        self.score_label.setText(tr("panel.tutor.score", score=self._last_score))
        self.score_label.setVisible(True)

    def set_check_state(self, state: str) -> None:
        """Viền thẻ chấm bài: '' (trung tính) | 'correct' | 'incorrect'."""
        if state == "correct":
            css = (
                f"QFrame#TutorBottom {{ border: 2px solid {theme.CORRECT};"
                " border-radius: 6px; background: #F3FBF6; }}"
            )
        elif state == "incorrect":
            css = (
                f"QFrame#TutorBottom {{ border: 2px solid {theme.INCORRECT};"
                " border-radius: 6px; background: #FFF5F5; }}"
            )
        else:
            css = (
                f"QFrame#TutorBottom {{ border-top: 1px solid {theme.BORDER};"
                f" background: {theme.CHROME_BG}; }}"
            )
        self._bottom.setStyleSheet(css)

    def reset(self, target: str, unit: str, intro: str = "") -> None:
        self.history.clear()
        self.ask_edit.clear()
        self.answer_edit.clear()
        self.target_label.setText(f"{target} =")
        self.unit_label.setText(unit)
        self._last_score = 0
        self.score_label.setText("")
        self.score_label.setVisible(False)
        self.set_check_state("")
        self.set_skills({})
        self.set_quick_prompts([])
        if intro:
            self.say(FeedbackMessage(intro, "info"))

    def answer_text(self) -> str:
        return self.answer_edit.text()

    def set_answer_text(self, text: str) -> None:
        self.answer_edit.setText(str(text or ""))

    def set_skills(self, skills: Dict[str, float]) -> None:
        self._last_skills = dict(skills)
        if self._skill_panel is not None:
            self._skill_panel.set_skills(skills)

    def set_principle_skills(self, mastery: Dict[str, float]) -> None:
        if self._skill_panel is not None:
            self._skill_panel.set_principle_skills(mastery)

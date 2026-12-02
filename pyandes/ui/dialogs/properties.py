# -*- coding: utf-8 -*-
"""Hộp thoại Thuộc tính Vectơ (gồm trục z ⊙/⊗) và Hệ trục tọa độ."""
from __future__ import annotations

from PyQt6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QDoubleSpinBox,
    QFormLayout,
    QLineEdit,
    QVBoxLayout,
)

from ...core.i18n import tr
from ...core.schemas import QuantityKind
from .common import _QTY_KEYS, _localize_button_box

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
        idx = self.kind_combo.findData(QuantityKind.normalize(quantity_kind))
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

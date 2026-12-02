# -*- coding: utf-8 -*-
"""Tiện ích dùng chung cho các hộp thoại PyAndes."""
from __future__ import annotations

from PyQt6.QtWidgets import QDialogButtonBox

from ...core.i18n import tr
from ...core.schemas import QuantityKind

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

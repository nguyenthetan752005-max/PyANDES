# -*- coding: utf-8 -*-
"""Các đối tượng chú thích & hình minh hoạ đổi kích thước trực tiếp trên Canvas."""
from __future__ import annotations

import math
from typing import Callable, Optional

from PyQt6.QtCore import QPointF, QRectF, Qt
from PyQt6.QtGui import QColor, QFont, QPainter, QPen
from PyQt6.QtWidgets import (
    QGraphicsEllipseItem,
    QGraphicsLineItem,
    QGraphicsRectItem,
    QGraphicsTextItem,
    QInputDialog,
)

from ...core.i18n import tr
from ...core.schemas import EntryStatus
from ..options import AppOptions
from .base import _HANDLE_HIT, _HANDLE_R, _ITEM_FLAGS, _draw_handle, _status_color

class CanvasEquationItem(QGraphicsTextItem):
    """Hộp phương trình đặt trực tiếp trên canvas (kiểu Andes3)."""

    def __init__(
        self,
        entry_id: str,
        text: str,
        pos: QPointF,
        options: AppOptions,
        on_changed: Optional[Callable[["CanvasEquationItem"], None]] = None,
    ) -> None:
        super().__init__(text)
        self.entry_id = entry_id
        self.options = options
        self._on_changed = on_changed
        self._status = EntryStatus.UNKNOWN
        self.setPos(pos)
        self.setFlags(_ITEM_FLAGS)
        self.setZValue(8)
        self.setFont(QFont("Consolas", 12))
        self.setDefaultTextColor(_status_color(self._status, self.options))

    def set_status(self, status: EntryStatus, tooltip: str = "") -> None:
        self._status = status
        if tooltip:
            self.setToolTip(tooltip)
        self.setDefaultTextColor(_status_color(status, self.options))
        self.update()

    def _resize_handle_local_pos(self) -> QPointF:
        r = super().boundingRect().adjusted(-4.0, -2.0, 4.0, 2.0)
        return r.bottomRight()

    def hit_handle(self, scene_pos: QPointF) -> Optional[str]:
        if not self.isSelected():
            return None
        hp = self.mapToScene(self._resize_handle_local_pos())
        if math.hypot(scene_pos.x() - hp.x(), scene_pos.y() - hp.y()) <= _HANDLE_HIT:
            return "scale"
        return None

    def resize_from_scene_pos(self, scene_pos: QPointF) -> float:
        local = self.mapFromScene(scene_pos)
        new_pt = max(8.0, min(36.0, local.y() * 0.55))
        f = self.font()
        if abs(f.pointSizeF() - new_pt) >= 0.4:
            self.prepareGeometryChange()
            f.setPointSizeF(round(new_pt, 1))
            self.setFont(f)
            self.update()
        return self.font().pointSizeF()

    def snapshot_state(self) -> dict:
        return {
            "pos": QPointF(self.pos()),
            "font_size": self.font().pointSizeF(),
            "text": self.toPlainText(),
        }

    def apply_state(self, state: dict) -> None:
        self.prepareGeometryChange()
        self.setPos(QPointF(state["pos"]))
        f = self.font()
        f.setPointSizeF(float(state["font_size"]))
        self.setFont(f)
        if state.get("text") != self.toPlainText():
            self.setPlainText(state["text"])
        self.update()

    def boundingRect(self) -> QRectF:
        pad = _HANDLE_R + 5.0
        return super().boundingRect().adjusted(-6.0, -4.0, pad, pad)

    def paint(self, painter: QPainter, option, widget=None) -> None:
        rect = super().boundingRect().adjusted(-4.0, -2.0, 4.0, 2.0)
        border = _status_color(self._status, self.options)
        bg = QColor("#FFFFFF")
        if self._status == EntryStatus.CORRECT:
            bg = QColor("#EBF9F0")
        elif self._status == EntryStatus.INCORRECT:
            bg = QColor("#FDF0F0")
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setPen(QPen(border, 1.3))
        painter.setBrush(bg)
        painter.drawRoundedRect(rect, 3, 3)
        super().paint(painter, option, widget)
        if self.isSelected():
            _draw_handle(painter, rect.bottomRight())

    def mouseDoubleClickEvent(self, event) -> None:
        text, ok = QInputDialog.getText(
            None,
            tr("canvas.eq_edit_title"),
            tr("canvas.eq_edit_prompt"),
            text=self.toPlainText(),
        )
        if ok and text.strip():
            self.setPlainText(text.strip())
            if self._on_changed is not None:
                self._on_changed(self)
        event.accept()


class TextNoteItem(QGraphicsTextItem):
    def __init__(self, text: str, pos: QPointF) -> None:
        super().__init__(text)
        self.setPos(pos)
        self.setFlags(_ITEM_FLAGS)
        self.setZValue(6)
        self.setFont(QFont("Segoe UI", 11))
        self.setDefaultTextColor(QColor("#1F2937"))

    def _resize_handle_local_pos(self) -> QPointF:
        return super().boundingRect().bottomRight()

    def hit_handle(self, scene_pos: QPointF) -> Optional[str]:
        if not self.isSelected():
            return None
        hp = self.mapToScene(self._resize_handle_local_pos())
        if math.hypot(scene_pos.x() - hp.x(), scene_pos.y() - hp.y()) <= _HANDLE_HIT:
            return "scale"
        return None

    def resize_from_scene_pos(self, scene_pos: QPointF) -> float:
        local = self.mapFromScene(scene_pos)
        new_pt = max(8.0, min(36.0, local.y() * 0.55))
        f = self.font()
        if abs(f.pointSizeF() - new_pt) >= 0.4:
            self.prepareGeometryChange()
            f.setPointSizeF(round(new_pt, 1))
            self.setFont(f)
            self.update()
        return self.font().pointSizeF()

    def snapshot_state(self) -> dict:
        return {
            "pos": QPointF(self.pos()),
            "font_size": self.font().pointSizeF(),
            "text": self.toPlainText(),
        }

    def apply_state(self, state: dict) -> None:
        self.prepareGeometryChange()
        self.setPos(QPointF(state["pos"]))
        f = self.font()
        f.setPointSizeF(float(state["font_size"]))
        self.setFont(f)
        if state.get("text") != self.toPlainText():
            self.setPlainText(state["text"])
        self.update()

    def boundingRect(self) -> QRectF:
        pad = _HANDLE_R + 4.0
        return super().boundingRect().adjusted(-2.0, -2.0, pad, pad)

    def paint(self, painter: QPainter, option, widget=None) -> None:
        super().paint(painter, option, widget)
        if self.isSelected():
            _draw_handle(painter, super().boundingRect().bottomRight())

    def mouseDoubleClickEvent(self, event) -> None:
        text, ok = QInputDialog.getText(
            None,
            tr("canvas.text_edit_title"),
            tr("canvas.text_prompt"),
            text=self.toPlainText(),
        )
        if ok and text.strip():
            self.setPlainText(text.strip())
        event.accept()


class DiagramLineItem(QGraphicsLineItem):
    """Đoạn thẳng minh hoạ có 2 chốt kéo đầu/cuối để đổi độ dài & góc sau khi vẽ."""

    def __init__(self, x1: float, y1: float, x2: float, y2: float) -> None:
        super().__init__(x1, y1, x2, y2)
        self.setPen(QPen(QColor("#334155"), 2.0))
        self.setFlags(_ITEM_FLAGS)

    def hit_handle(self, scene_pos: QPointF) -> Optional[str]:
        if not self.isSelected():
            return None
        line = self.line()
        p1 = self.mapToScene(line.p1())
        p2 = self.mapToScene(line.p2())
        if math.hypot(scene_pos.x() - p1.x(), scene_pos.y() - p1.y()) <= _HANDLE_HIT:
            return "p1"
        if math.hypot(scene_pos.x() - p2.x(), scene_pos.y() - p2.y()) <= _HANDLE_HIT:
            return "p2"
        return None

    def drag_handle(self, kind: str, scene_pos: QPointF) -> None:
        local = self.mapFromScene(scene_pos)
        line = self.line()
        self.prepareGeometryChange()
        if kind == "p1":
            self.setLine(local.x(), local.y(), line.x2(), line.y2())
        else:
            self.setLine(line.x1(), line.y1(), local.x(), local.y())
        self.update()

    def snapshot_state(self) -> dict:
        ln = self.line()
        return {
            "pos": QPointF(self.pos()),
            "p1": QPointF(ln.p1()),
            "p2": QPointF(ln.p2()),
        }

    def apply_state(self, state: dict) -> None:
        self.prepareGeometryChange()
        self.setPos(QPointF(state["pos"]))
        p1, p2 = state["p1"], state["p2"]
        self.setLine(p1.x(), p1.y(), p2.x(), p2.y())
        self.update()

    def boundingRect(self) -> QRectF:
        pad = _HANDLE_R + 4.0
        return super().boundingRect().adjusted(-pad, -pad, pad, pad)

    def paint(self, painter: QPainter, option, widget=None) -> None:
        super().paint(painter, option, widget)
        if self.isSelected():
            ln = self.line()
            _draw_handle(painter, ln.p1())
            _draw_handle(painter, ln.p2())


class _ResizableBoxMixin:
    """Mixin cung cấp 4 chốt kéo góc (tl/tr/bl/br) để phóng to/thu nhỏ hình chữ nhật & elip."""

    _MIN_SIZE = 12.0

    def _corner_points(self) -> dict[str, QPointF]:
        r = self.rect()
        return {
            "tl": r.topLeft(),
            "tr": r.topRight(),
            "bl": r.bottomLeft(),
            "br": r.bottomRight(),
        }

    def hit_handle(self, scene_pos: QPointF) -> Optional[str]:
        if not self.isSelected():
            return None
        for name, pt in self._corner_points().items():
            sp = self.mapToScene(pt)
            if math.hypot(scene_pos.x() - sp.x(), scene_pos.y() - sp.y()) <= _HANDLE_HIT:
                return name
        return None

    def drag_handle(self, kind: str, scene_pos: QPointF) -> None:
        local = self.mapFromScene(scene_pos)
        r = QRectF(self.rect())
        min_s = self._MIN_SIZE
        if "l" in kind:
            r.setLeft(min(local.x(), r.right() - min_s))
        if "r" in kind:
            r.setRight(max(local.x(), r.left() + min_s))
        if "t" in kind:
            r.setTop(min(local.y(), r.bottom() - min_s))
        if "b" in kind:
            r.setBottom(max(local.y(), r.top() + min_s))
        self.prepareGeometryChange()
        self.setRect(r.normalized())
        self.update()

    def snapshot_state(self) -> dict:
        return {
            "pos": QPointF(self.pos()),
            "rect": QRectF(self.rect()),
        }

    def apply_state(self, state: dict) -> None:
        self.prepareGeometryChange()
        self.setPos(QPointF(state["pos"]))
        self.setRect(QRectF(state["rect"]))
        self.update()

    def boundingRect(self) -> QRectF:
        pad = _HANDLE_R + 4.0
        return super().boundingRect().adjusted(-pad, -pad, pad, pad)

    def paint(self, painter: QPainter, option, widget=None) -> None:
        super().paint(painter, option, widget)
        if self.isSelected():
            for pt in self._corner_points().values():
                _draw_handle(painter, pt)


class DiagramRectItem(_ResizableBoxMixin, QGraphicsRectItem):
    """Hình chữ nhật minh hoạ có 4 chốt kéo góc để đổi kích thước sau khi vẽ."""

    def __init__(self, rect: QRectF) -> None:
        super().__init__(rect)
        self.setPen(QPen(QColor("#334155"), 1.8))
        self.setBrush(QColor(216, 228, 240, 90))
        self.setFlags(_ITEM_FLAGS)


class DiagramEllipseItem(_ResizableBoxMixin, QGraphicsEllipseItem):
    """Hình tròn/elip minh hoạ có 4 chốt kéo góc để đổi kích thước sau khi vẽ."""

    def __init__(self, rect: QRectF) -> None:
        super().__init__(rect)
        self.setPen(QPen(QColor("#334155"), 1.8))
        self.setBrush(QColor(216, 228, 240, 90))
        self.setFlags(_ITEM_FLAGS)

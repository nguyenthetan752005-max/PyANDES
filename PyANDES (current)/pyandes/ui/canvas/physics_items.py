# -*- coding: utf-8 -*-
"""Các đối tượng Vật lý trên Canvas: Vectơ (`VectorItem`) và Hệ trục (`AxesItem`)."""
from __future__ import annotations

import math
from typing import Callable, Optional

from PyQt6.QtCore import QPointF, QRectF, Qt
from PyQt6.QtGui import (
    QColor,
    QFont,
    QPainter,
    QPainterPath,
    QPainterPathStroker,
    QPen,
    QPolygonF,
)
from PyQt6.QtWidgets import QGraphicsItem, QGraphicsSimpleTextItem

from ...core.schemas import AxesEntry, EntryStatus, QuantityKind, VectorEntry
from ..options import AppOptions
from .base import (
    _HANDLE_HIT,
    _ITEM_FLAGS,
    _draw_handle,
    _draw_rotate_handle,
    _status_color,
)

class _VectorLabelItem(QGraphicsSimpleTextItem):
    """Nhãn chữ của vectơ: có nền trắng mờ (halo) chống đè line và kéo tay tự do."""

    def __init__(self, text: str, parent: "VectorItem") -> None:
        super().__init__(text, parent)
        self._dragging = False
        self.setFlag(QGraphicsItem.GraphicsItemFlag.ItemIsMovable, True)
        self.setCursor(Qt.CursorShape.OpenHandCursor)
        self.setZValue(12)

    def boundingRect(self) -> QRectF:
        return super().boundingRect().adjusted(-4.0, -2.0, 4.0, 2.0)

    def paint(self, painter: QPainter, option, widget=None) -> None:
        painter.save()
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        bg_rect = super().boundingRect().adjusted(-3.0, -1.0, 3.0, 1.0)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor(255, 255, 255, 230))
        painter.drawRoundedRect(bg_rect, 3.0, 3.0)
        painter.restore()
        super().paint(painter, option, widget)

    def mousePressEvent(self, event) -> None:
        self._dragging = True
        self.setCursor(Qt.CursorShape.ClosedHandCursor)
        super().mousePressEvent(event)

    def mouseReleaseEvent(self, event) -> None:
        super().mouseReleaseEvent(event)
        self._dragging = False
        self.setCursor(Qt.CursorShape.OpenHandCursor)
        parent = self.parentItem()
        if isinstance(parent, VectorItem):
            parent._capture_custom_label_offset()

    def mouseDoubleClickEvent(self, event) -> None:
        parent = self.parentItem()
        if isinstance(parent, VectorItem):
            parent.mouseDoubleClickEvent(event)
            return
        super().mouseDoubleClickEvent(event)


class VectorItem(QGraphicsItem):
    """Vectơ đại lượng Vật lý có chốt kéo đầu/ngọn trực tiếp và hộp thoại thuộc tính."""

    def __init__(
        self,
        entry_id: str,
        start: QPointF,
        end: QPointF,
        options: AppOptions,
        label: str = "F",
        quantity_kind: str = QuantityKind.FORCE.value,
        body: str = "vật",
        z_axis: bool = False,
        z_dir: str = "out",
        on_edit_request: Optional[Callable[["VectorItem"], None]] = None,
    ) -> None:
        super().__init__()
        self.entry_id = entry_id
        self.options = options
        self.quantity_kind = quantity_kind
        self.body = body
        self.z_axis = z_axis
        self.z_dir = z_dir  # "out" (⊙) | "in" (⊗)
        self._on_edit_request = on_edit_request
        self._status = EntryStatus.UNKNOWN
        self._custom_label_offset: Optional[QPointF] = None

        self.setPos(start)
        self._vec = QPointF(end) - QPointF(start)
        self.setFlags(_ITEM_FLAGS)
        self.setZValue(10)

        self._label_item = _VectorLabelItem(label, self)
        font = QFont("Segoe UI", 11, QFont.Weight.Bold)
        self._label_item.setFont(font)
        self._sync_label_color()
        self._place_label()

    def snapshot_state(self) -> dict:
        return {
            "pos": QPointF(self.pos()),
            "vec": QPointF(self._vec),
            "label": self.label(),
            "quantity_kind": self.quantity_kind,
            "body": self.body,
            "z_axis": self.z_axis,
            "z_dir": self.z_dir,
            "label_offset": (
                QPointF(self._custom_label_offset)
                if self._custom_label_offset is not None
                else None
            ),
        }

    def apply_state(self, state: dict) -> None:
        self.prepareGeometryChange()
        self.setPos(QPointF(state["pos"]))
        self._vec = QPointF(state["vec"])
        self.quantity_kind = state["quantity_kind"]
        self.body = state["body"]
        self.z_axis = bool(state["z_axis"])
        self.z_dir = str(state.get("z_dir", "out"))
        off = state.get("label_offset")
        self._custom_label_offset = QPointF(off) if off is not None else None
        self._label_item.setText(state["label"])
        self._place_label()
        self.update()

    def label(self) -> str:
        return self._label_item.text()

    def set_label(self, text: str) -> None:
        self._label_item.setText(text)
        self._place_label()
        self.update()

    def tail_scene_pos(self) -> QPointF:
        return self.pos()

    def tip_scene_pos(self) -> QPointF:
        return self.pos() + self._vec

    def set_end(self, scene_end: QPointF) -> None:
        self.prepareGeometryChange()
        self._vec = QPointF(scene_end) - self.pos()
        self._place_label()
        self.update()

    def set_tail_keep_tip(self, new_tail: QPointF) -> None:
        tip = self.tip_scene_pos()
        self.prepareGeometryChange()
        self.setPos(new_tail)
        self._vec = tip - new_tail
        self._place_label()
        self.update()

    def hit_handle(self, scene_pos: QPointF) -> Optional[str]:
        """Kiểm tra chuột có bấm trúng chốt 'tip' hay 'tail' khi đang chọn không."""
        if not self.isSelected() or self.z_axis:
            return None
        tip_d = math.hypot(
            scene_pos.x() - self.tip_scene_pos().x(),
            scene_pos.y() - self.tip_scene_pos().y(),
        )
        if tip_d <= _HANDLE_HIT:
            return "tip"
        tail_d = math.hypot(
            scene_pos.x() - self.tail_scene_pos().x(),
            scene_pos.y() - self.tail_scene_pos().y(),
        )
        if tail_d <= _HANDLE_HIT:
            return "tail"
        return None

    def set_angle_and_length(self, math_angle_deg: float, length: float) -> None:
        rad = math.radians(math_angle_deg)
        self.prepareGeometryChange()
        self._vec = QPointF(length * math.cos(rad), -length * math.sin(rad))
        self._place_label()
        self.update()

    def math_angle_deg(self) -> float:
        return math.degrees(math.atan2(-self._vec.y(), self._vec.x())) % 360.0

    def length(self) -> float:
        return math.hypot(self._vec.x(), self._vec.y())

    def set_status(self, status: EntryStatus, tooltip: str = "") -> None:
        self._status = status
        if tooltip:
            self.setToolTip(tooltip)
        self._sync_label_color()
        self.update()

    def _sync_label_color(self) -> None:
        self._label_item.setBrush(_status_color(self._status, self.options))

    def to_entry(self) -> VectorEntry:
        return VectorEntry(
            entry_id=self.entry_id,
            label=self.label(),
            dx=self._vec.x(),
            dy=self._vec.y(),
            quantity_kind=self.quantity_kind,
            body=self.body,
            z_axis=self.z_axis,
            z_dir=self.z_dir,
        )

    def boundingRect(self) -> QRectF:
        r = QRectF(QPointF(0.0, 0.0), self._vec).normalized()
        return r.adjusted(-26.0, -26.0, 26.0, 26.0)

    def shape(self) -> QPainterPath:
        if self.z_axis:
            path = QPainterPath()
            path.addEllipse(QPointF(0.0, 0.0), 14.0, 14.0)
            return path
        path = QPainterPath(QPointF(0.0, 0.0))
        path.lineTo(self._vec)
        stroker = QPainterPathStroker()
        stroker.setWidth(18.0)
        return stroker.createStroke(path)

    def paint(self, painter: QPainter, option, widget=None) -> None:
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        color = _status_color(self._status, self.options)
        pen = QPen(color, 2.6)
        pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        if self.isSelected():
            pen.setStyle(Qt.PenStyle.DashLine)
            pen.setWidthF(3.0)
        painter.setPen(pen)

        if self.z_axis:
            r = 12.0
            # Nếu đang chọn: vẽ vòng halo nét đứt mảnh bên ngoài thay vì làm đứt gãy ký hiệu ⊙/⊗
            if self.isSelected():
                sel_pen = QPen(QColor("#2563EB"), 1.4, Qt.PenStyle.DashLine)
                painter.setPen(sel_pen)
                painter.setBrush(Qt.BrushStyle.NoBrush)
                painter.drawEllipse(QPointF(0.0, 0.0), r + 4.5, r + 4.5)

            z_pen = QPen(color, 2.0, Qt.PenStyle.SolidLine)
            z_pen.setCapStyle(Qt.PenCapStyle.RoundCap)
            painter.setPen(z_pen)
            painter.setBrush(QColor("#FFFFFF"))
            painter.drawEllipse(QPointF(0.0, 0.0), r, r)

            if self.z_dir == "in":
                # ⊗ Đâm vào trong màn hình (-z): 2 nét chéo đối xứng chạm gọn viền trong
                d = r * 0.66
                painter.drawLine(QPointF(-d, -d), QPointF(d, d))
                painter.drawLine(QPointF(d, -d), QPointF(-d, d))
            else:
                # ⊙ Hướng ra ngoài màn hình (+z): chấm tròn đặc sắc nét ở tâm
                painter.setBrush(color)
                painter.setPen(Qt.PenStyle.NoPen)
                painter.drawEllipse(QPointF(0.0, 0.0), 3.4, 3.4)
            return

        painter.drawLine(QPointF(0.0, 0.0), self._vec)

        painter.setBrush(color)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.drawEllipse(QPointF(0.0, 0.0), 3.0, 3.0)

        ang = math.atan2(self._vec.y(), self._vec.x())
        size = 12.0
        tip = self._vec
        a1 = QPointF(
            tip.x() - size * math.cos(ang - 0.38),
            tip.y() - size * math.sin(ang - 0.38),
        )
        a2 = QPointF(
            tip.x() - size * math.cos(ang + 0.38),
            tip.y() - size * math.sin(ang + 0.38),
        )
        painter.drawPolygon(QPolygonF([tip, a1, a2]))

        # Vẽ 2 chốt kéo đầu/ngọn khi được chọn (học từ ArrowWidgetModifier của PyPAKMA_2)
        if self.isSelected():
            _draw_handle(painter, QPointF(0.0, 0.0))
            _draw_handle(painter, self._vec)

    def _capture_custom_label_offset(self) -> None:
        mid = QPointF(self._vec.x() * 0.55, self._vec.y() * 0.55)
        self._custom_label_offset = self._label_item.pos() - mid

    def _place_label(self) -> None:
        mid = QPointF(self._vec.x() * 0.55, self._vec.y() * 0.55)
        if self._custom_label_offset is not None:
            self._label_item.setPos(mid + self._custom_label_offset)
            return
        br = self._label_item.boundingRect()
        self._label_item.setPos(mid.x() + 8.0, mid.y() - br.height() - 2.0)

    def mouseDoubleClickEvent(self, event) -> None:
        if self._on_edit_request is not None:
            self._on_edit_request(self)
        event.accept()


class AxesItem(QGraphicsItem):
    """Hệ trục tọa độ Oxy có chốt xoay trực tiếp trên trục +Ox."""

    def __init__(
        self,
        entry_id: str,
        origin: QPointF,
        options: AppOptions,
        angle_deg: float = 0.0,
        length: float = 120.0,
        x_label: str = "x",
        y_label: str = "y",
        on_edit_request: Optional[Callable[["AxesItem"], None]] = None,
    ) -> None:
        super().__init__()
        self.entry_id = entry_id
        self.options = options
        self.angle_deg = float(angle_deg)
        self.length = float(length)
        self.x_label = x_label
        self.y_label = y_label
        self._on_edit_request = on_edit_request
        self._status = EntryStatus.UNKNOWN

        self.setPos(origin)
        self.setFlags(_ITEM_FLAGS)
        self.setZValue(2)

    def snapshot_state(self) -> dict:
        return {
            "pos": QPointF(self.pos()),
            "angle_deg": self.angle_deg,
            "length": self.length,
            "x_label": self.x_label,
            "y_label": self.y_label,
        }

    def apply_state(self, state: dict) -> None:
        self.prepareGeometryChange()
        self.setPos(QPointF(state["pos"]))
        self.angle_deg = float(state["angle_deg"])
        self.length = float(state.get("length", self.length))
        self.x_label = state["x_label"]
        self.y_label = state["y_label"]
        self.update()

    _HANDLE_OFFSET = 22.0

    def rotate_handle_scene_pos(self) -> QPointF:
        rad = math.radians(self.angle_deg)
        r = self.length + self._HANDLE_OFFSET
        return self.pos() + QPointF(r * math.cos(rad), -r * math.sin(rad))

    def hit_rotate_handle(self, scene_pos: QPointF) -> bool:
        if not self.isSelected():
            return False
        hp = self.rotate_handle_scene_pos()
        return math.hypot(scene_pos.x() - hp.x(), scene_pos.y() - hp.y()) <= _HANDLE_HIT + 2.0

    def set_status(self, status: EntryStatus, tooltip: str = "") -> None:
        self._status = status
        if tooltip:
            self.setToolTip(tooltip)
        self.update()

    def set_properties(
        self,
        angle_deg: float,
        x_label: str,
        y_label: str,
        length: Optional[float] = None,
    ) -> None:
        self.prepareGeometryChange()
        self.angle_deg = float(angle_deg)
        self.x_label = x_label or "x"
        self.y_label = y_label or "y"
        if length is not None:
            self.length = max(55.0, min(220.0, float(length)))
        self.update()

    def to_entry(self) -> AxesEntry:
        return AxesEntry(
            entry_id=self.entry_id,
            angle_deg=self.angle_deg,
            x_label=self.x_label,
            y_label=self.y_label,
        )

    def boundingRect(self) -> QRectF:
        r = self.length + self._HANDLE_OFFSET + 20.0
        return QRectF(-r, -r, 2 * r, 2 * r)

    def shape(self) -> QPainterPath:
        rad = math.radians(self.angle_deg)
        L = self.length
        neg = max(18.0, L * 0.24)
        ux, uy = math.cos(rad), -math.sin(rad)
        vx, vy = -math.sin(rad), -math.cos(rad)
        path = QPainterPath()
        path.moveTo(QPointF(-neg * ux, -neg * uy))
        path.lineTo(QPointF(L * ux, L * uy))
        path.moveTo(QPointF(-neg * vx, -neg * vy))
        path.lineTo(QPointF(L * vx, L * vy))
        stroker = QPainterPathStroker()
        stroker.setWidth(18.0)
        hit_path = stroker.createStroke(path)
        hr = L + self._HANDLE_OFFSET
        hit_path.addEllipse(QPointF(hr * ux, hr * uy), _HANDLE_HIT + 2.0, _HANDLE_HIT + 2.0)
        return hit_path

    def paint(self, painter: QPainter, option, widget=None) -> None:
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        color = (
            QColor("#1D5FB8")
            if self.isSelected()
            else _status_color(self._status, self.options)
        )
        L = self.length
        neg = max(18.0, L * 0.24)

        # Khi đang chọn và xoay nghiêng (≠ 0°): hiện nét đứt ngang tham chiếu + cung góc gọn gàng
        ang_norm = self.angle_deg % 360.0
        if self.isSelected() and 0.5 < ang_norm < 359.5:
            ref_len = min(46.0, L * 0.52)
            ref_pen = QPen(QColor("#94A3B8"), 1.1, Qt.PenStyle.DashLine)
            painter.save()
            painter.setPen(ref_pen)
            painter.drawLine(QPointF(0.0, 0.0), QPointF(ref_len, 0.0))
            arc_r = 24.0
            span = ang_norm if ang_norm <= 180.0 else ang_norm - 360.0
            painter.setPen(QPen(QColor("#64748B"), 1.1))
            painter.drawArc(
                QRectF(-arc_r, -arc_r, arc_r * 2, arc_r * 2),
                0,
                int(round(span * 16)),
            )
            mid_rad = math.radians(span * 0.5)
            lbl_r = arc_r + 13.0
            painter.setFont(QFont("Segoe UI", 8))
            painter.drawText(
                QPointF(lbl_r * math.cos(mid_rad) - 6.0, -lbl_r * math.sin(mid_rad) + 3.0),
                f"{abs(span):.0f}°",
            )
            painter.restore()

        painter.save()
        painter.rotate(-self.angle_deg)

        # 2 trục chính tạo chữ '+' chuẩn sách Vật lý (có 2 nhánh âm ngắn qua gốc O)
        painter.setPen(QPen(color, 1.7, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
        painter.drawLine(QPointF(-neg, 0.0), QPointF(L, 0.0))
        painter.drawLine(QPointF(0.0, neg), QPointF(0.0, -L))

        # 2 đầu mũi tên +x và +y nguyên vẹn, không bị che
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(color)
        painter.drawPolygon(QPolygonF([QPointF(L, 0.0), QPointF(L - 9.0, -4.0), QPointF(L - 9.0, 4.0)]))
        painter.drawPolygon(QPolygonF([QPointF(0.0, -L), QPointF(-4.0, -L + 9.0), QPointF(4.0, -L + 9.0)]))

        # Nhãn x, y nghiêng nhẹ thanh thoát + chữ O nhỏ ở gốc tọa độ
        label_font = QFont("Segoe UI", 10, QFont.Weight.DemiBold)
        label_font.setItalic(True)
        painter.setFont(label_font)
        painter.setPen(color)
        painter.drawText(QPointF(L - 4.0, 16.0), self.x_label)
        painter.drawText(QPointF(-16.0, -L + 7.0), self.y_label)

        origin_font = QFont("Segoe UI", 9)
        origin_font.setItalic(True)
        painter.setFont(origin_font)
        painter.setPen(QColor("#64748B") if not self.isSelected() else color)
        painter.drawText(QPointF(-13.0, 13.0), "O")

        # Chốt mũi tên cong xoay & đổi cỡ tách hẳn ra ngoài đầu trục +x (chỉ hiện khi chọn)
        if self.isSelected():
            hx = L + self._HANDLE_OFFSET
            stem_pen = QPen(QColor("#93C5FD"), 1.2, Qt.PenStyle.DashLine)
            painter.setPen(stem_pen)
            painter.drawLine(QPointF(L + 3.0, 0.0), QPointF(hx - 9.0, 0.0))
            _draw_rotate_handle(painter, QPointF(hx, 0.0))
        painter.restore()

    def mouseDoubleClickEvent(self, event) -> None:
        if self._on_edit_request is not None:
            self._on_edit_request(self)
        event.accept()

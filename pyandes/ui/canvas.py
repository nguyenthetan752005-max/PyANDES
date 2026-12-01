# -*- coding: utf-8 -*-
"""Không gian Canvas Vật lý kiểu Andes Workbench.

Hỗ trợ:
- Công cụ chuẩn Andes: Line, Rect (vật), Ellipse (chất điểm), Text, Equation,
  Vector (kèm chốt kéo đầu/ngọn & hộp thoại thuộc tính), Axes (chốt xoay trực tiếp), Select.
- Undo/Redo chuẩn `QUndoStack` (Ctrl+Z / Ctrl+Y) cho Thêm, Xoá, Di chuyển, Sửa hình học.
- Menu chuột phải ngữ cảnh (Thuộc tính, Nhân bản, Xoá, Bật/tắt lưới, Zoom 100%, Xoá bảng).
- Pan bằng chuột giữa & báo cáo mức zoom %.
"""
from __future__ import annotations

import math
from enum import Enum
from typing import Callable, List, Optional

from PyQt6.QtCore import QPoint, QPointF, QRectF, Qt, pyqtSignal
from PyQt6.QtGui import (
    QColor,
    QFont,
    QPainter,
    QPainterPath,
    QPainterPathStroker,
    QPen,
    QPolygonF,
    QUndoStack,
)
from PyQt6.QtWidgets import (
    QFrame,
    QGraphicsEllipseItem,
    QGraphicsItem,
    QGraphicsLineItem,
    QGraphicsRectItem,
    QGraphicsScene,
    QGraphicsSimpleTextItem,
    QGraphicsTextItem,
    QGraphicsView,
    QInputDialog,
    QMenu,
)

from ..core.i18n import tr
from ..core.protocol import EntryUpdate
from ..core.schemas import (
    AxesEntry,
    EntryStatus,
    EquationEntry,
    QuantityKind,
    VectorEntry,
)
from .commands import (
    AddItemCommand,
    DeleteItemsCommand,
    ModifyItemStateCommand,
    MoveItemsCommand,
)
from .options import AppOptions
from .zoom_bar import ZOOM_MAX, ZOOM_MIN, ZoomControlBar


class Tool(Enum):
    SELECT = "select"
    LINE = "line"
    RECT = "rect"
    ELLIPSE = "ellipse"
    TEXT = "text"
    EQUATION = "equation"
    VECTOR = "vector"
    AXES = "axes"


_ITEM_FLAGS = (
    QGraphicsItem.GraphicsItemFlag.ItemIsSelectable
    | QGraphicsItem.GraphicsItemFlag.ItemIsMovable
)

_HANDLE_R = 5.0
_HANDLE_HIT = 11.0


def _status_color(status: EntryStatus, options: AppOptions) -> QColor:
    if status == EntryStatus.CORRECT:
        return QColor(options.color_correct)
    if status == EntryStatus.INCORRECT:
        return QColor(options.color_incorrect)
    if status == EntryStatus.LOCKED:
        return QColor("#4A5568")
    return QColor(options.color_unknown)


def _draw_handle(painter: QPainter, pt: QPointF, circle: bool = False) -> None:
    painter.save()
    painter.setPen(QPen(QColor("#1D5FB8"), 1.6))
    painter.setBrush(QColor("#FFFFFF"))
    if circle:
        painter.drawEllipse(pt, _HANDLE_R + 0.5, _HANDLE_R + 0.5)
    else:
        painter.drawRect(
            QRectF(pt.x() - _HANDLE_R, pt.y() - _HANDLE_R, _HANDLE_R * 2, _HANDLE_R * 2)
        )
    painter.restore()


def _draw_rotate_handle(painter: QPainter, pt: QPointF) -> None:
    """Vẽ chốt mũi tên xoay cong (↻) trực quan cho Hệ trục tọa độ."""
    painter.save()
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    # Nền tròn xanh nhạt tạo tương phản rõ trên mũi tên trục
    r_bg = 8.5
    painter.setPen(QPen(QColor("#93C5FD"), 1.2))
    painter.setBrush(QColor("#EFF6FF"))
    painter.drawEllipse(pt, r_bg, r_bg)

    # Cung tròn mũi tên xoay ~270° (từ 45° ngược chiều kim đồng hồ -> 315°)
    r_arc = 4.8
    arc_rect = QRectF(pt.x() - r_arc, pt.y() - r_arc, r_arc * 2, r_arc * 2)
    pen = QPen(QColor("#1D5FB8"), 1.6, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap)
    painter.setPen(pen)
    painter.setBrush(Qt.BrushStyle.NoBrush)
    painter.drawArc(arc_rect, 45 * 16, 270 * 16)

    # Đầu mũi tên tại góc 45° (góc trên-phải), hướng tiếp tuyến theo chiều kim đồng hồ (↻)
    a = math.radians(45.0)
    tip = QPointF(pt.x() + r_arc * math.cos(a) + 0.8, pt.y() - r_arc * math.sin(a) + 0.8)
    # Tiếp tuyến theo chiều kim đồng hồ tại góc 45° trong hệ y hướng xuống: (sin a, cos a)
    tx, ty = math.sin(a), math.cos(a)
    nx, ny = -ty, tx
    size = 4.2
    p1 = QPointF(tip.x() - tx * size + nx * (size * 0.6), tip.y() - ty * size + ny * (size * 0.6))
    p2 = QPointF(tip.x() - tx * size - nx * (size * 0.6), tip.y() - ty * size - ny * (size * 0.6))
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(QColor("#1D5FB8"))
    painter.drawPolygon(QPolygonF([tip, p1, p2]))
    painter.restore()


# --------------------------------------------------------------------------
# Các đối tượng đồ họa trên Canvas
# --------------------------------------------------------------------------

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


# --------------------------------------------------------------------------
# Scene & View
# --------------------------------------------------------------------------

class CanvasScene(QGraphicsScene):
    def __init__(self, options: AppOptions, parent=None) -> None:
        super().__init__(parent)
        self.options = options
        self.setSceneRect(-600, -450, 1200, 900)

    def drawBackground(self, painter: QPainter, rect: QRectF) -> None:
        painter.fillRect(rect, QColor("#FFFFFF"))
        if not self.options.show_grid:
            return
        step = 25
        left = int(math.floor(rect.left() / step) * step)
        top = int(math.floor(rect.top() / step) * step)
        painter.setPen(QPen(QColor("#EDF2F7"), 1.0))
        x = left
        while x <= rect.right():
            painter.drawLine(QPointF(x, rect.top()), QPointF(x, rect.bottom()))
            x += step
        y = top
        while y <= rect.bottom():
            painter.drawLine(QPointF(rect.left(), y), QPointF(rect.right(), y))
            y += step


class CanvasView(QGraphicsView):
    entry_committed = pyqtSignal(object)  # VectorEntry | AxesEntry | EquationEntry
    entry_deleted = pyqtSignal(str)
    cursor_moved = pyqtSignal(float, float, str)
    zoom_changed = pyqtSignal(int)
    grid_toggled = pyqtSignal(bool)
    tool_auto_reset = pyqtSignal()
    vector_edit_requested = pyqtSignal(object)  # VectorItem
    axes_edit_requested = pyqtSignal(object)    # AxesItem

    def __init__(self, scene: CanvasScene, options: AppOptions, parent=None) -> None:
        super().__init__(scene, parent)
        self.options = options
        self.undo_stack = QUndoStack(self)
        self._tool = Tool.SELECT
        self._start: Optional[QPointF] = None
        self._draft = None
        self._counter = 0

        # Trạng thái kéo chốt trực tiếp (tip/tail vectơ hoặc xoay hệ trục)
        self._drag_handle: Optional[tuple[QGraphicsItem, str, dict]] = None
        # Trạng thái ghi nhận di chuyển đối tượng để hỗ trợ Undo
        self._move_origins: List[tuple[QGraphicsItem, QPointF]] = []
        # Trạng thái pan bằng chuột giữa
        self._panning = False
        self._pan_last = QPoint()

        self.setRenderHints(
            QPainter.RenderHint.Antialiasing | QPainter.RenderHint.TextAntialiasing
        )
        self.setFrameShape(QFrame.Shape.NoFrame)
        self.setMouseTracking(True)
        self.setDragMode(QGraphicsView.DragMode.RubberBandDrag)
        self.setTransformationAnchor(QGraphicsView.ViewportAnchor.AnchorUnderMouse)

        # Thanh điều khiển Zoom nổi góc dưới-phải giống PyPAKMA_2
        self.zoom_bar = ZoomControlBar(self, parent=self)
        self._position_zoom_bar()

    def _position_zoom_bar(self) -> None:
        self.zoom_bar.adjustSize()
        vp = self.viewport().geometry()
        margin = 10
        x = max(margin, vp.right() - self.zoom_bar.width() - margin)
        y = max(margin, vp.bottom() - self.zoom_bar.height() - margin)
        self.zoom_bar.move(x, y)
        self.zoom_bar.raise_()

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        self._position_zoom_bar()

    def _next_id(self, prefix: str) -> str:
        self._counter += 1
        return f"{prefix}_{self._counter}"

    def set_tool(self, tool: Tool) -> None:
        self._tool = tool
        if tool == Tool.SELECT:
            self.setDragMode(QGraphicsView.DragMode.RubberBandDrag)
            self.setCursor(Qt.CursorShape.ArrowCursor)
        else:
            self.setDragMode(QGraphicsView.DragMode.NoDrag)
            self.setCursor(Qt.CursorShape.CrossCursor)

    def tool(self) -> Tool:
        return self._tool

    def zoom_percent(self) -> int:
        return max(ZOOM_MIN, min(ZOOM_MAX, int(round(self.transform().m11() * 100))))

    def set_zoom_percent(self, pct: int) -> None:
        clamped = max(ZOOM_MIN, min(ZOOM_MAX, int(pct)))
        factor = clamped / 100.0
        self.resetTransform()
        self.scale(factor, factor)
        self.zoom_changed.emit(clamped)

    def zoom_in(self) -> None:
        self.set_zoom_percent(int(round(self.zoom_percent() * 1.15)))

    def zoom_out(self) -> None:
        self.set_zoom_percent(int(round(self.zoom_percent() / 1.15)))

    def zoom_reset(self) -> None:
        self.set_zoom_percent(100)

    def fit_view(self) -> None:
        """Thu phóng vừa toàn bộ đối tượng đang vẽ trên Canvas."""
        rect = self.scene().itemsBoundingRect()
        if rect.isEmpty():
            self.zoom_reset()
            self.centerOn(0, 0)
            return
        padded = rect.adjusted(-50, -50, 50, 50)
        self.fitInView(padded, Qt.AspectRatioMode.KeepAspectRatio)
        pct = self.zoom_percent()
        self.set_zoom_percent(pct)
        self.centerOn(padded.center())

    # -- Chuột, Chốt kéo trực tiếp, Pan & Bàn phím -----------------------

    def _find_hit_handle(self, scene_pos: QPointF) -> Optional[tuple[QGraphicsItem, str]]:
        for item in self.scene().selectedItems():
            if isinstance(
                item,
                (
                    VectorItem,
                    DiagramLineItem,
                    DiagramRectItem,
                    DiagramEllipseItem,
                    CanvasEquationItem,
                    TextNoteItem,
                ),
            ):
                h = item.hit_handle(scene_pos)
                if h is not None:
                    return item, h
            elif isinstance(item, AxesItem):
                if item.hit_rotate_handle(scene_pos):
                    return item, "rotate"
        return None

    @staticmethod
    def _cursor_for_handle(kind: str) -> Qt.CursorShape:
        if kind in ("tl", "br", "scale"):
            return Qt.CursorShape.SizeFDiagCursor
        if kind in ("tr", "bl"):
            return Qt.CursorShape.SizeBDiagCursor
        return Qt.CursorShape.CrossCursor

    def mousePressEvent(self, event) -> None:
        # Pan mượt bằng chuột giữa
        if event.button() == Qt.MouseButton.MiddleButton:
            self._panning = True
            self._pan_last = event.position().toPoint()
            self.setCursor(Qt.CursorShape.ClosedHandCursor)
            event.accept()
            return

        pos = self.mapToScene(event.position().toPoint())

        if event.button() == Qt.MouseButton.LeftButton and self._tool == Tool.SELECT:
            hit = self._find_hit_handle(pos)
            if hit is not None:
                item, kind = hit
                self._drag_handle = (item, kind, item.snapshot_state())
                self.setCursor(self._cursor_for_handle(kind))
                event.accept()
                return
            mods = event.modifiers()
            no_multi = not (
                mods & (Qt.KeyboardModifier.ControlModifier | Qt.KeyboardModifier.ShiftModifier)
            )
            if no_multi and self.itemAt(event.position().toPoint()) is None:
                self.scene().clearSelection()
            super().mousePressEvent(event)
            self._move_origins = [
                (it, QPointF(it.pos())) for it in self.scene().selectedItems()
            ]
            return

        if event.button() != Qt.MouseButton.LeftButton:
            super().mousePressEvent(event)
            return

        if self._tool == Tool.AXES:
            ax = AxesItem(
                entry_id=self._next_id("axes"),
                origin=pos,
                options=self.options,
                on_edit_request=lambda item: self.axes_edit_requested.emit(item),
            )
            self.undo_stack.push(AddItemCommand(self.scene(), ax, "Add axes"))
            self.entry_committed.emit(ax.to_entry())
            self._finish_placement(ax)
            event.accept()
            return

        if self._tool == Tool.EQUATION:
            text, ok = QInputDialog.getText(
                self, tr("canvas.eq_add_title"), tr("canvas.eq_add_prompt")
            )
            if ok and text.strip():
                eid = self._next_id("ceq")
                item = CanvasEquationItem(
                    eid,
                    text.strip(),
                    pos,
                    self.options,
                    on_changed=lambda it: self.entry_committed.emit(
                        EquationEntry(it.entry_id, 0, it.toPlainText())
                    ),
                )
                self.undo_stack.push(AddItemCommand(self.scene(), item, "Add equation"))
                self.entry_committed.emit(EquationEntry(eid, 0, text.strip()))
                self._finish_placement(item)
            event.accept()
            return

        if self._tool == Tool.TEXT:
            text, ok = QInputDialog.getText(
                self, tr("canvas.text_add_title"), tr("canvas.text_prompt")
            )
            if ok and text.strip():
                note = TextNoteItem(text.strip(), pos)
                self.undo_stack.push(AddItemCommand(self.scene(), note, "Add text"))
                self._finish_placement(note)
            event.accept()
            return

        if self._tool == Tool.VECTOR and self.options.z_axis_vector:
            vid = self._next_id("vec")
            vec = VectorItem(
                entry_id=vid,
                start=pos,
                end=pos + QPointF(20, 0),
                options=self.options,
                label="F_z",
                z_axis=True,
                on_edit_request=lambda it: self.vector_edit_requested.emit(it),
            )
            self.undo_stack.push(AddItemCommand(self.scene(), vec, "Add z-vector"))
            if self.options.auto_open_vector_dialog:
                self.vector_edit_requested.emit(vec)
            else:
                self.entry_committed.emit(vec.to_entry())
            self._finish_placement(vec)
            event.accept()
            return

        self._start = pos
        if self._tool == Tool.VECTOR:
            vid = self._next_id("vec")
            self._draft = VectorItem(
                entry_id=vid,
                start=pos,
                end=pos,
                options=self.options,
                label="F",
                on_edit_request=lambda it: self.vector_edit_requested.emit(it),
            )
        elif self._tool == Tool.LINE:
            self._draft = DiagramLineItem(pos.x(), pos.y(), pos.x(), pos.y())
        elif self._tool == Tool.RECT:
            self._draft = DiagramRectItem(QRectF(pos, pos))
        elif self._tool == Tool.ELLIPSE:
            self._draft = DiagramEllipseItem(QRectF(pos, pos))

        if self._draft is not None:
            self.scene().addItem(self._draft)
        event.accept()

    def mouseMoveEvent(self, event) -> None:
        if self._panning:
            delta = event.position().toPoint() - self._pan_last
            self._pan_last = event.position().toPoint()
            self.horizontalScrollBar().setValue(
                self.horizontalScrollBar().value() - delta.x()
            )
            self.verticalScrollBar().setValue(
                self.verticalScrollBar().value() - delta.y()
            )
            event.accept()
            return

        pos = self.mapToScene(event.position().toPoint())
        extra = ""

        # Đang kéo chốt đầu/ngọn Vectơ, chốt xoay/đổi cỡ Hệ trục, hoặc chốt đổi kích thước hình/chữ
        if self._drag_handle is not None:
            item, kind, _old = self._drag_handle
            if isinstance(item, VectorItem):
                if kind == "tip":
                    end = self._snapped(item.tail_scene_pos(), pos)
                    item.set_end(end)
                else:
                    new_tail = self._snapped(item.tip_scene_pos(), pos)
                    item.set_tail_keep_tip(new_tail)
                extra = f"{item.math_angle_deg():.0f}° | {item.length():.0f}px"
            elif isinstance(item, AxesItem) and kind == "rotate":
                dx = pos.x() - item.pos().x()
                dy = pos.y() - item.pos().y()
                ang = math.degrees(math.atan2(-dy, dx))
                step = int(self.options.angle_snap)
                if step > 0:
                    ang = round(ang / step) * step
                dist = math.hypot(dx, dy) - item._HANDLE_OFFSET
                item.set_properties(ang, item.x_label, item.y_label, length=dist)
                extra = f"Axes: {ang:.0f}° | {item.length:.0f}px"
            elif isinstance(item, DiagramLineItem):
                item.drag_handle(kind, pos)
                ln = item.line()
                extra = f"{math.hypot(ln.dx(), ln.dy()):.0f}px"
            elif isinstance(item, (DiagramRectItem, DiagramEllipseItem)):
                item.drag_handle(kind, pos)
                r = item.rect()
                extra = f"{r.width():.0f} × {r.height():.0f}px"
            elif isinstance(item, (CanvasEquationItem, TextNoteItem)) and kind == "scale":
                pt = item.resize_from_scene_pos(pos)
                extra = f"{pt:.0f}pt"
            self.cursor_moved.emit(pos.x(), pos.y(), extra)
            event.accept()
            return

        if self._draft is not None and self._start is not None:
            if isinstance(self._draft, VectorItem):
                end = self._snapped(self._start, pos)
                self._draft.set_end(end)
                extra = f"{self._draft.math_angle_deg():.0f}° | {self._draft.length():.0f}px"
            elif isinstance(self._draft, QGraphicsLineItem):
                self._draft.setLine(self._start.x(), self._start.y(), pos.x(), pos.y())
            elif isinstance(self._draft, (QGraphicsRectItem, QGraphicsEllipseItem)):
                self._draft.setRect(QRectF(self._start, pos).normalized())
        elif self._tool == Tool.SELECT:
            hit = self._find_hit_handle(pos)
            self.setCursor(
                self._cursor_for_handle(hit[1])
                if hit is not None
                else Qt.CursorShape.ArrowCursor
            )

        self.cursor_moved.emit(pos.x(), pos.y(), extra)
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event) -> None:
        if self._panning and event.button() == Qt.MouseButton.MiddleButton:
            self._panning = False
            self.set_tool(self._tool)
            event.accept()
            return

        if self._drag_handle is not None:
            item, _kind, old_state = self._drag_handle
            self._drag_handle = None
            self.set_tool(self._tool)
            new_state = item.snapshot_state()
            if new_state != old_state:
                self.undo_stack.push(
                    ModifyItemStateCommand(
                        item,
                        old_state,
                        new_state,
                        description="Modify geometry",
                        on_applied=(
                            (lambda it=item: self.entry_committed.emit(it.to_entry()))
                            if hasattr(item, "to_entry")
                            else None
                        ),
                    )
                )
            event.accept()
            return

        if self._draft is not None and self._start is not None:
            item = self._draft
            self._draft = None
            self._start = None
            self.scene().removeItem(item)
            if isinstance(item, VectorItem):
                if item.length() >= 12.0:
                    self.undo_stack.push(AddItemCommand(self.scene(), item, "Add vector"))
                    if self.options.auto_open_vector_dialog:
                        self.vector_edit_requested.emit(item)
                    else:
                        self.entry_committed.emit(item.to_entry())
                    self._finish_placement(item)
            else:
                self.undo_stack.push(AddItemCommand(self.scene(), item, "Add shape"))
                self._finish_placement(item)
            event.accept()
            return

        super().mouseReleaseEvent(event)
        if self._move_origins:
            moved = [
                (it, old_p, QPointF(it.pos()))
                for it, old_p in self._move_origins
                if (it.pos() - old_p).manhattanLength() > 0.5
            ]
            self._move_origins = []
            if moved:
                self.undo_stack.push(MoveItemsCommand(moved, "Move items"))

    def contextMenuEvent(self, event) -> None:
        """Menu chuột phải ngữ cảnh cho đối tượng và nền Canvas."""
        scene_pos = self.mapToScene(event.pos())
        hit_item = self.itemAt(event.pos())
        # Nếu bấm trúng nhãn con của VectorItem thì lấy item cha
        if hit_item is not None and isinstance(hit_item.parentItem(), VectorItem):
            hit_item = hit_item.parentItem()

        menu = QMenu(self)
        if hit_item is not None:
            if not hit_item.isSelected():
                self.scene().clearSelection()
                hit_item.setSelected(True)

            if isinstance(hit_item, VectorItem):
                act_prop = menu.addAction(tr("canvas.ctx.properties"))
                act_prop.triggered.connect(
                    lambda: self.vector_edit_requested.emit(hit_item)
                )
                act_dup = menu.addAction(tr("canvas.ctx.duplicate"))
                act_dup.triggered.connect(lambda: self._duplicate_vector(hit_item))
                menu.addSeparator()
            elif isinstance(hit_item, AxesItem):
                act_prop = menu.addAction(tr("canvas.ctx.properties"))
                act_prop.triggered.connect(
                    lambda: self.axes_edit_requested.emit(hit_item)
                )
                menu.addSeparator()

            act_del = menu.addAction(tr("canvas.ctx.delete"))
            act_del.triggered.connect(self.delete_selected)
        else:
            act_undo = menu.addAction(tr("canvas.ctx.undo"))
            act_undo.setEnabled(self.undo_stack.canUndo())
            act_undo.triggered.connect(self.undo_stack.undo)

            act_redo = menu.addAction(tr("canvas.ctx.redo"))
            act_redo.setEnabled(self.undo_stack.canRedo())
            act_redo.triggered.connect(self.undo_stack.redo)

            menu.addSeparator()
            act_grid = menu.addAction(tr("canvas.ctx.toggle_grid"))
            act_grid.setCheckable(True)
            act_grid.setChecked(self.options.show_grid)
            act_grid.triggered.connect(self._toggle_grid)

            act_zoom = menu.addAction(tr("canvas.ctx.reset_zoom"))
            act_zoom.triggered.connect(self.zoom_reset)

            menu.addSeparator()
            act_clear = menu.addAction(tr("canvas.ctx.clear_canvas"))
            act_clear.setEnabled(bool(self.scene().items()))
            act_clear.triggered.connect(self._clear_via_undo)

        menu.exec(event.globalPos())

    def _duplicate_vector(self, src: VectorItem) -> None:
        offset = QPointF(24.0, 24.0)
        clone = VectorItem(
            entry_id=self._next_id("vec"),
            start=src.tail_scene_pos() + offset,
            end=src.tip_scene_pos() + offset,
            options=self.options,
            label=src.label(),
            quantity_kind=src.quantity_kind,
            body=src.body,
            z_axis=src.z_axis,
            z_dir=src.z_dir,
            on_edit_request=lambda it: self.vector_edit_requested.emit(it),
        )
        self.undo_stack.push(AddItemCommand(self.scene(), clone, "Duplicate vector"))
        self.entry_committed.emit(clone.to_entry())

    def _toggle_grid(self, checked: bool) -> None:
        self.options.show_grid = checked
        self.scene().update()
        self.grid_toggled.emit(checked)

    def _finish_placement(self, item: QGraphicsItem) -> None:
        """Hành vi mượt từ PyPAKMA_2: chọn đối tượng vừa vẽ và tự chuyển về công cụ Select."""
        self.scene().clearSelection()
        item.setSelected(True)
        self.set_tool(Tool.SELECT)
        self.tool_auto_reset.emit()

    def clear_via_undo(self) -> None:
        """Xoá sạch toàn bộ bảng vẽ nhưng vẫn hỗ trợ hoàn tác bằng Ctrl+Z."""
        top_items = [it for it in self.scene().items() if it.parentItem() is None]
        if top_items:
            self.undo_stack.push(
                DeleteItemsCommand(
                    self.scene(),
                    top_items,
                    "Clear canvas",
                    on_deleted=lambda eid: self.entry_deleted.emit(eid),
                )
            )

    def _clear_via_undo(self) -> None:
        self.clear_via_undo()

    def keyPressEvent(self, event) -> None:
        if event.key() == Qt.Key.Key_Escape:
            self.scene().clearSelection()
            if self._tool != Tool.SELECT:
                self.set_tool(Tool.SELECT)
                self.tool_auto_reset.emit()
            event.accept()
            return
        if event.key() in (Qt.Key.Key_Delete, Qt.Key.Key_Backspace):
            self.delete_selected()
            event.accept()
            return
        super().keyPressEvent(event)

    def wheelEvent(self, event) -> None:
        if event.modifiers() & Qt.KeyboardModifier.ControlModifier:
            if event.angleDelta().y() > 0:
                self.zoom_in()
            else:
                self.zoom_out()
            event.accept()
            return
        super().wheelEvent(event)

    def delete_selected(self) -> None:
        items = [it for it in self.scene().selectedItems() if it.parentItem() is None]
        if not items:
            return
        self.undo_stack.push(
            DeleteItemsCommand(
                self.scene(),
                items,
                "Delete selected",
                on_deleted=lambda eid: self.entry_deleted.emit(eid),
            )
        )

    def _snapped(self, start: QPointF, end: QPointF) -> QPointF:
        step = int(self.options.angle_snap)
        if step <= 0:
            return end
        dx = end.x() - start.x()
        dy = end.y() - start.y()
        mag = math.hypot(dx, dy)
        if mag < 1.0:
            return end
        ang = math.degrees(math.atan2(dy, dx))
        snapped = round(ang / step) * step
        rad = math.radians(snapped)
        return QPointF(start.x() + mag * math.cos(rad), start.y() + mag * math.sin(rad))

    # -- Trích xuất & Cập nhật trạng thái --------------------------------

    def vectors(self) -> List[VectorEntry]:
        return [
            item.to_entry()
            for item in self.scene().items()
            if isinstance(item, VectorItem)
        ]

    def axes_entries(self) -> List[AxesEntry]:
        return [
            item.to_entry()
            for item in self.scene().items()
            if isinstance(item, AxesItem)
        ]

    def canvas_equations(self) -> List[EquationEntry]:
        return [
            EquationEntry(item.entry_id, 0, item.toPlainText())
            for item in self.scene().items()
            if isinstance(item, CanvasEquationItem)
        ]

    def apply_updates(self, updates: List[EntryUpdate]) -> None:
        by_id = {u.entry_id: u for u in updates}
        for item in self.scene().items():
            eid = getattr(item, "entry_id", None)
            if eid and eid in by_id:
                u = by_id[eid]
                if hasattr(item, "set_status"):
                    item.set_status(u.status, u.tooltip)

    def clear_all(self) -> None:
        self.undo_stack.clear()
        self.scene().clear()
        self._counter = 0

    def add_vector_programmatic(
        self,
        start: QPointF,
        end: QPointF,
        label: str,
        quantity_kind: str = QuantityKind.FORCE.value,
    ) -> VectorItem:
        vid = self._next_id("vec")
        item = VectorItem(
            entry_id=vid,
            start=start,
            end=end,
            options=self.options,
            label=label,
            quantity_kind=quantity_kind,
            on_edit_request=lambda it: self.vector_edit_requested.emit(it),
        )
        self.undo_stack.push(AddItemCommand(self.scene(), item, "Add vector"))
        return item

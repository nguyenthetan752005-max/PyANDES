# -*- coding: utf-8 -*-
"""Không gian Canvas Vật lý kiểu Andes Workbench.

Hỗ trợ:
- Công cụ chuẩn Andes: Line, Rect (vật), Ellipse (chất điểm), Text, Equation,
  Vector (kèm hộp thoại thuộc tính), Axes (xoay được góc), Select.
- Mã màu đúng/sai chuẩn Andes: Đen (chưa chấm), Xanh (đúng), Đỏ (sai).
- Tín hiệu `entry_committed` & `entry_deleted` để hỗ trợ cả chấm tức thời và chấm thủ công.
"""
from __future__ import annotations

import math
from enum import Enum
from typing import Callable, List, Optional

from PyQt6.QtCore import QPointF, QRectF, Qt, pyqtSignal
from PyQt6.QtGui import (
    QColor,
    QFont,
    QPainter,
    QPainterPath,
    QPainterPathStroker,
    QPen,
    QPolygonF,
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
from .options import AppOptions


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


def _status_color(status: EntryStatus, options: AppOptions) -> QColor:
    if status == EntryStatus.CORRECT:
        return QColor(options.color_correct)
    if status == EntryStatus.INCORRECT:
        return QColor(options.color_incorrect)
    if status == EntryStatus.LOCKED:
        return QColor("#4A5568")
    return QColor(options.color_unknown)


# --------------------------------------------------------------------------
# Các đối tượng đồ họa trên Canvas
# --------------------------------------------------------------------------

class VectorItem(QGraphicsItem):
    """Vectơ đại lượng Vật lý có thuộc tính (loại, ký hiệu, vật, góc, trạng thái)."""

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
        on_edit_request: Optional[Callable[["VectorItem"], None]] = None,
    ) -> None:
        super().__init__()
        self.entry_id = entry_id
        self.options = options
        self.quantity_kind = quantity_kind
        self.body = body
        self.z_axis = z_axis
        self._on_edit_request = on_edit_request
        self._status = EntryStatus.UNKNOWN

        self.setPos(start)
        self._vec = QPointF(end) - QPointF(start)
        self.setFlags(_ITEM_FLAGS)
        self.setZValue(10)

        self._label_item = QGraphicsSimpleTextItem(label, self)
        font = QFont("Segoe UI", 11, QFont.Weight.Bold)
        self._label_item.setFont(font)
        self._sync_label_color()
        self._place_label()

    def label(self) -> str:
        return self._label_item.text()

    def set_label(self, text: str) -> None:
        self._label_item.setText(text)
        self._place_label()
        self.update()

    def set_end(self, scene_end: QPointF) -> None:
        self.prepareGeometryChange()
        self._vec = QPointF(scene_end) - self.pos()
        self._place_label()
        self.update()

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
        )

    def boundingRect(self) -> QRectF:
        r = QRectF(QPointF(0.0, 0.0), self._vec).normalized()
        return r.adjusted(-24.0, -24.0, 24.0, 24.0)

    def shape(self) -> QPainterPath:
        path = QPainterPath(QPointF(0.0, 0.0))
        path.lineTo(self._vec)
        stroker = QPainterPathStroker()
        stroker.setWidth(16.0)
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
            # Biểu diễn vectơ phương z (dấu chấm trong vòng tròn)
            painter.drawEllipse(QPointF(0, 0), 10, 10)
            painter.setBrush(color)
            painter.drawEllipse(QPointF(0, 0), 3, 3)
            return

        painter.drawLine(QPointF(0.0, 0.0), self._vec)

        # Vẽ điểm gốc nhỏ
        painter.setBrush(color)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.drawEllipse(QPointF(0.0, 0.0), 3.0, 3.0)

        # Đầu mũi tên sắc nét kiểu Andes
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

    def _place_label(self) -> None:
        mid = QPointF(self._vec.x() * 0.55, self._vec.y() * 0.55)
        br = self._label_item.boundingRect()
        self._label_item.setPos(mid.x() + 8.0, mid.y() - br.height() - 2.0)

    def mouseDoubleClickEvent(self, event) -> None:
        if self._on_edit_request is not None:
            self._on_edit_request(self)
        event.accept()


class AxesItem(QGraphicsItem):
    """Hệ trục tọa độ Oxy xoay được góc (hỗ trợ bài mặt phẳng nghiêng)."""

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

    def set_status(self, status: EntryStatus, tooltip: str = "") -> None:
        self._status = status
        if tooltip:
            self.setToolTip(tooltip)
        self.update()

    def set_properties(self, angle_deg: float, x_label: str, y_label: str) -> None:
        self.prepareGeometryChange()
        self.angle_deg = float(angle_deg)
        self.x_label = x_label or "x"
        self.y_label = y_label or "y"
        self.update()

    def to_entry(self) -> AxesEntry:
        return AxesEntry(
            entry_id=self.entry_id,
            angle_deg=self.angle_deg,
            x_label=self.x_label,
            y_label=self.y_label,
        )

    def boundingRect(self) -> QRectF:
        r = self.length + 26.0
        return QRectF(-r, -r, 2 * r, 2 * r)

    def paint(self, painter: QPainter, option, widget=None) -> None:
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        color = (
            QColor("#1D5FB8")
            if self.isSelected()
            else _status_color(self._status, self.options)
        )
        painter.save()
        # Xoay ngược chiều kim đồng hồ theo góc toán học (Qt xoay thuận nên dùng dấu trừ)
        painter.rotate(-self.angle_deg)

        L = self.length
        painter.setPen(QPen(color, 1.7))
        painter.drawLine(QPointF(0, 0), QPointF(L, 0))
        painter.drawLine(QPointF(0, 0), QPointF(0, -L))

        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(color)
        painter.drawPolygon(QPolygonF([QPointF(L, 0), QPointF(L - 9, -4), QPointF(L - 9, 4)]))
        painter.drawPolygon(QPolygonF([QPointF(0, -L), QPointF(-4, -L + 9), QPointF(4, -L + 9)]))

        painter.setPen(color)
        painter.setFont(QFont("Segoe UI", 10, QFont.Weight.Bold))
        painter.drawText(QPointF(L + 5, 4), self.x_label)
        painter.drawText(QPointF(-14, -L - 4), self.y_label)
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

    def paint(self, painter: QPainter, option, widget=None) -> None:
        rect = self.boundingRect().adjusted(-4, -2, 4, 2)
        border = _status_color(self._status, self.options)
        bg = QColor("#FFFFFF")
        if self._status == EntryStatus.CORRECT:
            bg = QColor("#EBF9F0")
        elif self._status == EntryStatus.INCORRECT:
            bg = QColor("#FDF0F0")
        painter.setPen(QPen(border, 1.3))
        painter.setBrush(bg)
        painter.drawRoundedRect(rect, 3, 3)
        super().paint(painter, option, widget)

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
    vector_edit_requested = pyqtSignal(object)  # VectorItem
    axes_edit_requested = pyqtSignal(object)    # AxesItem

    def __init__(self, scene: CanvasScene, options: AppOptions, parent=None) -> None:
        super().__init__(scene, parent)
        self.options = options
        self._tool = Tool.SELECT
        self._start: Optional[QPointF] = None
        self._draft = None
        self._counter = 0

        self.setRenderHints(
            QPainter.RenderHint.Antialiasing | QPainter.RenderHint.TextAntialiasing
        )
        self.setFrameShape(QFrame.Shape.NoFrame)
        self.setMouseTracking(True)
        self.setDragMode(QGraphicsView.DragMode.RubberBandDrag)
        self.setTransformationAnchor(QGraphicsView.ViewportAnchor.AnchorUnderMouse)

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

    def zoom_in(self) -> None:
        self.scale(1.15, 1.15)

    def zoom_out(self) -> None:
        self.scale(1.0 / 1.15, 1.0 / 1.15)

    def zoom_reset(self) -> None:
        self.resetTransform()

    # -- Chuột & Bàn phím ------------------------------------------------

    def mousePressEvent(self, event) -> None:
        if event.button() != Qt.MouseButton.LeftButton or self._tool == Tool.SELECT:
            super().mousePressEvent(event)
            return

        pos = self.mapToScene(event.position().toPoint())
        if self._tool == Tool.AXES:
            ax = AxesItem(
                entry_id=self._next_id("axes"),
                origin=pos,
                options=self.options,
                on_edit_request=lambda item: self.axes_edit_requested.emit(item),
            )
            self.scene().addItem(ax)
            self.entry_committed.emit(ax.to_entry())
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
                self.scene().addItem(item)
                self.entry_committed.emit(EquationEntry(eid, 0, text.strip()))
            event.accept()
            return

        if self._tool == Tool.TEXT:
            text, ok = QInputDialog.getText(
                self, tr("canvas.text_add_title"), tr("canvas.text_prompt")
            )
            if ok and text.strip():
                self.scene().addItem(TextNoteItem(text.strip(), pos))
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
            self.scene().addItem(vec)
            if self.options.auto_open_vector_dialog:
                self.vector_edit_requested.emit(vec)
            else:
                self.entry_committed.emit(vec.to_entry())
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
            item = QGraphicsLineItem(pos.x(), pos.y(), pos.x(), pos.y())
            item.setPen(QPen(QColor("#334155"), 2.0))
            item.setFlags(_ITEM_FLAGS)
            self._draft = item
        elif self._tool == Tool.RECT:
            item = QGraphicsRectItem(QRectF(pos, pos))
            item.setPen(QPen(QColor("#334155"), 1.8))
            item.setBrush(QColor(216, 228, 240, 90))
            item.setFlags(_ITEM_FLAGS)
            self._draft = item
        elif self._tool == Tool.ELLIPSE:
            item = QGraphicsEllipseItem(QRectF(pos, pos))
            item.setPen(QPen(QColor("#334155"), 1.8))
            item.setBrush(QColor(216, 228, 240, 90))
            item.setFlags(_ITEM_FLAGS)
            self._draft = item

        if self._draft is not None:
            self.scene().addItem(self._draft)
        event.accept()

    def mouseMoveEvent(self, event) -> None:
        pos = self.mapToScene(event.position().toPoint())
        extra = ""
        if self._draft is not None and self._start is not None:
            if isinstance(self._draft, VectorItem):
                end = self._snapped(self._start, pos)
                self._draft.set_end(end)
                extra = f"Góc: {self._draft.math_angle_deg():.0f}° | Dài: {self._draft.length():.0f}px"
            elif isinstance(self._draft, QGraphicsLineItem):
                self._draft.setLine(self._start.x(), self._start.y(), pos.x(), pos.y())
            elif isinstance(self._draft, (QGraphicsRectItem, QGraphicsEllipseItem)):
                self._draft.setRect(QRectF(self._start, pos).normalized())
        self.cursor_moved.emit(pos.x(), pos.y(), extra)
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event) -> None:
        if self._draft is not None and self._start is not None:
            item = self._draft
            self._draft = None
            self._start = None
            if isinstance(item, VectorItem):
                if item.length() < 12.0:
                    self.scene().removeItem(item)
                else:
                    if self.options.auto_open_vector_dialog:
                        self.vector_edit_requested.emit(item)
                    else:
                        self.entry_committed.emit(item.to_entry())
            event.accept()
            return
        super().mouseReleaseEvent(event)

    def keyPressEvent(self, event) -> None:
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
        for item in list(self.scene().selectedItems()):
            eid = getattr(item, "entry_id", None)
            self.scene().removeItem(item)
            if eid:
                self.entry_deleted.emit(eid)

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

    def reset_statuses(self) -> None:
        for item in self.scene().items():
            if hasattr(item, "set_status"):
                item.set_status(EntryStatus.UNKNOWN)

    def clear_all(self) -> None:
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
        self.scene().addItem(item)
        return item


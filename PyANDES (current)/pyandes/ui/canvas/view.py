# -*- coding: utf-8 -*-
"""`CanvasScene` và `CanvasView` — không gian vẽ FBD với Undo/Redo, Zoom nổi và Pan."""
from __future__ import annotations

import math
from typing import List, Optional

from PyQt6.QtCore import QPoint, QPointF, QRectF, Qt, pyqtSignal
from PyQt6.QtGui import QColor, QPainter, QPen, QUndoStack
from PyQt6.QtWidgets import (
    QFrame,
    QGraphicsEllipseItem,
    QGraphicsItem,
    QGraphicsLineItem,
    QGraphicsRectItem,
    QGraphicsScene,
    QGraphicsView,
    QInputDialog,
    QMenu,
)

from ...core.i18n import tr
from ...core.protocol import EntryUpdate
from ...core.schemas import AxesEntry, EquationEntry, QuantityKind, VectorEntry
from ..commands import (
    AddItemCommand,
    DeleteItemsCommand,
    ModifyItemStateCommand,
    MoveItemsCommand,
)
from ..options import AppOptions
from ..zoom_bar import ZOOM_MAX, ZOOM_MIN, ZoomControlBar
from .base import Tool
from .diagram_items import (
    CanvasEquationItem,
    DiagramEllipseItem,
    DiagramLineItem,
    DiagramRectItem,
    TextNoteItem,
)
from .physics_items import AxesItem, VectorItem


def _jsonable(value):
    """Chuyển QPointF/QRectF (và cấu trúc lồng nhau) sang dạng JSON serialize được."""
    if isinstance(value, QPointF):
        return [value.x(), value.y()]
    if isinstance(value, QRectF):
        return [value.x(), value.y(), value.width(), value.height()]
    if isinstance(value, dict):
        return {k: _jsonable(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [_jsonable(v) for v in value]
    return value


def _as_point(value) -> QPointF:
    if isinstance(value, QPointF):
        return value
    if isinstance(value, (list, tuple)) and len(value) >= 2:
        return QPointF(float(value[0]), float(value[1]))
    return QPointF(0.0, 0.0)


def _as_rect(value) -> QRectF:
    if isinstance(value, QRectF):
        return value
    if isinstance(value, (list, tuple)) and len(value) >= 4:
        return QRectF(float(value[0]), float(value[1]), float(value[2]), float(value[3]))
    return QRectF()


class CanvasScene(QGraphicsScene):
    def __init__(self, options: AppOptions, parent=None) -> None:
        super().__init__(parent)
        self.options = options
        self._empty_hint_key = "canvas.empty_hint"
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

    def _has_user_items(self) -> bool:
        for item in self.items():
            if isinstance(
                item,
                (
                    VectorItem,
                    CanvasEquationItem,
                    DiagramRectItem,
                    DiagramEllipseItem,
                    DiagramLineItem,
                    TextNoteItem,
                ),
            ):
                return True
        return False

    def drawForeground(self, painter: QPainter, rect: QRectF) -> None:
        if self._has_user_items():
            return
        painter.save()
        painter.setPen(QColor("#94A3B8"))
        font = painter.font()
        font.setPointSize(14)
        font.setItalic(True)
        painter.setFont(font)
        painter.drawText(
            self.sceneRect(), Qt.AlignmentFlag.AlignCenter, tr(self._empty_hint_key)
        )
        painter.restore()

    def set_empty_hint_key(self, key: str) -> None:
        """Chọn câu gợi ý khi canvas trống (theo ngữ cảnh môn/bài)."""
        self._empty_hint_key = key or "canvas.empty_hint"
        self.update()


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
        # Preset đại lượng cho vectơ sắp vẽ: (nhãn, quantity_kind). Mặc định Lực (F).
        self._vector_preset: tuple[str, str] = ("F", QuantityKind.FORCE.value)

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
        # Đảm bảo xóa sạch vùng bao cũ khi vẽ nháp/kéo chốt (tránh bóng ma trên Windows).
        self.setViewportUpdateMode(QGraphicsView.ViewportUpdateMode.FullViewportUpdate)
        self.setOptimizationFlag(QGraphicsView.OptimizationFlag.DontSavePainterState, True)
        self.setOptimizationFlag(QGraphicsView.OptimizationFlag.DontAdjustForAntialiasing, True)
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

    def coords_relevant(self) -> bool:
        """Chỉ hiện toạ độ khi đang vẽ hoặc canvas đã có hệ trục."""
        if self._tool != Tool.SELECT:
            return True
        return any(isinstance(item, AxesItem) for item in self.scene().items())

    def set_empty_hint_key(self, key: str) -> None:
        scene = self.scene()
        if isinstance(scene, CanvasScene):
            scene.set_empty_hint_key(key)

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

    def set_vector_preset(self, label: str, quantity_kind: str) -> None:
        """Đặt đại lượng (nhãn + loại) cho vectơ sẽ vẽ tiếp theo (Lực/Vận tốc/...)."""
        self._vector_preset = (
            label or "F",
            quantity_kind or QuantityKind.FORCE.value,
        )

    def vector_preset(self) -> tuple[str, str]:
        return self._vector_preset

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
                label=self._vector_preset[0],
                quantity_kind=self._vector_preset[1],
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
                self._draft.prepareGeometryChange()
                self._draft.setLine(self._start.x(), self._start.y(), pos.x(), pos.y())
                self._draft.update()
            elif isinstance(self._draft, (QGraphicsRectItem, QGraphicsEllipseItem)):
                self._draft.prepareGeometryChange()
                self._draft.setRect(QRectF(self._start, pos).normalized())
                self._draft.update()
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

    def select_all(self) -> None:
        """Chọn mọi đối tượng cấp cao đang có trên Canvas (Ctrl+A)."""
        for item in self.scene().items():
            if item.parentItem() is None and item.flags() & QGraphicsItem.GraphicsItemFlag.ItemIsSelectable:
                item.setSelected(True)

    def duplicate_selected(self) -> None:
        """Nhân bản các vectơ đang chọn (lệch nhẹ để không đè lên bản gốc)."""
        for item in list(self.scene().selectedItems()):
            if isinstance(item, VectorItem) and item.parentItem() is None:
                self._duplicate_vector(item)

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

    # -- Lưu/khôi phục bản vẽ theo bài (dùng cho WorkspaceRepository) ---------

    def serialize_state(self) -> List[dict]:
        """Trích toàn bộ đối tượng cấp cao thành danh sách bản ghi JSON-được."""
        records: List[dict] = []
        for item in self.scene().items():
            if item.parentItem() is not None:
                continue
            record = self._item_to_record(item)
            if record is not None:
                records.append(record)
        return records

    def _item_to_record(self, item) -> Optional[dict]:
        if isinstance(item, VectorItem):
            return {"type": "vector", "entry_id": item.entry_id, "state": _jsonable(item.snapshot_state())}
        if isinstance(item, AxesItem):
            return {"type": "axes", "entry_id": item.entry_id, "state": _jsonable(item.snapshot_state())}
        if isinstance(item, CanvasEquationItem):
            return {"type": "equation", "entry_id": item.entry_id, "state": _jsonable(item.snapshot_state())}
        if isinstance(item, TextNoteItem):
            return {"type": "text", "entry_id": None, "state": _jsonable(item.snapshot_state())}
        if isinstance(item, DiagramLineItem):
            return {"type": "line", "entry_id": None, "state": _jsonable(item.snapshot_state())}
        if isinstance(item, DiagramRectItem):
            return {"type": "rect", "entry_id": None, "state": _jsonable(item.snapshot_state())}
        if isinstance(item, DiagramEllipseItem):
            return {"type": "ellipse", "entry_id": None, "state": _jsonable(item.snapshot_state())}
        return None

    def restore_state(self, records: List[dict]) -> None:
        """Dựng lại bản vẽ từ danh sách bản ghi (xóa bản vẽ hiện tại, không đẩy Undo)."""
        self.clear_all()
        for record in records or []:
            item = self._record_to_item(record)
            if item is not None:
                self.scene().addItem(item)
        self._counter = self._max_entry_counter(records)
        self.undo_stack.clear()

    def _record_to_item(self, record) -> Optional[QGraphicsItem]:
        if not isinstance(record, dict):
            return None
        kind = record.get("type")
        raw = record.get("state") or {}
        if not isinstance(raw, dict):
            return None
        entry_id = str(record.get("entry_id") or self._next_id("item"))
        origin = _as_point(raw.get("pos"))
        if kind == "vector":
            state = dict(raw)
            state["pos"] = origin
            state["vec"] = _as_point(raw.get("vec"))
            offset = raw.get("label_offset")
            state["label_offset"] = _as_point(offset) if offset else None
            item = VectorItem(
                entry_id=entry_id,
                start=origin,
                end=origin + state["vec"],
                options=self.options,
                on_edit_request=lambda it: self.vector_edit_requested.emit(it),
            )
            item.apply_state(state)
            return item
        if kind == "axes":
            state = dict(raw)
            state["pos"] = origin
            item = AxesItem(
                entry_id=entry_id,
                origin=origin,
                options=self.options,
                on_edit_request=lambda it: self.axes_edit_requested.emit(it),
            )
            item.apply_state(state)
            return item
        if kind == "equation":
            state = dict(raw)
            state["pos"] = origin
            item = CanvasEquationItem(
                entry_id,
                str(raw.get("text", "")),
                origin,
                self.options,
                on_changed=lambda it: self.entry_committed.emit(
                    EquationEntry(it.entry_id, 0, it.toPlainText())
                ),
            )
            item.apply_state(state)
            return item
        if kind == "text":
            state = dict(raw)
            state["pos"] = origin
            item = TextNoteItem(str(raw.get("text", "")), origin)
            item.apply_state(state)
            return item
        if kind == "line":
            state = dict(raw)
            state["pos"] = origin
            state["p1"] = _as_point(raw.get("p1"))
            state["p2"] = _as_point(raw.get("p2"))
            item = DiagramLineItem(0.0, 0.0, 0.0, 0.0)
            item.apply_state(state)
            return item
        if kind in ("rect", "ellipse"):
            state = dict(raw)
            state["pos"] = origin
            state["rect"] = _as_rect(raw.get("rect"))
            item = DiagramRectItem(QRectF()) if kind == "rect" else DiagramEllipseItem(QRectF())
            item.apply_state(state)
            return item
        return None

    @staticmethod
    def _max_entry_counter(records: List[dict]) -> int:
        max_n = 0
        for record in records or []:
            if not isinstance(record, dict):
                continue
            entry_id = str(record.get("entry_id") or "")
            if "_" in entry_id:
                tail = entry_id.rsplit("_", 1)[-1]
                if tail.isdigit():
                    max_n = max(max_n, int(tail))
        return max_n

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

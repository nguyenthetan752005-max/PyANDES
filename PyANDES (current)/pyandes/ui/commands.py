# -*- coding: utf-8 -*-
"""Các lệnh QUndoCommand gọn nhẹ cho hệ thống Undo/Redo (Ctrl+Z / Ctrl+Y) trên Canvas."""
from __future__ import annotations

from typing import Callable, List, Optional

from PyQt6.QtCore import QPointF
from PyQt6.QtGui import QUndoCommand
from PyQt6.QtWidgets import QGraphicsItem, QGraphicsScene


class AddItemCommand(QUndoCommand):
    """Thêm một đối tượng đồ họa vào CanvasScene."""

    def __init__(
        self,
        scene: QGraphicsScene,
        item: QGraphicsItem,
        description: str = "Add item",
        on_changed: Optional[Callable[[], None]] = None,
    ) -> None:
        super().__init__(description)
        self._scene = scene
        self._item = item
        self._on_changed = on_changed

    def redo(self) -> None:
        if self._item.scene() is not self._scene:
            self._scene.addItem(self._item)
        if self._on_changed is not None:
            self._on_changed()

    def undo(self) -> None:
        if self._item.scene() is self._scene:
            self._scene.removeItem(self._item)
        if self._on_changed is not None:
            self._on_changed()


class DeleteItemsCommand(QUndoCommand):
    """Xoá một hoặc nhiều đối tượng đồ họa khỏi CanvasScene."""

    def __init__(
        self,
        scene: QGraphicsScene,
        items: List[QGraphicsItem],
        description: str = "Delete items",
        on_deleted: Optional[Callable[[str], None]] = None,
    ) -> None:
        super().__init__(description)
        self._scene = scene
        self._items = list(items)
        self._on_deleted = on_deleted

    def redo(self) -> None:
        for item in self._items:
            if item.scene() is self._scene:
                self._scene.removeItem(item)
                eid = getattr(item, "entry_id", None)
                if eid and self._on_deleted is not None:
                    self._on_deleted(eid)

    def undo(self) -> None:
        for item in self._items:
            if item.scene() is not self._scene:
                self._scene.addItem(item)


class MoveItemsCommand(QUndoCommand):
    """Di chuyển một hoặc nhiều đối tượng trên Canvas."""

    def __init__(
        self,
        moves: List[tuple[QGraphicsItem, QPointF, QPointF]],
        description: str = "Move items",
    ) -> None:
        super().__init__(description)
        self._moves = list(moves)

    def redo(self) -> None:
        for item, _old, new in self._moves:
            item.setPos(new)

    def undo(self) -> None:
        for item, old, _new in self._moves:
            item.setPos(old)


class ModifyItemStateCommand(QUndoCommand):
    """Thay đổi trạng thái hình học / thuộc tính của VectorItem hoặc AxesItem."""

    def __init__(
        self,
        item: QGraphicsItem,
        old_state: dict,
        new_state: dict,
        description: str = "Modify item",
        on_applied: Optional[Callable[[], None]] = None,
    ) -> None:
        super().__init__(description)
        self._item = item
        self._old_state = dict(old_state)
        self._new_state = dict(new_state)
        self._on_applied = on_applied

    def redo(self) -> None:
        self._item.apply_state(self._new_state)
        if self._on_applied is not None:
            self._on_applied()

    def undo(self) -> None:
        self._item.apply_state(self._old_state)
        if self._on_applied is not None:
            self._on_applied()


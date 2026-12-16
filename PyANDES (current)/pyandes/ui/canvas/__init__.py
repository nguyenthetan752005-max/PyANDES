# -*- coding: utf-8 -*-
"""Gói Canvas Vật lý tách mô-đun theo SRP (giữ nguyên API công khai tương thích ngược)."""
from .base import Tool
from .diagram_items import (
    CanvasEquationItem,
    DiagramEllipseItem,
    DiagramLineItem,
    DiagramRectItem,
    TextNoteItem,
)
from .physics_items import AxesItem, VectorItem
from .view import CanvasScene, CanvasView

__all__ = [
    "AxesItem",
    "CanvasEquationItem",
    "CanvasScene",
    "CanvasView",
    "DiagramEllipseItem",
    "DiagramLineItem",
    "DiagramRectItem",
    "TextNoteItem",
    "Tool",
    "VectorItem",
]

# -*- coding: utf-8 -*-
"""Kiểu công cụ, hằng số chốt kéo và hàm vẽ phụ trợ cho Canvas Vật lý."""
from __future__ import annotations

import math
from enum import Enum

from PyQt6.QtCore import QPointF, QRectF, Qt
from PyQt6.QtGui import QColor, QPainter, QPen, QPolygonF
from PyQt6.QtWidgets import QGraphicsItem

from ...core.schemas import EntryStatus
from ..options import AppOptions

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

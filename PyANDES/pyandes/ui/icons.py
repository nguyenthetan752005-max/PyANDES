# -*- coding: utf-8 -*-
"""Vẽ bộ biểu tượng công cụ chuẩn Andes + biểu tượng bánh răng Cài đặt."""
from __future__ import annotations

import math

from PyQt6.QtCore import QPointF, QRectF, Qt
from PyQt6.QtGui import QColor, QFont, QIcon, QPainter, QPen, QPixmap, QPolygonF


def _canvas_pixmap(size: int = 24) -> tuple[QPixmap, QPainter]:
    pm = QPixmap(size, size)
    pm.fill(Qt.GlobalColor.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    return pm, p


def make_tool_icon(name: str) -> QIcon:
    pm, p = _canvas_pixmap(24)
    ink = QColor("#364558")
    accent = QColor("#1D5FB8")
    pen = QPen(ink, 1.8)
    pen.setCapStyle(Qt.PenCapStyle.RoundCap)
    p.setPen(pen)

    if name == "line":
        p.drawLine(QPointF(5, 5), QPointF(19, 19))
    elif name == "rect":
        p.drawRect(QRectF(4, 6, 16, 12))
    elif name == "ellipse":
        p.drawEllipse(QRectF(4, 6, 16, 12))
    elif name == "text":
        f = QFont("Times New Roman", 15, QFont.Weight.Bold)
        p.setFont(f)
        p.drawText(QRectF(0, 0, 24, 24), Qt.AlignmentFlag.AlignCenter, "T")
    elif name == "equation":
        p.setPen(QPen(accent, 2.2))
        p.drawLine(QPointF(5, 9), QPointF(19, 9))
        p.drawLine(QPointF(5, 15), QPointF(19, 15))
    elif name == "vector":
        p.setPen(QPen(accent, 2.0))
        p.drawLine(QPointF(5, 19), QPointF(18, 6))
        p.setBrush(accent)
        p.setPen(Qt.PenStyle.NoPen)
        p.drawPolygon(QPolygonF([QPointF(19, 5), QPointF(12, 7), QPointF(17, 12)]))
    elif name == "axes":
        p.setPen(QPen(ink, 1.8))
        p.drawLine(QPointF(6, 18), QPointF(19, 18))
        p.drawLine(QPointF(6, 18), QPointF(6, 5))
        p.setBrush(ink)
        p.setPen(Qt.PenStyle.NoPen)
        p.drawPolygon(QPolygonF([QPointF(20, 18), QPointF(16, 15.5), QPointF(16, 20.5)]))
        p.drawPolygon(QPolygonF([QPointF(6, 4), QPointF(3.5, 8), QPointF(8.5, 8)]))
    elif name == "select":
        p.setPen(QPen(ink, 1.6))
        p.setBrush(QColor("#FFFFFF"))
        poly = QPolygonF([
            QPointF(6, 4), QPointF(6, 18), QPointF(10, 14.5),
            QPointF(13.5, 20), QPointF(15.5, 19), QPointF(12, 13.5),
            QPointF(17, 13.5),
        ])
        p.drawPolygon(poly)
    elif name == "zoom_in":
        p.setPen(QPen(ink, 2.2))
        p.drawLine(QPointF(12, 5), QPointF(12, 19))
        p.drawLine(QPointF(5, 12), QPointF(19, 12))
    elif name == "zoom_out":
        p.setPen(QPen(ink, 2.2))
        p.drawLine(QPointF(5, 12), QPointF(19, 12))
    elif name == "zoom_reset":
        f = QFont("Segoe UI", 8, QFont.Weight.Bold)
        p.setFont(f)
        p.drawText(QRectF(0, 0, 24, 24), Qt.AlignmentFlag.AlignCenter, "100%")
    elif name == "settings":
        # Biểu tượng bánh răng (8 răng, lõi rỗng sắc nét)
        cx, cy = 12.0, 12.0
        teeth = 8
        r_outer = 9.5
        r_inner = 6.8
        pts = []
        for i in range(teeth * 2):
            base_ang = (2.0 * math.pi * i) / (teeth * 2)
            r = r_outer if i % 2 == 0 else r_inner
            a1 = base_ang - 0.14
            a2 = base_ang + 0.14
            pts.append(QPointF(cx + r * math.cos(a1), cy + r * math.sin(a1)))
            pts.append(QPointF(cx + r * math.cos(a2), cy + r * math.sin(a2)))
        p.setPen(QPen(ink, 1.3))
        p.setBrush(ink)
        p.drawPolygon(QPolygonF(pts))
        p.setCompositionMode(QPainter.CompositionMode.CompositionMode_Clear)
        p.setBrush(Qt.GlobalColor.transparent)
        p.setPen(Qt.PenStyle.NoPen)
        p.drawEllipse(QPointF(cx, cy), 3.3, 3.3)
    elif name == "undo":
        # Mũi tên cong quay lại bên trái (Undo)
        p.setPen(QPen(ink, 2.0, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
        p.drawArc(QRectF(6, 7, 13, 12), 0 * 16, 155 * 16)
        p.drawLine(QPointF(7, 9), QPointF(4, 12))
        p.drawLine(QPointF(7, 9), QPointF(11, 10))
        p.setBrush(ink)
        p.setPen(Qt.PenStyle.NoPen)
        p.drawPolygon(QPolygonF([QPointF(4.2, 11.2), QPointF(9.5, 6.2), QPointF(10.5, 11.8)]))
    elif name == "redo":
        # Mũi tên cong tiến tới bên phải (Redo)
        p.setPen(QPen(ink, 2.0, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
        p.drawArc(QRectF(5, 7, 13, 12), 25 * 16, 155 * 16)
        p.setBrush(ink)
        p.setPen(Qt.PenStyle.NoPen)
        p.drawPolygon(QPolygonF([QPointF(19.8, 11.2), QPointF(14.5, 6.2), QPointF(13.5, 11.8)]))
    elif name == "delete":
        # Dấu X xoá đối tượng đang chọn
        p.setPen(QPen(QColor("#B83232"), 2.1, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
        p.drawLine(QPointF(6.5, 6.5), QPointF(17.5, 17.5))
        p.drawLine(QPointF(17.5, 6.5), QPointF(6.5, 17.5))
    elif name == "clear":
        # Thùng rác dọn sạch bảng vẽ (Clear Canvas)
        p.setPen(QPen(ink, 1.7, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
        p.drawLine(QPointF(5, 7), QPointF(19, 7))
        p.drawRect(QRectF(9, 4.2, 6, 2.8))
        p.drawPolygon(QPolygonF([QPointF(6.8, 7), QPointF(8.0, 19.5), QPointF(16.0, 19.5), QPointF(17.2, 7)]))
        p.drawLine(QPointF(10.2, 10.2), QPointF(10.6, 16.5))
        p.drawLine(QPointF(13.8, 10.2), QPointF(13.4, 16.5))
    elif name == "grid":
        # Lưới 3x3 (Toggle Grid)
        p.setPen(QPen(ink, 1.5))
        for c in (6, 12, 18):
            p.drawLine(QPointF(c, 4.5), QPointF(c, 19.5))
            p.drawLine(QPointF(4.5, c), QPointF(19.5, c))

    p.end()
    return QIcon(pm)

# -*- coding: utf-8 -*-
"""Shim tương thích: ``AppOptions`` đã chuyển sang ``core/options.py``.

Giữ module này để mọi import cũ (``from .options import AppOptions``) vẫn chạy,
đồng thời tránh phụ thuộc ngược storage → ui.
"""
from __future__ import annotations

from ..core.options import AppOptions

__all__ = ["AppOptions"]
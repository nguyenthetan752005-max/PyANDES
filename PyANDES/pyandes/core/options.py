# -*- coding: utf-8 -*-
"""Tuỳ chọn toàn hệ thống PyAndes (ngôn ngữ, chế độ chấm, canvas, hiển thị).

Sống ở ``core/`` để tầng storage không phải import ngược từ ``ui/``.
"""
from __future__ import annotations

from dataclasses import dataclass

from .schemas import CheckMode


@dataclass
class AppOptions:
    language: str = "vi"                  # 'vi' | 'en'
    # Mặc định: chỉ chấm khi bấm nút Kiểm tra
    check_mode: CheckMode = CheckMode.MANUAL
    auto_open_vector_dialog: bool = True
    z_axis_vector: bool = False
    angle_snap: int = 15                  # độ; 0 = tắt
    show_grid: bool = True
    show_timer: bool = True
    font_size: int = 13
    color_unknown: str = "#1C2434"
    color_correct: str = "#0B8A3E"
    color_incorrect: str = "#C92A2A"
    # Trạng thái UI lưu khi thoát (khôi phục khi mở lại)
    window_geometry: str = ""
    right_splitter_state: str = ""
    last_problem_id: str = ""
    subject_filter: str = ""
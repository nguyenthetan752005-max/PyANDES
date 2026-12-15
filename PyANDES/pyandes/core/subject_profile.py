# -*- coding: utf-8 -*-
"""Hồ sơ cấu hình giao diện theo môn học (`SubjectProfile` — General UI + Subject Plugin).

Cho phép `MainWindow` giữ 1 bộ khung giao diện tổng quát (General Workbench)
và tự động thích ứng thanh công cụ vẽ, thanh ký hiệu nhanh, menu tra cứu
theo môn học (`physics`, `math`, `chemistry`, `general`) mà không cần sửa UI (OCP).
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, Tuple


@dataclass(frozen=True)
class SubjectProfile:
    subject_id: str
    menu_title_key: str
    enabled_tools: Tuple[str, ...]
    symbol_buttons: Tuple[Tuple[str, str], ...]
    catalog_sections: Tuple[Tuple[str, str], ...]
    equation_placeholder_key: str


_PROFILES: Dict[str, SubjectProfile] = {
    "physics": SubjectProfile(
        subject_id="physics",
        menu_title_key="menu.physics",
        enabled_tools=("line", "rect", "ellipse", "text", "equation", "vector", "axes", "select"),
        symbol_buttons=(
            ("α", "alpha"),
            ("θ", "theta"),
            ("·", " * "),
            ("=", " = "),
            ("sin", "sin("),
            ("cos", "cos("),
            ("√", "sqrt("),
        ),
        catalog_sections=(
            ("Principles", "menu.physics.principles"),
            ("Quantities", "menu.physics.quantities"),
            ("Units", "menu.physics.units"),
            ("Constants", "menu.constants"),
        ),
        equation_placeholder_key="panel.equations.placeholder",
    ),
    "math": SubjectProfile(
        subject_id="math",
        menu_title_key="menu.subject.math",
        enabled_tools=("line", "rect", "ellipse", "text", "equation", "axes", "select"),
        symbol_buttons=(
            ("x", "x"),
            ("y", "y"),
            ("^2", "^2"),
            ("=", " = "),
            ("√", "sqrt("),
            ("π", "pi"),
            ("(", "("),
            (")", ")"),
            ("/", " / "),
        ),
        catalog_sections=(
            ("MathTheorems", "menu.math.theorems"),
            ("MathFormulas", "menu.math.formulas"),
            ("MathConstants", "menu.constants"),
        ),
        equation_placeholder_key="panel.equations.placeholder_math",
    ),
    "chemistry": SubjectProfile(
        subject_id="chemistry",
        menu_title_key="menu.subject.chemistry",
        enabled_tools=("line", "rect", "ellipse", "text", "equation", "select"),
        symbol_buttons=(
            ("n", "n"),
            ("m", "m"),
            ("M", "M"),
            ("C", "C"),
            ("V", "V"),
            ("=", " = "),
            ("/", " / "),
        ),
        catalog_sections=(
            ("ChemLaws", "menu.chem.laws"),
            ("ChemMolarMasses", "menu.chem.molar_masses"),
            ("ChemConstants", "menu.constants"),
        ),
        equation_placeholder_key="panel.equations.placeholder_chem",
    ),
    "general": SubjectProfile(
        subject_id="general",
        menu_title_key="menu.subject.general",
        enabled_tools=("line", "rect", "ellipse", "text", "equation", "select"),
        symbol_buttons=(
            ("x", "x"),
            ("y", "y"),
            ("·", " * "),
            ("/", " / "),
            ("=", " = "),
            ("^", "^"),
            ("√", "sqrt("),
        ),
        catalog_sections=(
            ("Principles", "menu.physics.principles"),
            ("MathTheorems", "menu.math.theorems"),
            ("ChemLaws", "menu.chem.laws"),
            ("Constants", "menu.constants"),
        ),
        equation_placeholder_key="panel.equations.placeholder",
    ),
}


def register_subject_profile(profile: SubjectProfile) -> None:
    """Đăng ký thêm cấu hình giao diện cho một môn học mới mà không sửa `MainWindow`."""
    _PROFILES[profile.subject_id.strip().lower()] = profile


def get_subject_profile(subject: str | None) -> SubjectProfile:
    key = (subject or "physics").strip().lower()
    return _PROFILES.get(key, _PROFILES["general"])


def available_subjects() -> Tuple[str, ...]:
    """Các môn hiện trong menu chọn môn.

    `general` là hồ sơ dự phòng/tổng quát (fallback), không hiển thị thành mục riêng
    vì đã có lựa chọn "Tất cả môn" — tránh trùng lặp và tránh lọc ra danh sách rỗng.
    """
    return tuple(sid for sid in _PROFILES if sid != "general")


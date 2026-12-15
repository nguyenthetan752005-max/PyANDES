# -*- coding: utf-8 -*-
"""Khớp `needle` lỗi sai với phương trình người học theo **cấu trúc** (SymPy).

Ưu tiên kiểm tra biểu thức con trên `lhs`, `rhs` và `lhs - rhs` để tránh dương
tính giả kiểu khớp tiền tố (vd `p=m` khớp `p=m*g`). Nếu không parse được biểu
thức, fallback về khớp chuỗi con đã chuẩn hoá (giữ hành vi cũ).
"""
from __future__ import annotations

from typing import Optional, Tuple

from ..core.schemas import norm_equation
from .algebra import parse_equation, parse_expression


def _lower(text: str) -> str:
    return (text or "").strip().lower()


def _sides(student_eq: str) -> Optional[Tuple[object, object]]:
    raw = _lower(student_eq)
    if "=" not in raw:
        return None
    return parse_equation(raw)


def pattern_matches(student_eq: str, needle: str) -> bool:
    """True nếu phương trình người học chứa 'needle' (biểu thức lỗi) theo cấu trúc."""
    norm_needle = norm_equation(needle)
    if not norm_needle:
        return False
    needle_expr = parse_expression(_lower(needle))
    sides = _sides(student_eq)
    if needle_expr is not None and sides is not None:
        lhs, rhs = sides
        try:
            if lhs.has(needle_expr) or rhs.has(needle_expr):
                return True
            return bool((lhs - rhs).has(needle_expr))
        except Exception:
            pass
    return norm_needle in norm_equation(student_eq)
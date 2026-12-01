# -*- coding: utf-8 -*-
"""Danh mục tra cứu tri thức Vật lý song ngữ Anh – Việt (Menu Vật lý / Physics)."""
from __future__ import annotations

from .i18n import i18n

PRINCIPLES_VI = [
    ("Định luật I Newton", "ΣF = 0 ⇔ v = const", "Vật giữ nguyên trạng thái đứng yên hoặc chuyển động thẳng đều khi hợp lực bằng 0."),
    ("Định luật II Newton", "F = m·a", "Gia tốc cùng hướng với hợp lực, tỉ lệ thuận với hợp lực và tỉ lệ nghịch với khối lượng."),
    ("Định luật III Newton", "F₁₂ = −F₂₁", "Hai vật tương tác tác dụng lên nhau hai lực cùng giá, cùng độ lớn, ngược chiều."),
    ("Trọng lực", "P = m·g", "Lực hút của Trái Đất tác dụng lên vật có khối lượng m."),
    ("Lực ma sát trượt", "F_ms = μ·N", "Tỉ lệ thuận với độ lớn áp lực pháp tuyến N và ngược chiều chuyển động."),
    ("Phân tích vectơ", "a_x = a·cosθ, a_y = a·sinθ", "Chiếu vectơ lên hai trục tọa độ vuông góc Ox và Oy."),
    ("Động năng", "W_đ = ½·m·v²", "Năng lượng của vật do chuyển động."),
    ("Thế năng trọng trường", "W_t = m·g·h", "Năng lượng của vật trong trọng trường ở độ cao h."),
    ("Định luật Hooke", "F_đh = k·|Δl|", "Lực đàn hồi của lò xo tỉ lệ với độ biến dạng."),
]

PRINCIPLES_EN = [
    ("Newton's First Law", "ΣF = 0 ⇔ v = const", "An object remains at rest or in uniform motion when net force is zero."),
    ("Newton's Second Law", "F = m·a", "Acceleration is proportional to net force and inversely proportional to mass."),
    ("Newton's Third Law", "F₁₂ = −F₂₁", "For every action force there is an equal and opposite reaction force."),
    ("Weight / Gravity", "P = m·g", "Gravitational force exerted by Earth on a body of mass m."),
    ("Kinetic Friction", "f_k = μ·N", "Proportional to normal force N and opposes relative motion."),
    ("Vector Components", "a_x = a·cosθ, a_y = a·sinθ", "Projection of a vector onto orthogonal x and y axes."),
    ("Kinetic Energy", "K = ½·m·v²", "Energy associated with the motion of an object."),
    ("Gravitational Potential", "U = m·g·h", "Potential energy at height h in a uniform gravitational field."),
    ("Hooke's Law", "F_s = k·|Δx|", "Restoring force of an ideal spring proportional to displacement."),
]

QUANTITIES_VI = [
    ("Khối lượng", "m", "kg"),
    ("Gia tốc", "a", "m/s²"),
    ("Vận tốc", "v", "m/s"),
    ("Độ dời / Quãng đường", "s, d, x, y", "m"),
    ("Lực", "F, P, N, T", "N"),
    ("Góc nghiêng / Phương", "α, θ", "° (deg)"),
    ("Hệ số ma sát", "μ", "không thứ nguyên"),
    ("Thời gian", "t", "s"),
]

QUANTITIES_EN = [
    ("Mass", "m", "kg"),
    ("Acceleration", "a", "m/s²"),
    ("Velocity", "v", "m/s"),
    ("Displacement / Distance", "s, d, x, y", "m"),
    ("Force", "F, W, N, T", "N"),
    ("Angle", "α, θ", "° (deg)"),
    ("Coefficient of Friction", "μ", "dimensionless"),
    ("Time", "t", "s"),
]

UNITS_VI = [
    ("Newton", "N", "kg·m/s²"),
    ("Joule", "J", "N·m = kg·m²/s²"),
    ("Watt", "W", "J/s"),
    ("Mét", "m", "chiều dài"),
    ("Mét/giây", "m/s", "vận tốc"),
    ("Mét/giây²", "m/s²", "gia tốc"),
    ("Kilôgam", "kg", "khối lượng"),
    ("Độ", "° (deg)", "góc (180° = π rad)"),
]

UNITS_EN = [
    ("Newton", "N", "kg·m/s²"),
    ("Joule", "J", "N·m = kg·m²/s²"),
    ("Watt", "W", "J/s"),
    ("Meter", "m", "length"),
    ("Meter per second", "m/s", "velocity"),
    ("Meter per second²", "m/s²", "acceleration"),
    ("Kilogram", "kg", "mass"),
    ("Degree", "° (deg)", "angle (180° = π rad)"),
]

CONSTANTS_VI = [
    ("Gia tốc trọng trường chuẩn", "g", "9.8", "m/s²"),
    ("Hằng số hấp dẫn", "G", "6.674×10⁻¹¹", "N·m²/kg²"),
    ("Tốc độ ánh sáng trong chân không", "c", "3.0×10⁸", "m/s"),
    ("Số Pi", "π", "3.14159", "rad"),
]

CONSTANTS_EN = [
    ("Standard gravity", "g", "9.8", "m/s²"),
    ("Gravitational constant", "G", "6.674×10⁻¹¹", "N·m²/kg²"),
    ("Speed of light in vacuum", "c", "3.0×10⁸", "m/s"),
    ("Pi", "π", "3.14159", "rad"),
]


def rows_for(section: str, lang: str | None = None):
    code = (lang or i18n.language()).lower()
    is_en = code == "en"
    if section == "Principles":
        if is_en:
            return ("Principles", ("Principle", "Formula", "Description"), PRINCIPLES_EN)
        return ("Nguyên lý / Định luật", ("Tên định luật", "Công thức", "Mô tả"), PRINCIPLES_VI)
    if section == "Quantities":
        if is_en:
            return ("Quantities", ("Quantity", "Symbol", "SI Unit"), QUANTITIES_EN)
        return ("Đại lượng Vật lý", ("Đại lượng", "Ký hiệu", "Đơn vị SI"), QUANTITIES_VI)
    if section == "Units":
        if is_en:
            return ("Units", ("Unit", "Symbol", "Dimensions"), UNITS_EN)
        return ("Đơn vị đo", ("Đơn vị", "Ký hiệu", "Thứ nguyên / Quy đổi"), UNITS_VI)
    if section == "Constants":
        if is_en:
            return ("Constants", ("Constant", "Symbol", "Value", "Unit"), CONSTANTS_EN)
        return ("Hằng số Vật lý", ("Hằng số", "Ký hiệu", "Giá trị", "Đơn vị"), CONSTANTS_VI)
    return (section, ("Item", "Value"), [])

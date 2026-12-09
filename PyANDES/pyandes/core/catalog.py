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

CHEM_CONSTANTS_VI = [
    ("Hằng số khí", "R", "0.082 / 8.314", "L·atm/(mol·K) / J/(mol·K)"),
    ("Số Avogadro", "N_A", "6.022×10²³", "1/mol"),
    ("Hằng số Faraday", "F", "96485", "C/mol"),
]

CHEM_CONSTANTS_EN = [
    ("Gas constant", "R", "0.082 / 8.314", "L·atm/(mol·K) / J/(mol·K)"),
    ("Avogadro constant", "N_A", "6.022×10²³", "1/mol"),
    ("Faraday constant", "F", "96485", "C/mol"),
]

MATH_CONSTANTS_VI = [
    ("Số Pi", "π", "3.14159", ""),
    ("Số e (Napier)", "e", "2.71828", ""),
]

MATH_CONSTANTS_EN = [
    ("Pi", "π", "3.14159", ""),
    ("Euler's number", "e", "2.71828", ""),
]

MATH_THEOREMS_VI = [
    ("Định lý Pytago", "c² = a² + b²", "Bình phương cạnh huyền bằng tổng bình phương hai cạnh góc vuông."),
    ("Phương trình bậc nhất", "a·x + b = c ⇒ x = (c − b) / a", "Nghiệm duy nhất khi a ≠ 0."),
    ("Hằng đẳng thức (a+b)²", "(a + b)² = a² + 2ab + b²", "Khai triển bình phương của một tổng."),
    ("Diện tích tam giác", "S = ½ · a · h", "Nửa tích cạnh đáy và chiều cao tương ứng."),
]

MATH_THEOREMS_EN = [
    ("Pythagorean Theorem", "c² = a² + b²", "Square of hypotenuse equals sum of squares of the two legs."),
    ("Linear Equation", "a·x + b = c ⇒ x = (c − b) / a", "Unique solution when a ≠ 0."),
    ("Binomial Square", "(a + b)² = a² + 2ab + b²", "Expansion of the square of a sum."),
    ("Triangle Area", "A = ½ · b · h", "Half the product of base and altitude."),
]

MATH_FORMULAS_VI = [
    ("Chu vi đường tròn", "C = 2·π·r", "r là bán kính"),
    ("Diện tích hình tròn", "S = π·r²", "r là bán kính"),
    ("Khoảng cách 2 điểm", "d = √((x₂−x₁)² + (y₂−y₁)²)", "Hệ tọa độ Oxy"),
]

MATH_FORMULAS_EN = [
    ("Circle Circumference", "C = 2·π·r", "r is radius"),
    ("Circle Area", "A = π·r²", "r is radius"),
    ("Euclidean Distance", "d = √((x₂−x₁)² + (y₂−y₁)²)", "Cartesian Oxy plane"),
]

CHEM_LAWS_VI = [
    ("Số mol theo khối lượng", "n = m / M", "m: khối lượng chất tan (g), M: khối lượng mol (g/mol)."),
    ("Nồng độ mol dung dịch", "C_M = n / V", "n: số mol chất tan (mol), V: thể tích dung dịch (L)."),
    ("Nồng độ phần trăm", "C% = (m_ct / m_dd) · 100%", "Tỉ lệ phần trăm khối lượng chất tan trong dung dịch."),
    ("Phương trình khí lý tưởng", "P·V = n·R·T", "R = 0.082 L·atm/(mol·K) = 8.314 J/(mol·K)."),
]

CHEM_LAWS_EN = [
    ("Moles from Mass", "n = m / M", "m: solute mass (g), M: molar mass (g/mol)."),
    ("Molarity", "C = n / V", "n: moles of solute (mol), V: solution volume (L)."),
    ("Mass Percent", "w% = (m_solute / m_solution) · 100%", "Percentage of solute mass in total solution mass."),
    ("Ideal Gas Law", "P·V = n·R·T", "R = 0.082 L·atm/(mol·K) = 8.314 J/(mol·K)."),
]

CHEM_MOLAR_VI = [
    ("Nước", "H₂O", "18.0", "g/mol"),
    ("Natri clorua (muối ăn)", "NaCl", "58.5", "g/mol"),
    ("Axit clohidric", "HCl", "36.5", "g/mol"),
    ("Natri hidroxit", "NaOH", "40.0", "g/mol"),
    ("Axit sunfuric", "H₂SO₄", "98.0", "g/mol"),
]

CHEM_MOLAR_EN = [
    ("Water", "H₂O", "18.0", "g/mol"),
    ("Sodium chloride", "NaCl", "58.5", "g/mol"),
    ("Hydrochloric acid", "HCl", "36.5", "g/mol"),
    ("Sodium hydroxide", "NaOH", "40.0", "g/mol"),
    ("Sulfuric acid", "H₂SO₄", "98.0", "g/mol"),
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
        return ("Hằng số khoa học", ("Hằng số", "Ký hiệu", "Giá trị", "Đơn vị"), CONSTANTS_VI)
    if section == "ChemConstants":
        if is_en:
            return ("Chemistry Constants", ("Constant", "Symbol", "Value", "Unit"), CHEM_CONSTANTS_EN)
        return ("Hằng số Hóa học", ("Hằng số", "Ký hiệu", "Giá trị", "Đơn vị"), CHEM_CONSTANTS_VI)
    if section == "MathConstants":
        if is_en:
            return ("Math Constants", ("Constant", "Symbol", "Value", "Unit"), MATH_CONSTANTS_EN)
        return ("Hằng số Toán học", ("Hằng số", "Ký hiệu", "Giá trị", "Đơn vị"), MATH_CONSTANTS_VI)
    if section == "MathTheorems":
        if is_en:
            return ("Math Theorems", ("Theorem", "Formula", "Description"), MATH_THEOREMS_EN)
        return ("Định lý Toán học", ("Định lý", "Hệ thức", "Mô tả"), MATH_THEOREMS_VI)
    if section == "MathFormulas":
        if is_en:
            return ("Math Formulas", ("Topic", "Formula", "Notes"), MATH_FORMULAS_EN)
        return ("Công thức Toán", ("Nội dung", "Công thức", "Ghi chú"), MATH_FORMULAS_VI)
    if section == "ChemLaws":
        if is_en:
            return ("Stoichiometry Laws", ("Law / Formula", "Equation", "Description"), CHEM_LAWS_EN)
        return ("Định luật & Công thức Hóa", ("Tên công thức", "Biểu thức", "Giải thích"), CHEM_LAWS_VI)
    if section == "ChemMolarMasses":
        if is_en:
            return ("Common Molar Masses", ("Substance", "Formula", "M", "Unit"), CHEM_MOLAR_EN)
        return ("Khối lượng mol thường gặp", ("Chất", "Công thức", "M", "Đơn vị"), CHEM_MOLAR_VI)
    return (section, ("Item", "Value"), [])

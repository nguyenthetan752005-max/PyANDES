# -*- coding: utf-8 -*-
"""Kiểm tra Đơn vị đo & Thứ nguyên khoa học 5 chiều SI `[M, L, T, I, N]` thuần Python.

Thay thế & mở rộng `Algebra/src/dimenchk.cpp`, `parseunit.cpp`, `units.h` và `KB/circuit-ontology.cl` của Andes gốc:
- Biểu diễn 5 thứ nguyên cơ bản SI `[M, L, T, I, N]` (kg, m, s, A, mol) với số mũ hữu tỉ (`Fraction`).
- Hỗ trợ đầy đủ Cơ học (`m/s²`, `N`, `J`, `W`...), Điện học (`A`, `mA`, `V`, `Ω`, `C`, `F`) và Hóa học (`mol`, `L`, `mL`, `g/mol`, `mol/L`).
- Kiểm tra & quy đổi đơn vị trên ô Đáp số (`500 cm/s²` -> `5 m/s²`, `2000 mA` -> `2 A`, `500 mL` -> `0.5 L`).
- Phân tích cây biểu thức SymPy để phát hiện lỗi không đồng nhất thứ nguyên (vd `F = m + a`, `U = I + R`, `C = m + V`).
"""
from __future__ import annotations

import math
import re
from dataclasses import dataclass
from fractions import Fraction
from typing import Dict, Iterable, Optional, Tuple

import sympy as sp

from .i18n import tr


@dataclass(frozen=True)
class Dimension:
    """Vector thứ nguyên SI 5 chiều cơ bản: M^m * L^l * T^t * I^i * N^n."""

    m: Fraction = Fraction(0)
    l: Fraction = Fraction(0)
    t: Fraction = Fraction(0)
    i: Fraction = Fraction(0)
    n: Fraction = Fraction(0)

    def __mul__(self, other: "Dimension") -> "Dimension":
        return Dimension(
            self.m + other.m,
            self.l + other.l,
            self.t + other.t,
            self.i + other.i,
            self.n + other.n,
        )

    def __truediv__(self, other: "Dimension") -> "Dimension":
        return Dimension(
            self.m - other.m,
            self.l - other.l,
            self.t - other.t,
            self.i - other.i,
            self.n - other.n,
        )

    def power(self, exp: Fraction) -> "Dimension":
        return Dimension(
            self.m * exp,
            self.l * exp,
            self.t * exp,
            self.i * exp,
            self.n * exp,
        )

    @property
    def is_dimensionless(self) -> bool:
        return (
            self.m == 0
            and self.l == 0
            and self.t == 0
            and self.i == 0
            and self.n == 0
        )

    def format_si(self) -> str:
        """Trả chuỗi thứ nguyên SI gọn đẹp để hiển thị phản hồi cho người học."""
        if self.is_dimensionless:
            return "1"
        named = {
            DIM_MASS: "kg",
            DIM_LENGTH: "m",
            DIM_TIME: "s",
            DIM_CURRENT: "A",
            DIM_AMOUNT: "mol",
            DIM_VELOCITY: "m/s",
            DIM_ACCEL: "m/s²",
            DIM_FORCE: "N (kg·m/s²)",
            DIM_ENERGY: "J (kg·m²/s²)",
            DIM_POWER: "W (kg·m²/s³)",
            DIM_CHARGE: "C (A·s)",
            DIM_VOLTAGE: "V (kg·m²/(s³·A))",
            DIM_RESISTANCE: "Ω (V/A)",
            DIM_CAPACITANCE: "F (C/V)",
            DIM_VOLUME: "m³ (L)",
            DIM_MOLAR_MASS: "kg/mol (g/mol)",
            DIM_MOLARITY: "mol/m³ (mol/L)",
        }
        if self in named:
            return named[self]

        def _fmt_part(sym: str, p: Fraction) -> str:
            if p == 1:
                return sym
            if p.denominator == 1:
                return f"{sym}^{p.numerator}"
            return f"{sym}^({p.numerator}/{p.denominator})"

        num_parts = []
        den_parts = []
        for sym, exp in (
            ("kg", self.m),
            ("m", self.l),
            ("s", self.t),
            ("A", self.i),
            ("mol", self.n),
        ):
            if exp > 0:
                num_parts.append(_fmt_part(sym, exp))
            elif exp < 0:
                den_parts.append(_fmt_part(sym, -exp))
        num = "·".join(num_parts) if num_parts else "1"
        if not den_parts:
            return num
        return f"{num}/{'·'.join(den_parts)}"


DIM_SCALAR = Dimension()
DIM_MASS = Dimension(m=Fraction(1))
DIM_LENGTH = Dimension(l=Fraction(1))
DIM_TIME = Dimension(t=Fraction(1))
DIM_CURRENT = Dimension(i=Fraction(1))
DIM_AMOUNT = Dimension(n=Fraction(1))
DIM_VELOCITY = Dimension(l=Fraction(1), t=Fraction(-1))
DIM_ACCEL = Dimension(l=Fraction(1), t=Fraction(-2))
DIM_FORCE = Dimension(m=Fraction(1), l=Fraction(1), t=Fraction(-2))
DIM_ENERGY = Dimension(m=Fraction(1), l=Fraction(2), t=Fraction(-2))
DIM_POWER = Dimension(m=Fraction(1), l=Fraction(2), t=Fraction(-3))
DIM_CHARGE = Dimension(t=Fraction(1), i=Fraction(1))
DIM_VOLTAGE = Dimension(m=Fraction(1), l=Fraction(2), t=Fraction(-3), i=Fraction(-1))
DIM_RESISTANCE = Dimension(m=Fraction(1), l=Fraction(2), t=Fraction(-3), i=Fraction(-2))
DIM_CAPACITANCE = Dimension(m=Fraction(-1), l=Fraction(-2), t=Fraction(4), i=Fraction(2))
DIM_VOLUME = Dimension(l=Fraction(3))
DIM_MOLAR_MASS = Dimension(m=Fraction(1), n=Fraction(-1))
DIM_MOLARITY = Dimension(l=Fraction(-3), n=Fraction(1))


@dataclass(frozen=True)
class UnitSpec:
    symbol: str
    factor_to_si: float
    dim: Dimension


# Bảng đơn vị Cơ học chuẩn (mọi biến thể viết thường/ký hiệu mũ được chuẩn hóa trước khi tra)
_UNIT_TABLE: Dict[str, UnitSpec] = {
    "": UnitSpec("", 1.0, DIM_SCALAR),
    # Góc & vô hướng
    "°": UnitSpec("°", 1.0, DIM_SCALAR),
    "deg": UnitSpec("°", 1.0, DIM_SCALAR),
    "rad": UnitSpec("rad", 1.0, DIM_SCALAR),
    # Khối lượng
    "kg": UnitSpec("kg", 1.0, DIM_MASS),
    "g": UnitSpec("g", 1e-3, DIM_MASS),
    "mg": UnitSpec("mg", 1e-6, DIM_MASS),
    "ton": UnitSpec("ton", 1e3, DIM_MASS),
    "tấn": UnitSpec("tấn", 1e3, DIM_MASS),
    # Chiều dài
    "m": UnitSpec("m", 1.0, DIM_LENGTH),
    "cm": UnitSpec("cm", 1e-2, DIM_LENGTH),
    "mm": UnitSpec("mm", 1e-3, DIM_LENGTH),
    "km": UnitSpec("km", 1e3, DIM_LENGTH),
    # Thời gian
    "s": UnitSpec("s", 1.0, DIM_TIME),
    "sec": UnitSpec("s", 1.0, DIM_TIME),
    "ms": UnitSpec("ms", 1e-3, DIM_TIME),
    "min": UnitSpec("min", 60.0, DIM_TIME),
    "phút": UnitSpec("phút", 60.0, DIM_TIME),
    "h": UnitSpec("h", 3600.0, DIM_TIME),
    "hr": UnitSpec("hr", 3600.0, DIM_TIME),
    "giờ": UnitSpec("giờ", 3600.0, DIM_TIME),
    # Vận tốc
    "m/s": UnitSpec("m/s", 1.0, DIM_VELOCITY),
    "cm/s": UnitSpec("cm/s", 1e-2, DIM_VELOCITY),
    "km/h": UnitSpec("km/h", 1.0 / 3.6, DIM_VELOCITY),
    "km/hr": UnitSpec("km/h", 1.0 / 3.6, DIM_VELOCITY),
    # Gia tốc
    "m/s^2": UnitSpec("m/s²", 1.0, DIM_ACCEL),
    "m/s2": UnitSpec("m/s²", 1.0, DIM_ACCEL),
    "cm/s^2": UnitSpec("cm/s²", 1e-2, DIM_ACCEL),
    "cm/s2": UnitSpec("cm/s²", 1e-2, DIM_ACCEL),
    "km/s^2": UnitSpec("km/s²", 1e3, DIM_ACCEL),
    # Lực
    "n": UnitSpec("N", 1.0, DIM_FORCE),
    "kn": UnitSpec("kN", 1e3, DIM_FORCE),
    "mn": UnitSpec("mN", 1e-3, DIM_FORCE),
    "kg*m/s^2": UnitSpec("N", 1.0, DIM_FORCE),
    # Công & Năng lượng
    "j": UnitSpec("J", 1.0, DIM_ENERGY),
    "kj": UnitSpec("kJ", 1e3, DIM_ENERGY),
    "n*m": UnitSpec("N·m", 1.0, DIM_ENERGY),
    # Công suất
    "w": UnitSpec("W", 1.0, DIM_POWER),
    "kw": UnitSpec("kW", 1e3, DIM_POWER),
    # Điện học (ánh xạ KB/circuit-ontology.cl của Andes gốc: A, V, ohm, C, F)
    "a": UnitSpec("A", 1.0, DIM_CURRENT),
    "ma": UnitSpec("mA", 1e-3, DIM_CURRENT),
    "ka": UnitSpec("kA", 1e3, DIM_CURRENT),
    "v": UnitSpec("V", 1.0, DIM_VOLTAGE),
    "mv": UnitSpec("mV", 1e-3, DIM_VOLTAGE),
    "kv": UnitSpec("kV", 1e3, DIM_VOLTAGE),
    "ohm": UnitSpec("Ω", 1.0, DIM_RESISTANCE),
    "kohm": UnitSpec("kΩ", 1e3, DIM_RESISTANCE),
    "mohm": UnitSpec("MΩ", 1e6, DIM_RESISTANCE),
    "c": UnitSpec("C", 1.0, DIM_CHARGE),
    "mc": UnitSpec("mC", 1e-3, DIM_CHARGE),
    "uc": UnitSpec("µC", 1e-6, DIM_CHARGE),
    "f": UnitSpec("F", 1.0, DIM_CAPACITANCE),
    "mf": UnitSpec("mF", 1e-3, DIM_CAPACITANCE),
    "uf": UnitSpec("µF", 1e-6, DIM_CAPACITANCE),
    # Hóa học & Thể tích (mở rộng đa môn SI [N])
    "mol": UnitSpec("mol", 1.0, DIM_AMOUNT),
    "mmol": UnitSpec("mmol", 1e-3, DIM_AMOUNT),
    "l": UnitSpec("L", 1e-3, DIM_VOLUME),
    "ml": UnitSpec("mL", 1e-6, DIM_VOLUME),
    "m^3": UnitSpec("m³", 1.0, DIM_VOLUME),
    "m3": UnitSpec("m³", 1.0, DIM_VOLUME),
    "cm^3": UnitSpec("cm³", 1e-6, DIM_VOLUME),
    "cm3": UnitSpec("cm³", 1e-6, DIM_VOLUME),
    "g/mol": UnitSpec("g/mol", 1e-3, DIM_MOLAR_MASS),
    "kg/mol": UnitSpec("kg/mol", 1.0, DIM_MOLAR_MASS),
    "mol/l": UnitSpec("mol/L", 1e3, DIM_MOLARITY),
    "mol/m^3": UnitSpec("mol/m³", 1.0, DIM_MOLARITY),
    "mol/m3": UnitSpec("mol/m³", 1.0, DIM_MOLARITY),
}

# Thứ nguyên mặc định cho các ký hiệu vật lý trung gian phổ biến (không cần khai báo trong givens)
DEFAULT_SYMBOL_DIMS: Dict[str, Dimension] = {
    "m": DIM_MASS,
    "M": DIM_MASS,
    "g": DIM_ACCEL,
    "a": DIM_ACCEL,
    "a_x": DIM_ACCEL,
    "a_y": DIM_ACCEL,
    "v": DIM_VELOCITY,
    "v0": DIM_VELOCITY,
    "v_0": DIM_VELOCITY,
    "t": DIM_TIME,
    "s": DIM_LENGTH,
    "h": DIM_LENGTH,
    "d": DIM_LENGTH,
    "dx": DIM_LENGTH,
    "dy": DIM_LENGTH,
    "x": DIM_LENGTH,
    "y": DIM_LENGTH,
    "F": DIM_FORCE,
    "P": DIM_FORCE,
    "N": DIM_FORCE,
    "T": DIM_FORCE,
    "f_ms": DIM_FORCE,
    "F_ms": DIM_FORCE,
    "f_k": DIM_FORCE,
    "f_dh": DIM_FORCE,
    "P_x": DIM_FORCE,
    "P_y": DIM_FORCE,
    "F_x": DIM_FORCE,
    "F_y": DIM_FORCE,
    "W": DIM_ENERGY,
    "K": DIM_ENERGY,
    "U_g": DIM_ENERGY,
    "E": DIM_ENERGY,
    "I": DIM_CURRENT,
    "I1": DIM_CURRENT,
    "I2": DIM_CURRENT,
    "U": DIM_VOLTAGE,
    "U1": DIM_VOLTAGE,
    "U2": DIM_VOLTAGE,
    "R": DIM_RESISTANCE,
    "R1": DIM_RESISTANCE,
    "R2": DIM_RESISTANCE,
    "R_eq": DIM_RESISTANCE,
    "q": DIM_CHARGE,
    "P_e": DIM_POWER,
    "alpha": DIM_SCALAR,
    "beta": DIM_SCALAR,
    "theta": DIM_SCALAR,
    "gamma": DIM_SCALAR,
    "phi": DIM_SCALAR,
    "mu": DIM_SCALAR,
}

CHEMISTRY_SYMBOL_DIMS: Dict[str, Dimension] = {
    "m": DIM_MASS,
    "M": DIM_MOLAR_MASS,
    "n": DIM_AMOUNT,
    "V": DIM_VOLUME,
    "C": DIM_MOLARITY,
    "C_M": DIM_MOLARITY,
}


def normalize_unit_str(unit_str: str) -> str:
    s = (unit_str or "").strip()
    if not s:
        return ""
    for old, new in (
        ("²", "^2"),
        ("³", "^3"),
        ("·", "*"),
        ("⋅", "*"),
        ("Ω", "ohm"),
        ("Ω", "ohm"),
        ("µ", "u"),
        ("μ", "u"),
        (" ", ""),
    ):
        s = s.replace(old, new)
    return s.lower()


def parse_unit(unit_str: str) -> Optional[UnitSpec]:
    """Phân tích chuỗi đơn vị thành `UnitSpec` (hệ số quy về SI + thứ nguyên)."""
    key = normalize_unit_str(unit_str)
    if key in _UNIT_TABLE:
        return _UNIT_TABLE[key]
    # Thử phân tích đơn vị thương số đơn giản dạng `A/B` (vd `N/kg`)
    if key.count("/") == 1:
        num_k, den_k = key.split("/", 1)
        if num_k in _UNIT_TABLE and den_k in _UNIT_TABLE:
            u_num = _UNIT_TABLE[num_k]
            u_den = _UNIT_TABLE[den_k]
            return UnitSpec(
                symbol=unit_str.strip(),
                factor_to_si=u_num.factor_to_si / u_den.factor_to_si,
                dim=u_num.dim / u_den.dim,
            )
    return None


# --------------------------------------------------------------------------
# 1. Phân tích & Quy đổi Đáp án số kèm đơn vị (ô Đáp số)
# --------------------------------------------------------------------------

_QTY_RE = re.compile(
    r"^\s*([+-]?(?:\d+(?:[.,]\d*)?|[.,]\d+)(?:[eE][+-]?\d+)?)\s*(.*)$"
)


@dataclass
class QuantityAnswerResult:
    ok: bool
    value_in_expected_unit: Optional[float] = None
    raw_value: Optional[float] = None
    entered_unit: str = ""
    converted: bool = False
    error_kind: Optional[str] = None  # invalid_number | unknown_unit | unit_mismatch
    message: str = ""


def parse_quantity_answer(raw_text: str, expected_unit: str) -> QuantityAnswerResult:
    """Phân tích chuỗi đáp số người học nhập (vd `5`, `5 m/s²`, `500 cm/s^2`, `5 N`)."""
    txt = (raw_text or "").strip()
    if not txt:
        return QuantityAnswerResult(
            ok=False, error_kind="invalid_number", message=tr("tutor.ans_missing")
        )

    m = _QTY_RE.match(txt)
    if not m:
        return QuantityAnswerResult(
            ok=False, error_kind="invalid_number", message=tr("tutor.ans_missing")
        )

    num_str, unit_part = m.group(1), m.group(2).strip()
    try:
        raw_val = float(num_str.replace(",", "."))
    except ValueError:
        return QuantityAnswerResult(
            ok=False, error_kind="invalid_number", message=tr("tutor.ans_missing")
        )
    if math.isnan(raw_val) or math.isinf(raw_val):
        return QuantityAnswerResult(
            ok=False, error_kind="invalid_number", message=tr("tutor.ans_missing")
        )

    # Không nhập đơn vị -> mặc định dùng đúng đơn vị đề bài hiển thị bên cạnh ô đáp số
    if not unit_part:
        return QuantityAnswerResult(
            ok=True,
            value_in_expected_unit=raw_val,
            raw_value=raw_val,
            entered_unit=expected_unit,
            converted=False,
        )

    # Khớp trực tiếp chuỗi đơn vị mục tiêu (hỗ trợ cả đơn vị Hóa/Toán như mol/L, atm, ...)
    if expected_unit and normalize_unit_str(unit_part) == normalize_unit_str(expected_unit):
        return QuantityAnswerResult(
            ok=True,
            value_in_expected_unit=raw_val,
            raw_value=raw_val,
            entered_unit=unit_part,
            converted=False,
        )

    exp_spec = parse_unit(expected_unit)
    ent_spec = parse_unit(unit_part)

    if ent_spec is None:
        return QuantityAnswerResult(
            ok=False,
            raw_value=raw_val,
            entered_unit=unit_part,
            error_kind="unknown_unit",
            message=tr("unit.unknown", unit=unit_part, expected=expected_unit),
        )

    if exp_spec is None:
        # Đề bài có đơn vị tùy chỉnh ngoài bảng -> so khớp chuỗi chuẩn hóa
        if normalize_unit_str(unit_part) == normalize_unit_str(expected_unit):
            return QuantityAnswerResult(
                ok=True,
                value_in_expected_unit=raw_val,
                raw_value=raw_val,
                entered_unit=unit_part,
            )
        return QuantityAnswerResult(
            ok=False,
            raw_value=raw_val,
            entered_unit=unit_part,
            error_kind="unit_mismatch",
            message=tr(
                "unit.mismatch",
                entered=unit_part,
                entered_dim=ent_spec.dim.format_si(),
                expected=expected_unit,
                expected_dim=expected_unit,
            ),
        )

    if ent_spec.dim != exp_spec.dim:
        return QuantityAnswerResult(
            ok=False,
            raw_value=raw_val,
            entered_unit=unit_part,
            error_kind="unit_mismatch",
            message=tr(
                "unit.mismatch",
                entered=unit_part,
                entered_dim=ent_spec.dim.format_si(),
                expected=expected_unit,
                expected_dim=exp_spec.dim.format_si(),
            ),
        )

    # Cùng thứ nguyên -> quy đổi chính xác sang đơn vị mục tiêu của bài toán
    converted_val = raw_val * (ent_spec.factor_to_si / exp_spec.factor_to_si)
    did_convert = abs(ent_spec.factor_to_si - exp_spec.factor_to_si) > 1e-12
    return QuantityAnswerResult(
        ok=True,
        value_in_expected_unit=converted_val,
        raw_value=raw_val,
        entered_unit=unit_part,
        converted=did_convert,
    )


# --------------------------------------------------------------------------
# 2. Kiểm tra tính đồng nhất Thứ nguyên của Phương trình (AST SymPy)
# --------------------------------------------------------------------------

@dataclass
class DimensionCheckResult:
    ok: bool
    error_kind: Optional[str] = None  # dim_add | dim_eq | dim_trig
    message: str = ""


class _DimError(Exception):
    def __init__(self, kind: str, message: str) -> None:
        super().__init__(message)
        self.kind = kind
        self.message = message


def build_var_dimensions(
    given_units: Dict[str, str],
    target: str,
    target_unit: str,
    subject: str = "physics",
) -> Dict[str, Dimension]:
    """Xây bảng thứ nguyên cho các biến của bài toán theo môn học + đơn vị givens/target."""
    subj = (subject or "physics").strip().lower()
    if subj == "chemistry":
        dims = dict(CHEMISTRY_SYMBOL_DIMS)
    elif subj == "physics":
        dims = dict(DEFAULT_SYMBOL_DIMS)
    else:
        dims = {}
    for name, unit in given_units.items():
        if not (unit or "").strip() and name in dims:
            continue
        spec = parse_unit(unit)
        if spec is not None:
            dims[name] = spec.dim
    if target and (target_unit or "").strip():
        t_spec = parse_unit(target_unit)
        if t_spec is not None:
            dims[target] = t_spec.dim
    return dims


def _infer_expr_dim(
    expr: sp.Expr, var_dims: Dict[str, Dimension]
) -> Optional[Dimension]:
    """Suy luận thứ nguyên của 1 biểu thức SymPy; trả None nếu chứa biến chưa rõ thứ nguyên."""
    if expr.is_Number or expr is sp.pi:
        return DIM_SCALAR

    if isinstance(expr, sp.Symbol):
        return var_dims.get(expr.name)

    if isinstance(expr, sp.Add):
        known_dim: Optional[Dimension] = None
        for arg in expr.args:
            # Bỏ qua số 0 (vì `expr - 0` luôn hợp lệ)
            if arg == 0:
                continue
            d = _infer_expr_dim(arg, var_dims)
            if d is None:
                continue
            if known_dim is None:
                known_dim = d
            elif d != known_dim:
                raise _DimError(
                    "dim_add",
                    tr("alg.dim_add", d1=known_dim.format_si(), d2=d.format_si()),
                )
        return known_dim

    if isinstance(expr, sp.Mul):
        total = DIM_SCALAR
        for arg in expr.args:
            d = _infer_expr_dim(arg, var_dims)
            if d is None:
                return None
            total = total * d
        return total

    if isinstance(expr, sp.Pow):
        base, exp = expr.args
        base_dim = _infer_expr_dim(base, var_dims)
        if base_dim is None:
            return None
        if exp.is_Rational:
            frac = Fraction(int(exp.p), int(exp.q))
            return base_dim.power(frac)
        if exp.is_Float:
            frac = Fraction(float(exp)).limit_denominator(12)
            return base_dim.power(frac)
        if base_dim.is_dimensionless:
            return DIM_SCALAR
        return None

    if isinstance(expr, (sp.sin, sp.cos, sp.tan)):
        arg_dim = _infer_expr_dim(expr.args[0], var_dims)
        if arg_dim is not None and not arg_dim.is_dimensionless:
            raise _DimError(
                "dim_trig", tr("alg.dim_trig", dim=arg_dim.format_si())
            )
        return DIM_SCALAR

    if isinstance(expr, sp.Abs):
        return _infer_expr_dim(expr.args[0], var_dims)

    return None


def check_equation_dimensions(
    lhs: sp.Expr, rhs: sp.Expr, var_dims: Dict[str, Dimension]
) -> DimensionCheckResult:
    """Kiểm tra tính đồng nhất thứ nguyên hai vế của phương trình `lhs = rhs`."""
    try:
        d_lhs = _infer_expr_dim(lhs, var_dims)
        d_rhs = _infer_expr_dim(rhs, var_dims)
    except _DimError as err:
        return DimensionCheckResult(ok=False, error_kind=err.kind, message=err.message)

    # Nếu một vế là hằng số 0 (vd `F - m*a = 0`) thì không so sánh vế 0 với thứ nguyên vế kia
    if lhs == 0 or rhs == 0:
        return DimensionCheckResult(ok=True)

    if d_lhs is not None and d_rhs is not None and d_lhs != d_rhs:
        return DimensionCheckResult(
            ok=False,
            error_kind="dim_eq",
            message=tr("alg.dim_eq", lhs_dim=d_lhs.format_si(), rhs_dim=d_rhs.format_si()),
        )
    return DimensionCheckResult(ok=True)

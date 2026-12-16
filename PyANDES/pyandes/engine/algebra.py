# -*- coding: utf-8 -*-
"""Bộ xử lý đại số ký hiệu bằng SymPy (thay thế Algebra/src C++ của Andes gốc).

Chức năng chính:
- Phân tích cú pháp phương trình người học (hỗ trợ nhân ẩn như `F = ma`, ký hiệu Hy Lạp).
- Giải hệ phương trình suy diễn từ CLIPSpy theo dạng ký hiệu và dạng số (đổi góc độ -> rad).
- Kiểm tra tương đương đại số / hệ quả hợp lệ của hệ phương trình (hỗ trợ nhiều cách viết,
  nhiều bước gộp hay tách).
- Chẩn đoán tự động các lỗi đại số kinh điển từ `KB/errors.cl` (nhầm sin/cos, sai dấu, đồng nhất thức).
"""
from __future__ import annotations

import math
import re
from dataclasses import dataclass
from typing import Dict, Iterable, List, Optional, Tuple

import sympy as sp
from sympy.parsing.sympy_parser import (
    convert_xor,
    implicit_multiplication_application,
    parse_expr,
    standard_transformations,
)

from ..core.i18n import tr
from ..core.units import build_var_dimensions, check_equation_dimensions

_TRANSFORMS = standard_transformations + (
    implicit_multiplication_application,
    convert_xor,
)

# Danh sách biến góc thường dùng (đơn vị độ trong bài tập Vật lý phổ thông/đại cương)
_ANGLE_VARS = {"alpha", "beta", "gamma", "theta", "phi", "theta1", "theta2", "theta_c"}

# Các tên đại lượng vật lý (gồm cả chữ cái đơn trùng built-in SymPy như N, S, E, I, Q, O)
_PROTECTED_MULTI_VARS = (
    "N", "S", "E", "I", "Q", "O", "C", "F", "P", "T", "W", "R", "U", "V", "A", "B", "G", "H", "K", "L", "M",
    "a", "b", "c", "d", "f", "g", "h", "k", "l", "m", "n", "p", "q", "r", "s", "t", "u", "v", "w", "x", "y", "z",
    "f_ms",
    "F_ms",
    "f_dh",
    "F_dh",
    "P_x",
    "P_y",
    "F_x",
    "F_y",
    "v_0",
    "v0",
    "dx",
    "dy",
    "d_x",
    "d_y",
    "alpha",
    "beta",
    "theta",
    "gamma",
    "phi",
    "mu",
    # --- PyANDES extension: multi-character physics symbols (momentum/fluids/electricity/waves/optics) ---
    "m1",
    "m2",
    "v1",
    "v2",
    "v1f",
    "v2f",
    "vf",
    "dt",
    "rho",
    "F_A",
    "A1",
    "A2",
    "p0",
    "p1",
    "p2",
    "h1",
    "h2",
    "q1",
    "q2",
    "epsilon0",
    "mu0",
    "emf",
    "Phi",
    "n1",
    "n2",
    "theta1",
    "theta2",
    "do",
    "di",
    "mag",
    "wl",
    "Ft",
    "a_c",
    "F_c",
    "F_g",
    "F_s",
    "W_e",
    "omega",
    "v0x",
    "v0y",
    "U_s",
    "K_rot",
    "L_ang",
    "tau",
    "alpha_ang",
    "v_orb",
    "U_g",
    "v_esc",
    "Q_flow",
    "U_e",
    "C1",
    "C2",
    "C_s",
    "C_p",
    "f_prime",
    "theta_c",
    "P_lens",
    "vo",
    "d1",
    "d2",
)


@dataclass
class AlgebraCheckResult:
    valid: bool
    reason: str
    error_kind: Optional[str] = None  # syntax | trivial | trig_swap | sign_error | wrong


def preprocess_expression(raw: str) -> str:
    """Chuẩn hóa ký hiệu Vật lý trước khi đưa vào SymPy parser."""
    s = (raw or "").strip()
    replacements = (
        ("α", "alpha"),
        ("β", "beta"),
        ("θ", "theta"),
        ("φ", "phi"),
        ("μ", "mu"),
        ("×", "*"),
        ("·", "*"),
        ("⋅", "*"),
        ("−", "-"),
        ("–", "-"),
        ("²", "**2"),
        ("³", "**3"),
        ("°", ""),
    )
    for old, new in replacements:
        s = s.replace(old, new)
    # Chuẩn hóa d_y -> dy, d_x -> dx để khớp ký hiệu nhất quán
    s = re.sub(r"\bd_y\b", "dy", s)
    s = re.sub(r"\bd_x\b", "dx", s)
    s = re.sub(r"\bv_0\b", "v0", s)
    s = re.sub(r"\bF_ms\b", "f_ms", s)
    return s


def _build_local_dict(extra_names: Iterable[str] = ()) -> Dict[str, sp.Basic]:
    local: Dict[str, sp.Basic] = {
        "sin": sp.sin,
        "cos": sp.cos,
        "tan": sp.tan,
        "asin": sp.asin,
        "acos": sp.acos,
        "atan": sp.atan,
        "sqrt": sp.sqrt,
        "pi": sp.pi,
        "abs": sp.Abs,
    }
    names = set(_PROTECTED_MULTI_VARS) | set(extra_names)
    for name in names:
        clean = preprocess_expression(name)
        if clean and re.match(r"^[A-Za-z_][A-Za-z0-9_]*$", clean) and clean not in local:
            local[clean] = sp.Symbol(clean)
    return local


_MAX_EXPR_LEN = 240
_FORBIDDEN_EXPR_RE = re.compile(
    r"(__|;|\[|\]|\{|\}|\"|'|\\|\b(?:import|eval|exec|lambda|open|getattr|setattr|delattr|compile|globals|locals)\b)",
    re.IGNORECASE,
)
_HUGE_EXP_RE = re.compile(r"(?:\*\*|\^)\s*\(?\s*\d{3,}")


def _is_safe_expression(text: str) -> bool:
    """Chặn biểu thức quá dài, ký tự nguy hiểm hoặc số mũ khổng lồ dễ gây treo CPU."""
    if not text or len(text) > _MAX_EXPR_LEN:
        return False
    if _FORBIDDEN_EXPR_RE.search(text):
        return False
    if _HUGE_EXP_RE.search(text):
        return False
    return True


def parse_equation(
    raw: str, known_vars: Iterable[str] = ()
) -> Optional[Tuple[sp.Expr, sp.Expr]]:
    """Tách và parse phương trình `LHS = RHS` thành cặp biểu thức SymPy (có rào chắn bảo mật)."""
    if not _is_safe_expression(raw or ""):
        return None
    cleaned = preprocess_expression(raw)
    if not _is_safe_expression(cleaned):
        return None
    if cleaned.count("=") != 1:
        return None
    lhs_str, rhs_str = (part.strip() for part in cleaned.split("=", 1))
    if not lhs_str or not rhs_str:
        return None
    # Coi MỌI định danh trong phương trình là ký hiệu nguyên tử (kể cả biến ẩn có
    # chữ số cuối như a1, P1, P2). Nếu không, implicit-multiplication của SymPy sẽ
    # tách "P2" thành 2*P và "a1" thành a*1, làm hỏng hệ phương trình đa vật.
    identifiers = set(re.findall(r"[A-Za-z_][A-Za-z0-9_]*", cleaned))
    local = _build_local_dict(set(known_vars) | identifiers)
    try:
        lhs = parse_expr(lhs_str, local_dict=local, transformations=_TRANSFORMS)
        rhs = parse_expr(rhs_str, local_dict=local, transformations=_TRANSFORMS)
        if not isinstance(lhs, sp.Expr) or not isinstance(rhs, sp.Expr):
            return None
        return lhs, rhs
    except (Exception, RecursionError, MemoryError):
        return None


def equations_equivalent(a: str, b: str) -> bool:
    """True nếu hai phương trình ``a`` và ``b`` tương đương đại số (best-effort).

    Hai phương trình coi là tương đương khi hiệu hai vế của chúng tỉ lệ với nhau
    (bội số hằng số khác 0). Có rào chắn an toàn qua ``parse_equation``.
    """
    pa = parse_equation(a)
    pb = parse_equation(b)
    if pa is None or pb is None:
        return False
    (l1, r1), (l2, r2) = pa, pb
    try:
        d1 = sp.simplify(l1 - r1)
        d2 = sp.simplify(l2 - r2)
        if d1 == 0 and d2 == 0:
            return True
        if d1 == 0 or d2 == 0:
            return False
        ratio = sp.simplify(d1 / d2)
        return bool(ratio.free_symbols == set() and ratio != 0)
    except (Exception, RecursionError, MemoryError):
        return False


def parse_expression(raw: str, known_vars: Iterable[str] = ()) -> Optional[sp.Expr]:
    """Parse một biểu thức (không có '=') thành SymPy; mọi định danh là ký hiệu nguyên tử."""
    if not _is_safe_expression(raw or ""):
        return None
    cleaned = preprocess_expression(raw)
    if not _is_safe_expression(cleaned):
        return None
    identifiers = set(re.findall(r"[A-Za-z_][A-Za-z0-9_]*", cleaned))
    local = _build_local_dict(set(known_vars) | identifiers)
    try:
        expr = parse_expr(cleaned, local_dict=local, transformations=_TRANSFORMS)
        return expr if isinstance(expr, sp.Expr) else None
    except (Exception, RecursionError, MemoryError):
        return None


def _pick_preferred_solution(
    sols: List[Dict[sp.Symbol, sp.Expr]],
) -> Dict[sp.Symbol, sp.Expr]:
    """Khi hệ bậc hai có nhiều nhánh nghiệm (±sqrt), ưu tiên nhánh dương vật lý/hình học."""
    if len(sols) == 1:
        return {k: sp.simplify(v) for k, v in sols[0].items()}

    def _score(sol: Dict[sp.Symbol, sp.Expr]) -> int:
        # Ưu tiên nghiệm không mang dấu '-' ở đầu chuỗi (vd `+sqrt(a**2 + b**2)`)
        s_val = 0
        for v in sol.values():
            sv = str(sp.simplify(v)).strip()
            if sv.startswith("-"):
                s_val -= 1
            else:
                s_val += 1
        return s_val

    best = max(sols, key=_score)
    return {k: sp.simplify(v) for k, v in best.items()}


def solve_symbolic_system(
    canonical_eqs: List[str],
    given_names: Iterable[str],
) -> Dict[sp.Symbol, sp.Expr]:
    """Giải hệ phương trình suy diễn để biểu diễn mọi ẩn phụ thuộc theo các biến dữ kiện."""
    known = set(given_names)
    parsed_eqs: List[sp.Eq] = []
    all_syms: set[sp.Symbol] = set()

    for eq_str in canonical_eqs:
        pair = parse_equation(eq_str, known_vars=known)
        if pair is None:
            continue
        lhs, rhs = pair
        parsed_eqs.append(sp.Eq(lhs, rhs))
        all_syms |= lhs.free_symbols | rhs.free_symbols

    if not parsed_eqs:
        return {}

    given_syms = {sp.Symbol(preprocess_expression(g)) for g in known}
    unknowns = sorted(all_syms - given_syms, key=lambda s: s.name)
    if not unknowns:
        return {}

    try:
        sols = sp.solve(parsed_eqs, unknowns, dict=True)
        if sols:
            return _pick_preferred_solution(sols)
    except Exception:
        pass
    return {}


def solve_numeric_target(
    canonical_eqs: List[str],
    givens: Dict[str, float],
    target: str,
    angle_units: Optional[Dict[str, str]] = None,
) -> Optional[float]:
    """Tính giá trị số của đại lượng mục tiêu từ hệ phương trình ký hiệu + dữ kiện."""
    sym_map = solve_symbolic_system(canonical_eqs, givens.keys())
    target_sym = sp.Symbol(preprocess_expression(target))
    if target_sym not in sym_map:
        return None

    expr = sym_map[target_sym]
    subs: Dict[sp.Symbol, float] = {}
    for name, val in givens.items():
        clean = preprocess_expression(name)
        sym = sp.Symbol(clean)
        unit = (angle_units or {}).get(name, "")
        is_deg = ("°" in unit) or ("deg" in unit.lower()) or (clean in _ANGLE_VARS)
        subs[sym] = math.radians(float(val)) if is_deg else float(val)

    try:
        num = expr.evalf(subs=subs)
        value = float(num)
        # Nếu đại lượng mục tiêu là một góc, quy đổi kết quả radian -> độ cho khớp bài tập.
        if preprocess_expression(target) in _ANGLE_VARS:
            value = math.degrees(value)
        return value
    except Exception:
        return None


def _is_satisfied_by_system(
    lhs: sp.Expr,
    rhs: sp.Expr,
    sym_solution: Dict[sp.Symbol, sp.Expr],
) -> bool:
    """Kiểm tra `lhs - rhs` có triệt tiêu khi thế nghiệm ký hiệu của hệ phương trình chuẩn."""
    diff = sp.simplify(lhs - rhs)
    if diff == 0:
        return False  # Đồng nhất thức tầm thường như a = a
    try:
        subbed = sp.simplify(diff.subs(sym_solution))
        if subbed == 0:
            return True
        if sp.trigsimp(subbed) == 0:
            return True
    except Exception:
        pass
    return False


def _is_satisfied_numerically(
    lhs: sp.Expr,
    rhs: sp.Expr,
    sym_solution: Dict[sp.Symbol, sp.Expr],
    givens: Dict[str, float],
    target: str,
    angle_units: Optional[Dict[str, str]] = None,
) -> bool:
    """Chấp nhận phương trình đã thay số hợp lệ (vd `10 = 2 * a`, `a = 10 / 2`), trừ gán đáp số trần `a = 5`."""
    target_sym = sp.Symbol(preprocess_expression(target))
    free = lhs.free_symbols | rhs.free_symbols
    if not (free & (set(sym_solution.keys()) | {target_sym})):
        return False
    # Không chấp nhận câu gán số trần dạng `a = 5` thay cho phương trình Vật lý
    if (lhs in sym_solution and rhs.is_Number) or (rhs in sym_solution and lhs.is_Number):
        return False

    subs: Dict[sp.Symbol, float] = {}
    for name, val in givens.items():
        clean = preprocess_expression(name)
        sym = sp.Symbol(clean)
        unit = (angle_units or {}).get(name, "")
        is_deg = ("°" in unit) or ("deg" in unit.lower()) or (clean in _ANGLE_VARS)
        subs[sym] = math.radians(float(val)) if is_deg else float(val)
    for sym, expr in sym_solution.items():
        try:
            subs[sym] = float(expr.evalf(subs=subs))
        except Exception:
            continue

    try:
        val = complex((lhs - rhs).evalf(subs=subs))
        return abs(val.imag) < 1e-6 and abs(val.real) <= 1e-2
    except Exception:
        return False


def check_student_equation(
    student_raw: str,
    canonical_eqs: List[str],
    givens: Dict[str, float],
    target: str,
    angle_units: Optional[Dict[str, str]] = None,
    target_unit: str = "",
    check_dimensions: bool = True,
    subject: str = "physics",
) -> AlgebraCheckResult:
    """Kiểm tra phương trình sinh viên nhập bằng đại số ký hiệu SymPy (+ thứ nguyên SI cho Vật lý)."""
    known = set(givens.keys()) | {target}
    sym_solution = solve_symbolic_system(canonical_eqs, givens.keys())
    known |= {s.name for s in sym_solution.keys()}

    pair = parse_equation(student_raw, known_vars=known)
    if pair is None:
        return AlgebraCheckResult(
            valid=False,
            reason=tr("alg.syntax"),
            error_kind="syntax",
        )

    lhs, rhs = pair
    try:
        if sp.simplify(lhs - rhs) == 0:
            return AlgebraCheckResult(
                valid=False,
                reason=tr("alg.trivial"),
                error_kind="trivial",
            )
    except Exception:
        return AlgebraCheckResult(
            valid=False,
            reason=tr("alg.syntax"),
            error_kind="syntax",
        )

    # 1) Kiểm tra tương đương ký hiệu đầy đủ (hỗ trợ biến đổi vế & gộp nhiều bước)
    if sym_solution and _is_satisfied_by_system(lhs, rhs, sym_solution):
        return AlgebraCheckResult(
            valid=True,
            reason=tr("alg.valid_sym"),
        )

    # 2) Kiểm tra trường hợp sinh viên thay số vào phương trình (vd `10 = 2 * a`)
    if sym_solution and _is_satisfied_numerically(
        lhs, rhs, sym_solution, givens, target, angle_units
    ):
        return AlgebraCheckResult(
            valid=True,
            reason=tr("alg.valid_num"),
        )

    # 3) Kiểm tra đồng nhất thứ nguyên SI 5 chiều [M, L, T, I, N] (Vật lý & Hóa học)
    if check_dimensions:
        var_dims = build_var_dimensions(
            angle_units or {}, target, target_unit, subject=subject
        )
        dim_res = check_equation_dimensions(lhs, rhs, var_dims)
        if not dim_res.ok:
            return AlgebraCheckResult(
                valid=False,
                reason=dim_res.message,
                error_kind=dim_res.error_kind,
            )

    # 3) Chẩn đoán lỗi đại số kinh điển (lấy cảm hứng từ KB/errors.cl của Andes)
    if sym_solution:
        # 3a. Nhầm sin <-> cos
        swapped_l = lhs.replace(sp.sin, sp.Function("__s2c__")).replace(sp.cos, sp.sin).replace(sp.Function("__s2c__"), sp.cos)
        swapped_r = rhs.replace(sp.sin, sp.Function("__s2c__")).replace(sp.cos, sp.sin).replace(sp.Function("__s2c__"), sp.cos)
        if (swapped_l != lhs or swapped_r != rhs) and _is_satisfied_by_system(
            swapped_l, swapped_r, sym_solution
        ):
            return AlgebraCheckResult(
                valid=False,
                reason=tr("alg.trig_swap"),
                error_kind="trig_swap",
            )

        # 3b. Sai dấu tổng thể (vd a = -g*sin(alpha)) hoặc sai dấu hạng tử trong phép cộng/trừ
        if _is_satisfied_by_system(lhs, -rhs, sym_solution):
            return AlgebraCheckResult(
                valid=False,
                reason=tr("alg.sign_global"),
                error_kind="sign_error",
            )
        for side_expr, other_expr in ((lhs, rhs), (rhs, lhs)):
            if isinstance(side_expr, sp.Add):
                args = list(side_expr.args)
                for i in range(len(args)):
                    flipped = sp.Add(*[(-a if j == i else a) for j, a in enumerate(args)])
                    if _is_satisfied_by_system(flipped, other_expr, sym_solution):
                        return AlgebraCheckResult(
                            valid=False,
                            reason=tr("alg.sign_term"),
                            error_kind="sign_error",
                        )

    return AlgebraCheckResult(
        valid=False,
        reason=tr("alg.wrong"),
        error_kind="wrong",
    )

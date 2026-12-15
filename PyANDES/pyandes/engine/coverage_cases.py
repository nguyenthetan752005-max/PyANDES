# -*- coding: utf-8 -*-
"""Bộ ca kiểm chứng độ phủ luật (synthetic coverage cases).

Mỗi ca là một bài tối giản (``givens -> target``) kích hoạt một luật CLIPS,
dùng **chung** cho hai mục đích để tránh trùng lặp dữ liệu:

- Golden test ``tests/test_physics_extended_rules.py`` (assert đáp số suy diễn).
- Báo cáo độ phủ luật của ``engine/evaluation.py`` (luật nào đã được kiểm chứng).

Các ca này do PyANDES tự soạn (không phụ thuộc kho đề ``.prb`` của Andes gốc).
"""
from __future__ import annotations

from typing import Dict, List, Optional, Sequence, Tuple

from ..core.schemas import GivenData, ProblemData

# (problem_id, givens, target, expected_answer)
CASES: List[Tuple[str, Sequence[Tuple[str, float, str]], str, float]] = [
    # --- Momentum & impulse ---
    ("momentum", [("m", 2.0, "kg"), ("v", 3.0, "m/s")], "p", 6.0),
    ("impulse", [("F", 10.0, "N"), ("dt", 0.5, "s")], "J", 5.0),
    ("inelastic", [("m1", 2.0, "kg"), ("v1", 3.0, "m/s"), ("m2", 4.0, "kg"), ("v2", 0.0, "m/s")], "vf", 1.0),
    ("elastic_v1f", [("m1", 2.0, "kg"), ("v1", 3.0, "m/s"), ("m2", 4.0, "kg"), ("v2", 0.0, "m/s")], "v1f", -1.0),
    ("elastic_v2f", [("m1", 2.0, "kg"), ("v1", 3.0, "m/s"), ("m2", 4.0, "kg"), ("v2", 0.0, "m/s")], "v2f", 2.0),
    # --- Fluids ---
    ("pressure", [("F", 100.0, "N"), ("A", 2.0, "m^2")], "p", 50.0),
    ("hydrostatic", [("rho", 1000.0, "kg/m^3"), ("g", 9.8, "m/s^2"), ("h", 2.0, "m")], "p", 19600.0),
    ("absolute_pressure", [("p0", 100000.0, "Pa"), ("rho", 1000.0, ""), ("g", 9.8, ""), ("h", 2.0, "")], "p", 119600.0),
    ("buoyancy", [("rho", 1000.0, ""), ("g", 9.8, ""), ("V", 0.002, "")], "F_A", 19.6),
    ("continuity", [("A1", 0.01, ""), ("v1", 2.0, ""), ("A2", 0.005, "")], "v2", 4.0),
    ("bernoulli", [("p1", 100000.0, ""), ("rho", 1000.0, ""), ("v1", 2.0, ""), ("v2", 4.0, "")], "p2", 94000.0),
    # --- Electrostatics ---
    ("coulomb", [("k", 9e9, ""), ("q1", 1e-6, ""), ("q2", 2e-6, ""), ("r", 0.1, "")], "F", 1.8),
    ("electric_field", [("k", 9e9, ""), ("q", 1e-6, ""), ("r", 0.1, "")], "E", 9e5),
    ("electric_potential", [("k", 9e9, ""), ("q", 1e-6, ""), ("r", 0.1, "")], "V", 9e4),
    ("capacitor_ch", [("C", 2e-6, ""), ("U", 12.0, "")], "Q", 2.4e-5),
    ("capacitance", [("epsilon0", 8.854e-12, ""), ("A", 0.01, ""), ("d", 0.001, "")], "C", 8.854e-11),
    ("capacitor_energy", [("C", 2e-6, ""), ("U", 12.0, "")], "W_e", 1.44e-4),
    # --- Magnetism ---
    ("magnetic_force", [("B", 0.5, ""), ("I", 2.0, ""), ("L", 0.3, ""), ("theta", 30.0, "°")], "F", 0.15),
    ("magnetic_field", [("mu0", 1.2566370614359173e-06, ""), ("I", 5.0, ""), ("r", 0.1, "")], "B", 1e-5),
    ("magnetic_flux", [("B", 0.5, ""), ("A", 0.01, ""), ("theta", 0.0, "°")], "Phi", 0.005),
    ("faraday", [("N", 100.0, ""), ("B", 0.5, ""), ("A", 0.01, ""), ("dt", 0.1, "")], "emf", -5.0),
    # --- Waves ---
    ("wave_speed", [("f", 50.0, ""), ("wl", 2.0, "")], "v", 100.0),
    ("wave_period", [("f", 50.0, "")], "T", 0.02),
    ("pendulum", [("L", 1.0, ""), ("g", 9.8, "")], "T", 2.00709),
    ("string_wave", [("Ft", 100.0, ""), ("mu", 0.01, "")], "v", 100.0),
    # --- Optics ---
    ("snell", [("n1", 1.0, ""), ("n2", 1.5, ""), ("theta1", 30.0, "°")], "theta2", 19.4712),
    ("lens", [("f", 0.1, ""), ("do", 0.2, "")], "di", 0.2),
    ("magnification", [("di", 0.2, ""), ("do", 0.2, "")], "mag", -1.0),
    # --- Depth: circular motion, Hooke, gravitation, Kirchhoff ---
    ("centripetal_a", [("v", 10.0, ""), ("r", 2.0, "")], "a_c", 50.0),
    ("centripetal_f", [("m", 2.0, ""), ("v", 10.0, ""), ("r", 2.0, "")], "F_c", 100.0),
    ("angular_velocity", [("T", 2.0, "")], "omega", 3.141592653589793),
    ("gravitation", [("G", 6.674e-11, ""), ("m1", 5.97e24, ""), ("m2", 7.35e22, ""), ("r", 3.84e8, "")], "F_g", 1.986e20),
    ("hooke", [("k", 100.0, ""), ("x", 0.1, "")], "F_s", 10.0),
    ("kirchhoff", [("I1", 2.0, ""), ("I2", 3.0, "")], "I", 5.0),
    # --- Full physics depth ---
    ("projectile_vx", [("v0", 10.0, ""), ("theta", 60.0, "°")], "v0x", 5.0),
    ("projectile_vy", [("v0", 10.0, ""), ("theta", 60.0, "°")], "v0y", 8.660254),
    ("elastic_pe", [("k", 100.0, ""), ("x", 0.2, "")], "U_s", 2.0),
    ("mech_power", [("F", 10.0, ""), ("v", 3.0, "")], "P", 30.0),
    ("we_theorem", [("m", 2.0, ""), ("v1", 1.0, ""), ("v2", 3.0, "")], "W_net", 8.0),
    ("atwood_a", [("m1", 3.0, ""), ("m2", 1.0, ""), ("g", 9.8, "")], "a", 4.9),
    ("atwood_t", [("m1", 3.0, ""), ("m2", 1.0, ""), ("g", 9.8, "")], "T", 14.7),
    ("circ_speed", [("r", 2.0, ""), ("T", 4.0, "")], "v", 3.141592653589793),
    ("centripetal_f_omega", [("m", 2.0, ""), ("omega", 3.0, ""), ("r", 2.0, "")], "F_c", 36.0),
    ("orbital_v", [("G", 6.674e-11, ""), ("M", 5.97e24, ""), ("r", 6.371e6, "")], "v_orb", 7908.2),
    ("grav_pe", [("G", 6.674e-11, ""), ("M", 5.97e24, ""), ("m", 1.0, ""), ("r", 6.371e6, "")], "U_g", -6.2539e7),
    ("escape_v", [("G", 6.674e-11, ""), ("M", 5.97e24, ""), ("R", 6.371e6, "")], "v_esc", 11183.8),
    ("flow_rate", [("A", 0.01, ""), ("v", 2.0, "")], "Q_flow", 0.02),
    ("bernoulli_g", [("p1", 100000.0, ""), ("rho", 1000.0, ""), ("v1", 2.0, ""), ("h1", 0.0, ""), ("g", 9.8, ""), ("v2", 4.0, ""), ("h2", 1.0, "")], "p2", 84200.0),
    ("e_pot_energy", [("k", 9e9, ""), ("q1", 1e-6, ""), ("q2", 2e-6, ""), ("r", 0.1, "")], "U_e", 0.18),
    ("uniform_field", [("E", 200.0, ""), ("d", 0.05, "")], "U", 10.0),
    ("cap_series", [("C1", 2e-6, ""), ("C2", 2e-6, "")], "C_s", 1e-6),
    ("cap_parallel", [("C1", 2e-6, ""), ("C2", 3e-6, "")], "C_p", 5e-6),
    ("mag_force_charge", [("q", 1e-6, ""), ("v", 100.0, ""), ("B", 0.5, ""), ("theta", 30.0, "°")], "F", 2.5e-5),
    ("motional_emf", [("B", 0.5, ""), ("L", 0.2, ""), ("v", 3.0, "")], "emf", 0.3),
    ("solenoid_b", [("mu0", 1.2566370614359173e-06, ""), ("N", 1000.0, ""), ("L", 0.5, ""), ("I", 2.0, "")], "B", 0.005026548245743669),
    ("fringe", [("wl", 5e-7, ""), ("D", 2.0, ""), ("a", 0.001, "")], "i", 0.001),
    ("standing_f", [("n", 2.0, ""), ("v", 100.0, ""), ("L", 1.0, "")], "f", 100.0),
    ("doppler", [("f", 500.0, ""), ("v", 340.0, ""), ("vo", 20.0, "")], "f_prime", 529.4117647058823),
    ("path_diff", [("d1", 3.0, ""), ("d2", 3.5, "")], "delta", 0.5),
    ("critical_angle", [("n1", 1.5, ""), ("n2", 1.0, "")], "theta_c", 41.810314895778596),
    ("lens_power", [("f", 0.5, "")], "P_lens", 2.0),
    ("torque", [("F", 10.0, ""), ("r", 0.2, ""), ("theta", 90.0, "°")], "tau", 2.0),
    ("newton2_rotation", [("tau", 10.0, ""), ("I", 2.0, "")], "alpha_ang", 5.0),
    ("rotational_ke", [("I", 2.0, ""), ("omega", 3.0, "")], "K_rot", 9.0),
    ("angular_momentum", [("I", 2.0, ""), ("omega", 3.0, "")], "L_ang", 6.0),
    # --- Kinematics, work and single-element circuits ---
    ("kin_v", [("v0", 5.0, "m/s"), ("a", 2.0, "m/s^2"), ("t", 3.0, "s")], "v", 11.0),
    ("kin_s", [("v0", 5.0, "m/s"), ("a", 2.0, "m/s^2"), ("t", 3.0, "s")], "s", 24.0),
    ("kin_v2", [("v0", 0.0, "m/s"), ("a", 2.0, "m/s^2"), ("s", 9.0, "m")], "v", 6.0),
    ("kinetic_energy", [("m", 2.0, "kg"), ("v", 3.0, "m/s")], "K", 9.0),
    ("work_Fs", [("F", 10.0, "N"), ("s", 4.0, "m")], "W", 40.0),
    ("ohm_single", [("U", 12.0, "V"), ("R", 4.0, "Ω")], "I", 3.0),
    ("electric_power", [("U", 12.0, "V"), ("I", 3.0, "A")], "P_e", 36.0),
]

# Scenario theo từng ca cho những luật "công thức chuyên biệt ngữ cảnh" nay được
# phạm vi hoá bằng `(problem-scenario (kind ...))` (chống bắn nhầm). Các định luật
# phổ quát (p=mv, J=F·dt, W=F·s, K=½mv², U=IR, P=UI, kinematics...) KHÔNG bị guard
# để giữ khả năng giải "chỉ cần đúng ký hiệu"; ca không có trong map dùng `generic`.
CASE_SCENARIOS: Dict[str, str] = {
    # Va chạm: công thức đóng phụ thuộc loại va chạm
    "inelastic": "inelastic-collision",
    "elastic_v1f": "elastic-collision",
    "elastic_v2f": "elastic-collision",
    # Ròng rọc Atwood: công thức riêng cho một máy cụ thể
    "atwood_a": "atwood",
    "atwood_t": "atwood",
    # Nút Kirchhoff: công thức 2 nhánh phụ thuộc topology
    "kirchhoff": "junction",
}

# Facts cho mạch song song (nhiều bước: R_eq -> I).
PARALLEL_FACTS = [
    '(circuit-element (kind source) (value-var "U"))',
    '(circuit-element (kind resistor) (name "R1") (value-var "R1") (connection parallel))',
    '(circuit-element (kind resistor) (name "R2") (value-var "R2") (connection parallel))',
]

# Facts cho bài ĐA VẬT (2 vật, kéo ngang không ma sát, mỗi vật một lực + khối lượng).
MULTI_FACTS = [
    '(multi-body)',
    '(surface (kind horizontal) (has-friction no))',
    '(body (name "b1") (mass-var "m1") (accel-var "a1") (weight-var "P1"))',
    '(body (name "b2") (mass-var "m2") (accel-var "a2") (weight-var "P2"))',
    '(applied-force (symbol "F1") (direction right))',
    '(applied-force (symbol "F2") (direction right))',
    '(force-on-body (force "F1") (body "b1"))',
    '(force-on-body (force "F2") (body "b2"))',
]

# Facts cho MẠNG N ĐIỆN TRỞ (tác giả cung cấp chuỗi tổng).
SERIES3_FACTS = [
    '(resistor-network (kind series) (name "net1") (sum "R1 + R2 + R3"))',
    '(circuit-element (kind source) (value-var "U"))',
]
PARALLEL3_FACTS = [
    '(resistor-network (kind parallel) (name "net1") (sum "1/R1 + 1/R2 + 1/R3"))',
    '(circuit-element (kind source) (value-var "U"))',
]

# Facts cho ĐA VẬT mở rộng (ma sát ngang / mặt nghiêng).
MULTI_FRICTION_FACTS = [
    '(multi-body)',
    '(surface (kind horizontal) (has-friction yes) (mu-var "mu"))',
    '(body (name "b1") (mass-var "m1") (accel-var "a1") (weight-var "P1") (normal-var "N1") (friction-var "f1"))',
    '(applied-force (symbol "F1") (direction right))',
    '(force-on-body (force "F1") (body "b1"))',
]
MULTI_INCLINE_FACTS = [
    '(multi-body)',
    '(surface (kind inclined) (has-friction no) (angle-var "alpha"))',
    '(body (name "b1") (mass-var "m1") (accel-var "a1") (weight-var "P1"))',
]
MULTI_INCLINE_FRICTION_FACTS = [
    '(multi-body)',
    '(surface (kind inclined) (has-friction yes) (angle-var "alpha") (mu-var "mu"))',
    '(body (name "b1") (mass-var "m1") (accel-var "a1") (weight-var "P1") (normal-var "N1") (friction-var "f1"))',
]

# Các ca cần `scenario`/`facts`/`subject` đặc biệt: (id, givens, target, expected, facts, scenario, subject)
_EXTRA: List[
    Tuple[
        str,
        Sequence[Tuple[str, float, str]],
        str,
        float,
        Optional[Sequence[str]],
        str,
        str,
    ]
] = [
    ("parallel_req", [("R1", 4.0, ""), ("R2", 2.0, "")], "R_eq", 4.0 / 3.0, PARALLEL_FACTS, "generic", "physics"),
    ("parallel_i", [("U", 12.0, ""), ("R1", 4.0, ""), ("R2", 2.0, "")], "I", 9.0, PARALLEL_FACTS, "generic", "physics"),
    ("mirror", [("f", 0.1, ""), ("do", 0.2, "")], "di", 0.2, None, "mirror", "physics"),
    ("math_linear_eq", [("a", 2.0, ""), ("b", 3.0, ""), ("c", 7.0, "")], "x", 2.0, None, "linear-equation", "math"),
    ("incline_friction", [("m", 2.0, "kg"), ("alpha", 30.0, "°"), ("mu", 0.2, ""), ("g", 9.8, "m/s^2")], "a", 3.20259, None, "inclined-plane", "physics"),
    ("direct_prop", [("k", 3.0, ""), ("x", 4.0, "")], "y", 12.0, None, "direct-proportion", "physics"),
    ("multi_body_a1", [("m1", 2.0, "kg"), ("m2", 3.0, "kg"), ("g", 10.0, "m/s^2"), ("F1", 10.0, "N"), ("F2", 18.0, "N")], "a1", 5.0, MULTI_FACTS, "generic", "physics"),
    ("series_three", [("R1", 2.0, ""), ("R2", 3.0, ""), ("R3", 5.0, ""), ("U", 20.0, "V")], "I", 2.0, SERIES3_FACTS, "generic", "physics"),
    ("parallel_three", [("R1", 2.0, ""), ("R2", 3.0, ""), ("R3", 6.0, ""), ("U", 12.0, "V")], "I", 12.0, PARALLEL3_FACTS, "generic", "physics"),
    ("multi_body_friction", [("m1", 2.0, "kg"), ("g", 10.0, "m/s^2"), ("mu", 0.2, ""), ("F1", 10.0, "N")], "a1", 3.0, MULTI_FRICTION_FACTS, "generic", "physics"),
    ("multi_body_incline", [("m1", 2.0, "kg"), ("g", 10.0, "m/s^2"), ("alpha", 30.0, "°")], "a1", 5.0, MULTI_INCLINE_FACTS, "generic", "physics"),
    ("multi_body_incline_friction", [("m1", 2.0, "kg"), ("g", 10.0, "m/s^2"), ("alpha", 30.0, "°"), ("mu", 0.2, "")], "a1", 3.26795, MULTI_INCLINE_FRICTION_FACTS, "generic", "physics"),
]


def make_problem(
    pid: str,
    givens: Sequence[Tuple[str, float, str]],
    target: str,
    expected: float,
    facts: Optional[Sequence[str]] = None,
    scenario: str = "generic",
    subject: str = "physics",
) -> ProblemData:
    """Tạo `ProblemData` tối giản từ một ca kiểm chứng."""
    return ProblemData(
        id=pid,
        title=pid,
        topic="test",
        difficulty="basic",
        statement=pid,
        givens=[GivenData(name=n, value=v, unit=u) for n, v, u in givens],
        target=target,
        unit="",
        answer=expected,
        subject=subject,
        scenario=scenario,
        facts=list(facts or []),
    )


def coverage_problems() -> List[ProblemData]:
    """Toàn bộ bài synthetic dùng cho golden test và đo độ phủ luật."""
    problems = [
        make_problem(
            pid, giv, tgt, ans, scenario=CASE_SCENARIOS.get(pid, "generic")
        )
        for pid, giv, tgt, ans in CASES
    ]
    for row in _EXTRA:
        problems.append(make_problem(*row))
    return problems
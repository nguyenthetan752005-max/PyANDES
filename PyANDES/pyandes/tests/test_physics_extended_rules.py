# -*- coding: utf-8 -*-
"""Kiểm thử vàng cho các chuyên đề Vật lý mở rộng.

Mỗi ca là một bài tối giản (givens -> target) kích hoạt đúng một luật CLIPS;
assert đáp số suy diễn khớp giá trị mong đợi. Bao phủ toàn bộ luật mới:
động lượng, chất lưu, tĩnh điện, từ học, sóng, quang học và phần chiều sâu
(mạch song song, Kirchhoff, chuyển động tròn, Hooke, hấp dẫn).
"""
from __future__ import annotations

import pytest

from pyandes.core.schemas import GivenData, ProblemData
from pyandes.engine.inference import ClipsInferenceEngine

CASES = [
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
]


def _problem(pid, givens, target, expected, facts=None, scenario="generic"):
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
        scenario=scenario,
        facts=list(facts or []),
    )


def _solve(problem):
    engine = ClipsInferenceEngine()
    return engine.solve(problem)


@pytest.mark.parametrize("pid,givens,target,expected", CASES, ids=[c[0] for c in CASES])
def test_extended_physics_rule(pid, givens, target, expected):
    graph = _solve(_problem(pid, givens, target, expected))
    assert graph.derived_answer is not None, f"{pid}: không suy diễn được đáp số"
    tol = max(1e-6, abs(expected) * 1e-3)
    assert abs(graph.derived_answer - expected) <= tol, (
        f"{pid}: derived={graph.derived_answer} expected={expected}"
    )


_PARALLEL_FACTS = [
    '(circuit-element (kind source) (value-var "U"))',
    '(circuit-element (kind resistor) (name "R1") (value-var "R1") (connection parallel))',
    '(circuit-element (kind resistor) (name "R2") (value-var "R2") (connection parallel))',
]


def test_parallel_equivalent_resistance():
    graph = _solve(_problem("parallel_req", [("R1", 4.0, ""), ("R2", 2.0, "")], "R_eq", 4.0 / 3.0, _PARALLEL_FACTS))
    assert graph.derived_answer is not None
    assert abs(graph.derived_answer - 4.0 / 3.0) <= 1e-6


def test_parallel_circuit_current():
    graph = _solve(_problem("parallel_i", [("U", 12.0, ""), ("R1", 4.0, ""), ("R2", 2.0, "")], "I", 9.0, _PARALLEL_FACTS))
    assert graph.derived_answer is not None
    assert abs(graph.derived_answer - 9.0) <= 1e-6


def test_mirror_equation():
    graph = _solve(_problem("mirror", [("f", 0.1, ""), ("do", 0.2, "")], "di", 0.2, scenario="mirror"))
    assert graph.derived_answer is not None
    assert abs(graph.derived_answer - 0.2) <= 1e-6
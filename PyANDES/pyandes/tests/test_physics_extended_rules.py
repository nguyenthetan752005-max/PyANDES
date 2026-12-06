# -*- coding: utf-8 -*-
"""Kiểm thử vàng cho các chuyên đề Vật lý mở rộng.

Mỗi ca là một bài tối giản (givens -> target) kích hoạt đúng một luật CLIPS;
assert đáp số suy diễn khớp giá trị mong đợi. Bao phủ toàn bộ luật mới:
động lượng, chất lưu, tĩnh điện, từ học, sóng, quang học.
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
]


@pytest.mark.parametrize("pid,givens,target,expected", CASES, ids=[c[0] for c in CASES])
def test_extended_physics_rule(pid, givens, target, expected):
    engine = ClipsInferenceEngine()
    problem = ProblemData(
        id=pid,
        title=pid,
        topic="test",
        difficulty="basic",
        statement=pid,
        givens=[GivenData(name=n, value=v, unit=u) for n, v, u in givens],
        target=target,
        unit="",
        answer=expected,
        scenario="generic",
        facts=[],
    )
    graph = engine.solve(problem)
    assert graph.derived_answer is not None, f"{pid}: không suy diễn được đáp số"
    tol = max(1e-6, abs(expected) * 1e-3)
    assert abs(graph.derived_answer - expected) <= tol, (
        f"{pid}: derived={graph.derived_answer} expected={expected}"
    )
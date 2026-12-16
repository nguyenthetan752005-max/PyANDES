# -*- coding: utf-8 -*-
"""Option B: đa vật có ma sát / mặt nghiêng (per-body id, tắt luật đơn vật)."""
from __future__ import annotations

from typing import Sequence, Tuple

from pyandes.engine.coverage_cases import (
    MULTI_FRICTION_FACTS,
    MULTI_INCLINE_FACTS,
    MULTI_INCLINE_FRICTION_FACTS,
    make_problem,
)
from pyandes.engine.inference import ClipsInferenceEngine


def _solve(
    pid: str,
    givens: Sequence[Tuple[str, float, str]],
    target: str,
    expected: float,
    facts,
):
    return ClipsInferenceEngine().solve(
        make_problem(pid, givens, target, expected, facts, "generic", "physics")
    )


def test_multi_body_horizontal_friction():
    graph = _solve(
        "multi_body_friction",
        [("m1", 2.0, "kg"), ("g", 10.0, "m/s^2"), ("mu", 0.2, ""), ("F1", 10.0, "N")],
        "a1",
        3.0,
        MULTI_FRICTION_FACTS,
    )
    ids = [e.id for e in graph.equations]
    assert "normal_y_b1" in ids
    assert "friction_x_b1" in ids
    assert "newton2_x_friction_b1" in ids
    assert "normal_y" not in ids and "newton2_x_friction" not in ids
    assert graph.derived_answer is not None
    assert abs(graph.derived_answer - 3.0) <= 1e-6


def test_multi_body_incline_frictionless():
    graph = _solve(
        "multi_body_incline",
        [("m1", 2.0, "kg"), ("g", 10.0, "m/s^2"), ("alpha", 30.0, "°")],
        "a1",
        5.0,
        MULTI_INCLINE_FACTS,
    )
    ids = [e.id for e in graph.equations]
    assert "newton2_incline_b1" in ids
    assert "newton2_incline" not in ids
    assert graph.derived_answer is not None
    assert abs(graph.derived_answer - 5.0) <= 1e-6


def test_multi_body_incline_with_friction():
    graph = _solve(
        "multi_body_incline_friction",
        [
            ("m1", 2.0, "kg"),
            ("g", 10.0, "m/s^2"),
            ("alpha", 30.0, "°"),
            ("mu", 0.2, ""),
        ],
        "a1",
        3.26795,
        MULTI_INCLINE_FRICTION_FACTS,
    )
    ids = [e.id for e in graph.equations]
    assert "normal_incline_b1" in ids
    assert "friction_incline_b1" in ids
    assert "newton2_incline_f_b1" in ids
    assert graph.derived_answer is not None
    assert abs(graph.derived_answer - 3.26795) <= 1e-3
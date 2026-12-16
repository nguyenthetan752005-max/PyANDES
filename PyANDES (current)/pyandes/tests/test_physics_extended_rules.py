# -*- coding: utf-8 -*-
"""Kiểm thử vàng cho các chuyên đề Vật lý/Toán mở rộng.

Mỗi ca là một bài tối giản (givens -> target) kích hoạt đúng một luật CLIPS;
assert đáp số suy diễn khớp giá trị mong đợi. Bộ ca dùng chung với
``engine/evaluation.py`` qua ``engine/coverage_cases.py`` để đo độ phủ luật.
"""
from __future__ import annotations

import pytest

from pyandes.engine.coverage_cases import (
    CASE_SCENARIOS,
    CASES,
    PARALLEL_FACTS,
    make_problem,
)
from pyandes.engine.inference import ClipsInferenceEngine


def _solve(problem):
    return ClipsInferenceEngine().solve(problem)


@pytest.mark.parametrize("pid,givens,target,expected", CASES, ids=[c[0] for c in CASES])
def test_extended_physics_rule(pid, givens, target, expected):
    graph = _solve(
        make_problem(
            pid, givens, target, expected, scenario=CASE_SCENARIOS.get(pid, "generic")
        )
    )
    assert graph.derived_answer is not None, f"{pid}: không suy diễn được đáp số"
    tol = max(1e-6, abs(expected) * 1e-3)
    assert abs(graph.derived_answer - expected) <= tol, (
        f"{pid}: derived={graph.derived_answer} expected={expected}"
    )


def test_parallel_equivalent_resistance():
    graph = _solve(
        make_problem("parallel_req", [("R1", 4.0, ""), ("R2", 2.0, "")], "R_eq", 4.0 / 3.0, PARALLEL_FACTS)
    )
    assert graph.derived_answer is not None
    assert abs(graph.derived_answer - 4.0 / 3.0) <= 1e-6


def test_parallel_circuit_current():
    graph = _solve(
        make_problem(
            "parallel_i",
            [("U", 12.0, ""), ("R1", 4.0, ""), ("R2", 2.0, "")],
            "I",
            9.0,
            PARALLEL_FACTS,
        )
    )
    assert graph.derived_answer is not None
    assert abs(graph.derived_answer - 9.0) <= 1e-6


def test_mirror_equation():
    graph = _solve(
        make_problem("mirror", [("f", 0.1, ""), ("do", 0.2, "")], "di", 0.2, scenario="mirror")
    )
    assert graph.derived_answer is not None
    assert abs(graph.derived_answer - 0.2) <= 1e-6


def test_math_linear_equation():
    graph = _solve(
        make_problem(
            "math_linear",
            [("a", 2.0, ""), ("b", 3.0, ""), ("c", 7.0, "")],
            "x",
            2.0,
            scenario="linear-equation",
            subject="math",
        )
    )
    assert graph.derived_answer is not None
    assert abs(graph.derived_answer - 2.0) <= 1e-6


def test_incline_with_friction():
    graph = _solve(
        make_problem(
            "incline_friction",
            [("m", 2.0, "kg"), ("alpha", 30.0, "°"), ("mu", 0.2, ""), ("g", 9.8, "m/s^2")],
            "a",
            3.20259,
            scenario="inclined-plane",
        )
    )
    assert graph.derived_answer is not None
    assert abs(graph.derived_answer - 3.20259) <= 1e-3


def test_general_direct_proportion():
    graph = _solve(
        make_problem(
            "direct_prop",
            [("k", 3.0, ""), ("x", 4.0, "")],
            "y",
            12.0,
            scenario="direct-proportion",
        )
    )
    assert graph.derived_answer is not None
    assert abs(graph.derived_answer - 12.0) <= 1e-6
# -*- coding: utf-8 -*-
"""Option A: mạng N điện trở (nối tiếp/song song) dùng fact `resistor-network`."""
from __future__ import annotations

from pyandes.engine.coverage_cases import (
    PARALLEL3_FACTS,
    SERIES3_FACTS,
    make_problem,
)
from pyandes.engine.inference import ClipsInferenceEngine
from pyandes.storage.problem_repo import ProblemRepository


def _solve(pid, givens, target, expected, facts):
    return ClipsInferenceEngine().solve(
        make_problem(pid, givens, target, expected, facts, "generic", "physics")
    )


def test_series_three_resistors():
    graph = _solve(
        "series_three",
        [("R1", 2.0, ""), ("R2", 3.0, ""), ("R3", 5.0, ""), ("U", 20.0, "V")],
        "I",
        2.0,
        SERIES3_FACTS,
    )
    ids = [e.id for e in graph.equations]
    assert "req_series_net1" in ids and "req_current_net1" in ids
    assert graph.derived_answer is not None
    assert abs(graph.derived_answer - 2.0) <= 1e-6


def test_parallel_three_resistors():
    graph = _solve(
        "parallel_three",
        [("R1", 2.0, ""), ("R2", 3.0, ""), ("R3", 6.0, ""), ("U", 12.0, "V")],
        "I",
        12.0,
        PARALLEL3_FACTS,
    )
    ids = [e.id for e in graph.equations]
    assert "req_parallel_net1" in ids and "req_current_net1" in ids
    assert graph.derived_answer is not None
    assert abs(graph.derived_answer - 12.0) <= 1e-6


def test_two_resistor_legacy_rules_unchanged():
    problem = ProblemRepository().get("circuit_series")
    assert problem is not None
    graph = ClipsInferenceEngine().solve(problem)
    exprs = " ".join(e.expr for e in graph.equations)
    assert "R_eq = R1 + R2" in exprs
    assert graph.derived_answer is not None
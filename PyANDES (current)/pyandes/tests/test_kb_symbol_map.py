# -*- coding: utf-8 -*-
"""Kiểm thử `symbol_map`: bài dùng ký hiệu riêng vẫn kích hoạt luật canonical,
và SolutionGraph hiển thị lại đúng ký hiệu của đề. Map rỗng = hành vi cũ."""
from __future__ import annotations

from pyandes.core.schemas import GivenData, ProblemData
from pyandes.engine.inference import ClipsInferenceEngine
from pyandes.storage.problem_repo import ProblemRepository


def _alias_problem() -> ProblemData:
    return ProblemData(
        id="alias_newton",
        title="Alias",
        topic="Mechanics",
        difficulty="Basic",
        statement="F_net = m * a_net",
        givens=[GivenData("F_net", 10.0, "N"), GivenData("m", 2.0, "kg")],
        target="a_net",
        unit="m/s^2",
        answer=5.0,
        subject="physics",
        scenario="horizontal-pull",
        symbol_map={"F": "F_net", "a": "a_net"},
    )


def test_symbol_map_aliases_to_canonical_and_displays_back():
    graph = ClipsInferenceEngine().solve(_alias_problem())
    assert "newton2_x" in [e.id for e in graph.equations]
    assert graph.derived_answer is not None
    assert abs(graph.derived_answer - 5.0) <= 1e-6
    exprs = " ".join(e.expr for e in graph.equations)
    assert "F_net" in exprs and "a_net" in exprs


def test_symbol_map_roundtrip():
    prob = _alias_problem()
    clone = ProblemData.from_dict(prob.to_dict())
    assert clone.symbol_map == {"F": "F_net", "a": "a_net"}


def test_empty_symbol_map_keeps_default_behavior():
    problem = ProblemRepository().get("fma")
    assert problem is not None
    assert problem.symbol_map == {}
    graph = ClipsInferenceEngine().solve(problem)
    assert graph.derived_answer is not None
    assert abs(graph.derived_answer - 5.0) <= 1e-6
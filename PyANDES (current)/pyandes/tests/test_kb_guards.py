# -*- coding: utf-8 -*-
"""Chống "bắn nhầm" luật: các công thức chuyên biệt ngữ cảnh chỉ kích hoạt khi
bài khai báo đúng `scenario`; định luật phổ quát vẫn giải theo ký hiệu."""
from __future__ import annotations

from typing import Optional, Sequence, Tuple

from pyandes.core.schemas import GivenData, ProblemData
from pyandes.engine.inference import ClipsInferenceEngine
from pyandes.storage.problem_repo import ProblemRepository


def _problem(
    pid: str,
    givens: Sequence[Tuple[str, float, str]],
    target: str,
    scenario: Optional[str] = None,
) -> ProblemData:
    return ProblemData(
        id=pid,
        title=pid,
        topic="test",
        difficulty="basic",
        statement=pid,
        givens=[GivenData(name=n, value=v, unit=u) for n, v, u in givens],
        target=target,
        unit="",
        answer=0.0,
        subject="physics",
        scenario=scenario,
        facts=[],
    )


def _solve(problem: ProblemData):
    return ClipsInferenceEngine().solve(problem)


def test_atwood_does_not_fire_without_atwood_scenario():
    graph = _solve(_problem("not_atwood", [("m1", 1.0, ""), ("m2", 2.0, ""), ("g", 9.8, "")], "a"))
    ids = [e.id for e in graph.equations]
    rules = [t.rule for t in graph.trace]
    assert "atwood_a" not in ids
    assert "r-atwood-acceleration" not in rules


def test_atwood_fires_with_atwood_scenario():
    graph = _solve(
        _problem(
            "atwood_ok",
            [("m1", 3.0, ""), ("m2", 1.0, ""), ("g", 9.8, "")],
            "a",
            scenario="atwood",
        )
    )
    assert "atwood_a" in [e.id for e in graph.equations]
    assert graph.derived_answer is not None
    assert abs(graph.derived_answer - 4.9) <= 1e-3


def test_inelastic_does_not_fire_without_collision_scenario():
    graph = _solve(
        _problem(
            "not_inelastic",
            [("m1", 2.0, ""), ("v1", 3.0, ""), ("m2", 4.0, ""), ("v2", 0.0, "")],
            "vf",
        )
    )
    assert "inelastic_vf" not in [e.id for e in graph.equations]


def test_inelastic_fires_with_collision_scenario():
    graph = _solve(
        _problem(
            "inelastic_ok",
            [("m1", 2.0, ""), ("v1", 3.0, ""), ("m2", 4.0, ""), ("v2", 0.0, "")],
            "vf",
            scenario="inelastic-collision",
        )
    )
    assert "inelastic_vf" in [e.id for e in graph.equations]
    assert graph.derived_answer is not None
    assert abs(graph.derived_answer - 1.0) <= 1e-6


def test_junction_requires_junction_scenario():
    generic = _solve(_problem("not_junction", [("I1", 2.0, ""), ("I2", 3.0, "")], "I"))
    assert "junction" not in [e.id for e in generic.equations]
    guarded = _solve(
        _problem("junction_ok", [("I1", 2.0, ""), ("I2", 3.0, "")], "I", scenario="junction")
    )
    assert "junction" in [e.id for e in guarded.equations]
    assert abs(guarded.derived_answer - 5.0) <= 1e-6


def test_sample_energy_drop_still_solves():
    problem = ProblemRepository().get("energy_drop")
    assert problem is not None
    graph = _solve(problem)
    assert graph.derived_answer is not None
    assert abs(graph.derived_answer - 9.9) <= 0.1
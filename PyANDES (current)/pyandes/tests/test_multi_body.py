# -*- coding: utf-8 -*-
"""Kiểm thử H3: hỗ trợ nhiều vật (per-body id) mà không đổi hành vi đơn vật."""
from __future__ import annotations

from pyandes.engine.coverage_cases import MULTI_FACTS, make_problem
from pyandes.engine.inference import ClipsInferenceEngine


def _multi_graph():
    return ClipsInferenceEngine().solve(
        make_problem(
            "multi_body_a1",
            [
                ("m1", 2.0, "kg"),
                ("m2", 3.0, "kg"),
                ("g", 10.0, "m/s^2"),
                ("F1", 10.0, "N"),
                ("F2", 18.0, "N"),
            ],
            "a1",
            5.0,
            MULTI_FACTS,
            "generic",
            "physics",
        )
    )


def test_multi_body_generates_per_body_ids():
    graph = _multi_graph()
    ids = [e.id for e in graph.equations]
    # Mỗi vật có id riêng cho trọng lực; Newton II chỉ cho vật đúng mục tiêu.
    assert "weight_b1" in ids and "weight_b2" in ids
    assert "newton2_x_b1" in ids
    # Id đơn-vật cũ KHÔNG được xuất hiện khi đa vật đang bật.
    assert "weight" not in ids and "newton2_x" not in ids
    assert graph.derived_answer is not None
    assert abs(graph.derived_answer - 5.0) <= 1e-6


def test_multi_body_weights_match_each_mass():
    graph = _multi_graph()
    by_id = {e.id: e for e in graph.equations}
    # P1 = m1*g = 20, P2 = m2*g = 30
    assert by_id["weight_b1"].expr.replace(" ", "") == "P1=m1*g"
    assert by_id["weight_b2"].expr.replace(" ", "") == "P2=m2*g"


def test_single_body_still_uses_legacy_ids():
    graph = ClipsInferenceEngine().solve(
        make_problem(
            "single_like",
            [("F", 10.0, "N"), ("m", 2.0, "kg")],
            "a",
            5.0,
            None,
            "horizontal-pull",
            "physics",
        )
    )
    ids = [e.id for e in graph.equations]
    assert "newton2_x" in ids
    assert abs(graph.derived_answer - 5.0) <= 1e-6
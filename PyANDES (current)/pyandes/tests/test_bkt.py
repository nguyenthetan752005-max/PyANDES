# -*- coding: utf-8 -*-
"""Kiểm thử mô hình Bayesian Knowledge Tracing (BKT) và StudentModel."""
from __future__ import annotations

from pyandes.tutor.bkt import BKTParams, BayesianKnowledgeTracing, StudentModel


def test_prior_and_monotonic_updates():
    bkt = BayesianKnowledgeTracing()
    p0 = bkt.mastery("vectors")
    assert abs(p0 - bkt.params.p_known) < 1e-9

    p1 = bkt.observe("vectors", True)
    assert p1 > p0

    p2 = bkt.observe("vectors", False)
    assert p2 < p1


def test_repeated_observations_converge():
    good = BayesianKnowledgeTracing()
    for _ in range(8):
        good.observe("eq", True)
    assert good.mastery("eq") > 0.9

    bad = BayesianKnowledgeTracing()
    for _ in range(8):
        bad.observe("eq", False)
    assert bad.mastery("eq") < 0.3


def test_observe_hint_lowers_mastery_but_stays_in_range():
    bkt = BayesianKnowledgeTracing()
    bkt.observe("ans", True)
    before = bkt.mastery("ans")
    after = bkt.observe_hint("ans")
    assert 0.0 <= after < before


def test_params_validation_rejects_out_of_range():
    for bad in (0.0, 1.0, -0.1, 1.5):
        try:
            BKTParams(p_known=bad)
        except ValueError:
            continue
        raise AssertionError(f"BKTParams phải từ chối p_known={bad}")


def test_student_model_api_is_backward_compatible():
    model = StudentModel()
    model.record("skill", True)
    model.record_hint("skill")
    snap = model.snapshot()
    assert "skill" in snap
    assert 0.0 <= snap["skill"] <= 1.0
    assert model.mastery("skill") == snap["skill"]

    model.reset()
    assert model.snapshot() == {}
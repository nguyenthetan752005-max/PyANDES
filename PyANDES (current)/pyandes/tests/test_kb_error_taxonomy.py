# -*- coding: utf-8 -*-
"""Kiểm thử mở rộng taxonomy chẩn đoán lỗi: luật lỗi 'sai dấu' có needle rõ ràng.

Chỉ dùng needle KHÔNG nhập nhằng với phương trình đúng (dạng +/-, tránh khớp
tiền tố) để không gây dương tính giả với bộ khớp chuỗi hiện tại.
"""
from __future__ import annotations

from typing import Sequence, Tuple

from pyandes.core.schemas import GivenData, ProblemData
from pyandes.engine.inference import ClipsInferenceEngine


def _solve(
    pid: str,
    givens: Sequence[Tuple[str, float, str]],
    target: str,
    scenario: str,
) -> object:
    problem = ProblemData(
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
    return ClipsInferenceEngine().solve(problem)


def test_incline_friction_sign_error_rule_fires():
    graph = _solve(
        "inc_fric",
        [("m", 2.0, "kg"), ("alpha", 30.0, "°"), ("mu", 0.2, ""), ("g", 9.8, "m/s^2")],
        "a",
        "inclined-plane",
    )
    errors = {er.id: er for er in graph.error_rules}
    assert "err_incline_friction_sign" in errors
    # needle chỉ khớp phương trình SAI (dấu +), không khớp phương trình đúng (dấu -).
    assert errors["err_incline_friction_sign"].needle == "P*sin(alpha)+f_ms"


def test_junction_subtract_error_rule_fires():
    graph = _solve("junction_err", [("I1", 2.0, ""), ("I2", 3.0, "")], "I", "junction")
    errors = {er.id: er for er in graph.error_rules}
    assert "err_junction_subtract" in errors
    assert errors["err_junction_subtract"].needle == "I1-I2"


def test_error_needles_do_not_match_correct_equations():
    from pyandes.core.schemas import norm_equation

    # Phương trình ĐÚNG không được chứa needle của lỗi tương ứng.
    assert "p*sin(alpha)+f_ms" not in norm_equation("m*a = P*sin(alpha) - f_ms")
    assert "i1-i2" not in norm_equation("I = I1 + I2")


def test_structural_matcher_avoids_prefix_false_positives():
    from pyandes.engine.error_matching import pattern_matches

    # Sai dấu: khớp phương trình SAI, không khớp phương trình ĐÚNG.
    assert pattern_matches("m*a = P*sin(alpha) + f_ms", "P*sin(alpha)+f_ms") is True
    assert pattern_matches("m*a = P*sin(alpha) - f_ms", "P*sin(alpha)+f_ms") is False
    assert pattern_matches("I = I1 - I2", "I1-I2") is True
    assert pattern_matches("I = I1 + I2", "I1-I2") is False
    # Chống khớp tiền tố: N=P*cos KHÔNG khớp needle N-P; P=m*g KHÔNG khớp P-m.
    assert pattern_matches("N = P*cos(alpha)", "N-P") is False
    assert pattern_matches("N = P", "N-P") is True
    assert pattern_matches("P = m*g", "P-m") is False
    assert pattern_matches("P = m", "P-m") is True


def test_new_error_rules_present_on_incline_and_gravity():
    graph = _solve(
        "inc_err2",
        [("m", 2.0, "kg"), ("alpha", 30.0, "°"), ("mu", 0.2, ""), ("g", 9.8, "m/s^2")],
        "a",
        "inclined-plane",
    )
    ids = {er.id for er in graph.error_rules}
    assert "err_normal_incline_equals_weight" in ids
    assert "err_mass_as_weight" in ids
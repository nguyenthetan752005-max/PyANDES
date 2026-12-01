# -*- coding: utf-8 -*-
"""Kiểm thử module Đơn vị đo & Thứ nguyên Vật lý (`pyandes/core/units.py`)."""
from __future__ import annotations

import pytest

from pyandes.core.i18n import i18n
from pyandes.core.schemas import EquationEntry, VectorEntry, WorkspaceSnapshot
from pyandes.core.units import (
    DIM_ACCEL,
    parse_quantity_answer,
    parse_unit,
)
from pyandes.engine.algebra import check_student_equation
from pyandes.storage.problem_repo import ProblemRepository
from pyandes.tutor.expert_service import ExpertTutorService


def test_unit_parsing_and_conversions():
    # N/kg có cùng thứ nguyên gia tốc m/s²
    n_per_kg = parse_unit("N/kg")
    assert n_per_kg is not None
    assert n_per_kg.dim == DIM_ACCEL

    # Quy đổi đơn vị tự động sang đơn vị đề bài
    r1 = parse_quantity_answer("500 cm/s^2", "m/s²")
    assert r1.ok and r1.converted and r1.value_in_expected_unit == pytest.approx(5.0)

    r2 = parse_quantity_answer("18 km/h", "m/s")
    assert r2.ok and r2.converted and r2.value_in_expected_unit == pytest.approx(5.0)

    r3 = parse_quantity_answer("0.2 km", "m")
    assert r3.ok and r3.converted and r3.value_in_expected_unit == pytest.approx(200.0)

    r4 = parse_quantity_answer("0.5 kN", "N")
    assert r4.ok and r4.converted and r4.value_in_expected_unit == pytest.approx(500.0)

    # Nhập số trần không kèm đơn vị -> dùng đơn vị mặc định của đề bài
    r5 = parse_quantity_answer("5", "m/s²")
    assert r5.ok and not r5.converted and r5.value_in_expected_unit == pytest.approx(5.0)


def test_unit_mismatch_and_unknown_unit():
    bad_vel = parse_quantity_answer("5 m/s", "m/s²")
    assert not bad_vel.ok and bad_vel.error_kind == "unit_mismatch"

    bad_force = parse_quantity_answer("5 N", "m/s²")
    assert not bad_force.ok and bad_force.error_kind == "unit_mismatch"

    unknown = parse_quantity_answer("5 xyz", "m/s²")
    assert not unknown.ok and unknown.error_kind == "unknown_unit"


def test_equation_dimensional_analysis_in_algebra():
    canon = ["F = m * a"]
    givens = {"m": 2.0, "F": 10.0}
    units = {"m": "kg", "F": "N"}

    # Cộng kg với m/s² -> bắt lỗi dim_add
    r_add = check_student_equation("F = m + a", canon, givens, "a", units, "m/s²")
    assert not r_add.valid and r_add.error_kind == "dim_add"

    # Hai vế lệch thứ nguyên: a (m/s²) = F * m (kg²·m/s²) -> bắt lỗi dim_eq
    r_eq = check_student_equation("a = F * m", canon, givens, "a", units, "m/s²")
    assert not r_eq.valid and r_eq.error_kind == "dim_eq"

    # Đối số sin có thứ nguyên kg -> bắt lỗi dim_trig
    r_trig = check_student_equation("a = sin(m)", canon, givens, "a", units, "m/s²")
    assert not r_trig.valid and r_trig.error_kind == "dim_trig"

    # Phương trình hợp lệ vẫn vượt qua bình thường
    r_ok = check_student_equation("a = F / m", canon, givens, "a", units, "m/s²")
    assert r_ok.valid


def test_expert_tutor_end_to_end_units_and_dimensions():
    repo = ProblemRepository()
    tutor = ExpertTutorService(repo)

    # 1) Bài fma: nhập đáp số 500 cm/s^2 -> tự quy đổi thành 5 m/s² và chấm 100%!
    tutor.open_problem("fma")
    snap_cm = WorkspaceSnapshot(
        vectors=[VectorEntry("v1", "F", 100.0, 0.0)],
        equations=[EquationEntry("eq_1", 1, "F = m * a")],
        answer_text="500 cm/s^2",
    )
    resp_cm = tutor.check_workspace(snap_cm)
    assert resp_cm.solved and resp_cm.score_percent == 100
    assert any("500" in m.text and "5" in m.text for m in resp_cm.messages)

    # 2) Bài fma: nhập đúng số 5 nhưng sai đơn vị '5 m/s' -> từ chối và báo lỗi đơn vị!
    snap_bad_u = WorkspaceSnapshot(
        vectors=[VectorEntry("v1", "F", 100.0, 0.0)],
        equations=[EquationEntry("eq_1", 1, "F = m * a")],
        answer_text="5 m/s",
    )
    resp_bad_u = tutor.check_workspace(snap_bad_u)
    assert not resp_bad_u.solved and resp_bad_u.failed_step == "answer"

    # 3) Bài newton_friction (không có buggy rule cho F = m + a): tự bắt lỗi thứ nguyên cả EN & VI!
    tutor.open_problem("newton_friction")
    snap_dim = WorkspaceSnapshot(
        vectors=[VectorEntry("v1", "F", 100.0, 0.0)],
        equations=[EquationEntry("eq_1", 1, "F = m + a")],
        answer_text="",
    )
    i18n.set_language("vi")
    resp_vi = tutor.check_workspace(snap_dim)
    assert not resp_vi.solved
    assert any("thứ nguyên" in m.text.lower() for m in resp_vi.messages)

    i18n.set_language("en")
    resp_en = tutor.check_workspace(snap_dim)
    assert not resp_en.solved
    assert any("dimensional mismatch" in m.text.lower() for m in resp_en.messages)
    i18n.set_language("vi")


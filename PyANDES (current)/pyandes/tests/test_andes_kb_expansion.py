# -*- coding: utf-8 -*-
"""Kiểm thử nâng cấp KB chuẩn Andes gốc:
1. Thứ nguyên SI 5 chiều [M, L, T, I, N] (Cơ học + Điện học + Hóa học).
2. Cơ học tổng quát không phụ thuộc tên biến/kịch bản cứng (variable-agnostic).
3. Chuyên đề mới: Mạch điện (circuits.clp) & Công–Năng lượng (work_energy.clp) + Động học đầy đủ.
4. Luật chẩn đoán lỗi sai ở tầng KB (error_rules.clp — ánh xạ KB/errors.cl).
"""
from __future__ import annotations

import pytest

from pyandes.core.i18n import i18n
from pyandes.core.schemas import (
    EquationEntry,
    GivenData,
    ProblemData,
    WorkspaceSnapshot,
)
from pyandes.core.units import parse_quantity_answer
from pyandes.engine.algebra import check_student_equation
from pyandes.engine.inference import ClipsInferenceEngine
from pyandes.storage.problem_repo import ProblemRepository
from pyandes.tutor.expert_service import ExpertTutorService


def test_5d_si_units_electricity_and_chemistry_conversions_and_dimensions():
    """Thứ nguyên SI 5 chiều [M, L, T, I, N]: quy đổi Điện & Hóa và chặn lỗi cộng/bằng khác thứ nguyên."""
    # Quy đổi đơn vị Điện học ([I])
    r_ma = parse_quantity_answer("2000 mA", "A")
    assert r_ma.ok and r_ma.converted and r_ma.value_in_expected_unit == pytest.approx(2.0)

    r_kohm = parse_quantity_answer("1.5 kΩ", "Ω")
    assert r_kohm.ok and r_kohm.converted and r_kohm.value_in_expected_unit == pytest.approx(1500.0)

    r_bad_e = parse_quantity_answer("2 V", "A")
    assert not r_bad_e.ok and r_bad_e.error_kind == "unit_mismatch"

    # Quy đổi đơn vị Hóa học ([N] và thể tích)
    r_ml = parse_quantity_answer("500 mL", "L")
    assert r_ml.ok and r_ml.converted and r_ml.value_in_expected_unit == pytest.approx(0.5)

    r_mmol = parse_quantity_answer("400 mmol", "mol")
    assert r_mmol.ok and r_mmol.converted and r_mmol.value_in_expected_unit == pytest.approx(0.4)

    # Kiểm tra thứ nguyên AST phương trình Điện học: U = I + R phải báo dim_add
    chk_e = check_student_equation(
        "U = I + R",
        ["U = I * R"],
        {"U": 12.0, "R": 6.0},
        "I",
        angle_units={"U": "V", "R": "Ω"},
        target_unit="A",
        check_dimensions=True,
        subject="physics",
    )
    assert not chk_e.valid and chk_e.error_kind == "dim_add"

    # Kiểm tra thứ nguyên AST phương trình Hóa học: C = m + V báo dim_add, n = m * M báo dim_eq
    chk_c1 = check_student_equation(
        "C = m + V",
        ["n = m / M", "C = n / V"],
        {"m": 11.7, "M": 58.5, "V": 0.5},
        "C",
        angle_units={"m": "g", "M": "g/mol", "V": "L"},
        target_unit="mol/L",
        check_dimensions=True,
        subject="chemistry",
    )
    assert not chk_c1.valid and chk_c1.error_kind == "dim_add"

    chk_c2 = check_student_equation(
        "n = m * M",
        ["n = m / M", "C = n / V"],
        {"m": 11.7, "M": 58.5, "V": 0.5},
        "C",
        angle_units={"m": "g", "M": "g/mol", "V": "L"},
        target_unit="mol/L",
        check_dimensions=True,
        subject="chemistry",
    )
    assert not chk_c2.valid and chk_c2.error_kind == "dim_eq"


def test_mechanics_kb_is_variable_agnostic_without_hardcoded_scenario():
    """Cơ học tổng quát: đổi toàn bộ tên biến (M1, F_pull, a_x, f_k, N_s, P_w, g0, mu_k) vẫn suy diễn chuẩn."""
    custom_prob = ProblemData(
        id="custom_symbols_dynamics",
        subject="physics",
        scenario="custom-free-body",
        facts=[
            '(body (name "crate") (mass-var "M1") (accel-var "a_x"))',
            '(gravity-field (symbol "g0") (weight-var "P_w"))',
            '(surface (kind horizontal) (has-friction yes) (mu-var "mu_k") (normal-var "N_s") (friction-var "f_k"))',
            '(applied-force (symbol "F_pull") (direction right))',
        ],
        title="Custom Symbol Dynamics",
        topic="Dynamics",
        difficulty="Intermediate",
        statement="Pull crate M1 = 4 kg with F_pull = 28 N, mu_k = 0.2, g0 = 10 m/s^2.",
        givens=[
            GivenData("M1", 4.0, "kg"),
            GivenData("F_pull", 28.0, "N"),
            GivenData("mu_k", 0.2, ""),
            GivenData("g0", 10.0, "m/s^2"),
        ],
        target="a_x",
        unit="m/s^2",
        answer=5.0,
    )
    graph = ClipsInferenceEngine().solve(custom_prob)
    assert graph.has_inferred_solution
    # P_w = 40 N, f_k = 8 N, a_x = (28 - 8) / 4 = 5.0 m/s^2
    assert graph.derived_answer == pytest.approx(5.0, abs=1e-4)
    eqs = graph.equation_expressions()
    assert any("F_pull - f_k = M1 * a_x" in e for e in eqs)
    # Luật chẩn đoán lỗi KB cũng tự động gắn đúng tên biến tùy biến F_pull+f_k!
    assert any(er.needle == "F_pull+f_k" for er in graph.error_rules)


def test_circuits_work_energy_and_kinematics_kb_end_to_end():
    """Chuyên đề mới circuits.clp & work_energy.clp + động học mở rộng chạy 100% không hardcode pattern."""
    repo = ProblemRepository()
    tutor = ExpertTutorService(repo)

    # 1) Mạch điện nối tiếp (circuit_series.json) + quy đổi 2000 mA -> 2 A
    tutor.open_problem("circuit_series")
    assert tutor.solution_graph().derived_answer == pytest.approx(2.0, abs=1e-4)
    assert tutor.inspect_equation("R_eq = R1 + R2").valid is True
    assert tutor.inspect_equation("U = I * R_eq").valid is True
    assert tutor.inspect_equation("I = U / (R1 + R2)").valid is True
    res_c = tutor.check_workspace(
        WorkspaceSnapshot(
            equations=[EquationEntry("e1", 1, "I = U / (R1 + R2)")],
            answer_text="2000 mA",
        )
    )
    assert res_c.solved is True and res_c.score_percent == 100

    # 2) Bảo toàn cơ năng (energy_drop.json): v = sqrt(2*g*h) ≈ 9.9 m/s
    tutor.open_problem("energy_drop")
    assert tutor.solution_graph().derived_answer == pytest.approx(9.8995, abs=1e-3)
    assert tutor.inspect_equation("0.5 * m * v^2 = m * g * h").valid is True
    assert tutor.inspect_equation("v = sqrt(2 * g * h)").valid is True
    res_e = tutor.check_workspace(
        WorkspaceSnapshot(
            equations=[EquationEntry("e1", 1, "0.5 * m * v^2 = m * g * h")],
            answer_text="9.9 m/s",
        )
    )
    assert res_e.solved is True and res_e.score_percent == 100

    # 3) Động học đầy đủ: s = v0*t + 0.5*a*t^2
    kin_prob = ProblemData(
        id="kin_s_demo",
        subject="physics",
        title="Kinematics Displacement",
        topic="Kinematics",
        difficulty="Basic",
        statement="Find s from v0=2, a=3, t=4.",
        givens=[GivenData("v0", 2.0, "m/s"), GivenData("a", 3.0, "m/s^2"), GivenData("t", 4.0, "s")],
        target="s",
        unit="m",
        answer=32.0,
    )
    kin_graph = ClipsInferenceEngine().solve(kin_prob)
    assert kin_graph.has_inferred_solution
    assert kin_graph.derived_answer == pytest.approx(32.0, abs=1e-4)


def test_kb_declarative_error_diagnosis_rules_fire_without_json_buggy_rules():
    """Luật lỗi ở tầng KB (`error_rules.clp`) tự phát hiện sai lầm kinh điển dù JSON có `buggy_rules = []`."""
    i18n.set_language("vi")
    repo = ProblemRepository()
    tutor = ExpertTutorService(repo)

    # 1) Mạch nối tiếp: nhập công thức song song 1/R1 + 1/R2 -> KB bắt đúng lỗi ghép điện trở
    tutor.open_problem("circuit_series")
    assert tutor.current_problem().buggy_rules == []
    res_p = tutor.check_workspace(
        WorkspaceSnapshot(
            equations=[EquationEntry("e1", 1, "1/R_eq = 1/R1 + 1/R2")],
            answer_text="",
        )
    )
    assert res_p.solved is False
    assert res_p.buggy_key == "err_series_parallel_mix"
    assert any("nối tiếp" in m.text.lower() for m in res_p.messages)

    # 2) Kéo ngang có ma sát (newton_friction): nhập F + f_ms = m * a -> KB bắt lỗi ngược chiều ma sát
    tutor.open_problem("newton_friction")
    res_f = tutor.check_workspace(
        WorkspaceSnapshot(
            equations=[EquationEntry("e1", 1, "F + f_ms = m * a")],
            answer_text="",
        )
    )
    assert res_f.solved is False
    assert res_f.buggy_key == "err_friction_plus"
    assert any("ma sát" in m.text.lower() for m in res_f.messages)


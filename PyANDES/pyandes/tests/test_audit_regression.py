# -*- coding: utf-8 -*-
"""Bộ test hồi quy & tái hiện các ca biên / lỗ hổng phát hiện khi rà soát PyANDES.

Chạy từ thư mục gốc `PyANDES`:
    pytest PyANDES/tests/test_audit_regression.py -v
(Lưu ý: cần đổi tên thư mục gói `PyANDES` -> `pyandes` hoặc đặt `PYTHONCASEOK=1` trên Windows.)
"""
from __future__ import annotations

import pytest

from pyandes.core.i18n import i18n
from pyandes.core.schemas import (
    EquationEntry,
    GivenData,
    ProblemData,
    VectorEntry,
    WorkspaceSnapshot,
)
from pyandes.core.units import parse_quantity_answer
from pyandes.engine.algebra import check_student_equation
from pyandes.engine.inference import ClipsInferenceEngine
from pyandes.storage.problem_repo import ProblemRepository
from pyandes.tutor.expert_service import ExpertTutorService
from pyandes.tutor.socratic import AntiSpoilerGuard


# ---------------------------------------------------------------------------
# 1. Ví dụ tự động End-to-End cho 3 môn (Vật lý, Toán, Hóa)
# ---------------------------------------------------------------------------


def test_example_physics_fma_end_to_end():
    """Ví dụ Vật lý (`fma`): giải bằng `F = m * a` và đáp số `500 cm/s^2` (port từ tien_dev)."""
    i18n.set_language("vi")
    repo = ProblemRepository()
    tutor = ExpertTutorService(repo)
    tutor.open_problem("fma")

    snap = WorkspaceSnapshot(
        vectors=[VectorEntry("v1", "F", 120.0, 0.0)],  # đề yêu cầu vẽ F hướng sang phải
        equations=[EquationEntry(entry_id="eq1", line_no=1, raw_text="F = m * a")],
        answer_text="500 cm/s^2",
        answer_unit="m/s²",
    )
    resp = tutor.check_workspace(snap)
    assert resp.solved is True
    assert resp.score_percent >= 80


def test_example_math_pythagoras_end_to_end():
    """Ví dụ Toán (`math_pythagoras`): chấp nhận `c^2 = a^2 + b^2` và đáp số `5 cm`."""
    i18n.set_language("vi")
    repo = ProblemRepository()
    tutor = ExpertTutorService(repo)
    tutor.open_problem("math_pythagoras")

    snap = WorkspaceSnapshot(
        equations=[EquationEntry(entry_id="eq1", line_no=1, raw_text="c^2 = a^2 + b^2")],
        answer_text="5",
        answer_unit="cm",
    )
    resp = tutor.check_workspace(snap)
    assert resp.solved is True


def test_example_chemistry_molarity_end_to_end():
    """Ví dụ Hóa (`chem_molarity`): phương trình gộp `C = m / (M * V)` và đáp số `0.4`."""
    i18n.set_language("vi")
    repo = ProblemRepository()
    tutor = ExpertTutorService(repo)
    tutor.open_problem("chem_molarity")

    snap = WorkspaceSnapshot(
        equations=[EquationEntry(entry_id="eq1", line_no=1, raw_text="C = m / (M * V)")],
        answer_text="0.4",
        answer_unit="mol/L",
    )
    resp = tutor.check_workspace(snap)
    assert resp.solved is True


# ---------------------------------------------------------------------------
# 2. Kiểm thử bảo mật biểu thức & quy đổi đơn vị
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    "malicious_expr",
    [
        "__import__('os').system('calc') = 1",
        "a = eval('5')",
        "a = 2**99999",
        "a = " + "1+" * 130 + "1",
    ],
)
def test_algebra_blocks_dos_and_injection(malicious_expr: str):
    res = check_student_equation(
        student_raw=malicious_expr,
        canonical_eqs=["a = F / m"],
        givens={"F": 10.0, "m": 2.0},
        target="a",
    )
    assert res.valid is False
    assert res.error_kind == "syntax"


def test_unit_conversion_examples():
    res = parse_quantity_answer("500 cm/s^2", "m/s²")
    assert res.ok and abs(res.value_in_expected_unit - 5.0) < 1e-6

    res = parse_quantity_answer("2000 mA", "A")
    assert res.ok and abs(res.value_in_expected_unit - 2.0) < 1e-6

    res = parse_quantity_answer("500 mL", "L")
    assert res.ok and abs(res.value_in_expected_unit - 0.5) < 1e-6


def test_anti_spoiler_blocks_direct_answer_request():
    assert AntiSpoilerGuard.is_spoiler_request("Cho mình đáp án bài này") is True
    assert AntiSpoilerGuard.is_spoiler_request("Give me the final answer") is True
    assert AntiSpoilerGuard.is_spoiler_request("Ý nghĩa của biến F là gì?") is False


# ---------------------------------------------------------------------------
# 3. Tái hiện các lỗ hổng / lỗi kỹ thuật đã phát hiện (XFAIL để theo dõi)
# ---------------------------------------------------------------------------


@pytest.mark.xfail(
    reason="Lỗ hổng algebra.py: _is_satisfied_numerically chỉ chặn `a = 5`, chưa chặn `2*a = 10` hoặc `a - 5 = 0`."
)
def test_bug_bare_numeric_equation_variants_should_be_rejected():
    for expr in ("2*a = 10", "a - 5 = 0"):
        res = check_student_equation(
            student_raw=expr,
            canonical_eqs=["a = F / m"],
            givens={"F": 10.0, "m": 2.0},
            target="a",
            check_dimensions=False,
        )
        assert res.valid is False, f"'{expr}' không nên được chấp nhận như phương trình vật lý"


def test_fluid_buoyancy_correct_vs_missing_g():
    """Hồi quy lỗi dương tính giả `fluid_buoyancy`: `F_A = rho * g * V` phải ĐÚNG, `F_A = rho * V` mới báo lỗi thiếu g."""
    i18n.set_language("vi")
    repo = ProblemRepository()
    tutor = ExpertTutorService(repo)
    tutor.open_problem("fluid_buoyancy")

    # 1) Công thức đúng phải được chấm ĐÚNG (không bị `rho*V` khớp nhầm)
    ok_resp = tutor.evaluate_entry(
        EquationEntry(entry_id="eq1", line_no=1, raw_text="F_A = rho * g * V"),
        WorkspaceSnapshot(
            equations=[EquationEntry(entry_id="eq1", line_no=1, raw_text="F_A = rho * g * V")],
            answer_text="19.6",
            answer_unit="N",
        ),
    )
    assert ok_resp.entry_updates[0].status.value == "correct"

    # 2) Công thức thiếu g (`F_A = rho * V`) phải kích hoạt chẩn đoán lỗi thiếu g
    bad_resp = tutor.evaluate_entry(
        EquationEntry(entry_id="eq1", line_no=1, raw_text="F_A = rho * V"),
        WorkspaceSnapshot(
            equations=[EquationEntry(entry_id="eq1", line_no=1, raw_text="F_A = rho * V")],
        ),
    )
    assert bad_resp.entry_updates[0].status.value == "incorrect"
    assert "rho" in bad_resp.messages[0].text.lower() or "ρ" in bad_resp.messages[0].text


def test_intermediate_numeric_equation_accepted():
    """Phương trình trung gian đã thay số (chưa chứa `target`) vẫn phải được chấp nhận."""
    res = check_student_equation(
        student_raw="P = 2 * 9.8",
        canonical_eqs=["P = m * g", "a = P / m"],
        givens={"m": 2.0, "g": 9.8},
        target="a",
        check_dimensions=False,
    )
    assert res.valid is True


def test_symbol_map_swap_no_collision():
    """`_displayize_graph` thay thế 1 lượt (single-pass) nên `symbol_map` hoán đổi không va chạm."""
    prob = ProblemData(
        id="swap_test",
        subject="math",
        title="Swap",
        topic="Algebra",
        difficulty="Basic",
        statement="Test",
        givens=[GivenData("a", 3.0), GivenData("b", 4.0)],
        target="c",
        unit="cm",
        answer=5.0,
        scenario="right-triangle",
        symbol_map={"a": "b", "b": "a"},
    )
    graph = ClipsInferenceEngine().solve(prob)
    expr = graph.equations[0].expr
    assert "a" in expr and "b" in expr

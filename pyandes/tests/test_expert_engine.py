# -*- coding: utf-8 -*-
"""Kiểm thử hệ chuyên gia CLIPSpy + SymPy và ExpertTutorService."""
from __future__ import annotations

from pathlib import Path

import pytest
from PyQt6.QtCore import QPointF
from PyQt6.QtWidgets import QApplication

from pyandes.core.schemas import (
    EntryStatus,
    EquationEntry,
    VectorEntry,
    WorkspaceSnapshot,
)
from pyandes.engine.algebra import check_student_equation
from pyandes.engine.inference import ClipsInferenceEngine
from pyandes.storage.history_repo import HistoryRepository
from pyandes.storage.problem_repo import ProblemRepository
from pyandes.storage.settings_repo import SettingsRepository
from pyandes.tutor.expert_service import ExpertTutorService
from pyandes.ui.main_window import MainWindow
from pyandes.ui.options import AppOptions


def test_clips_inference_and_sympy_solve_all_four_problems():
    repo = ProblemRepository()
    engine = ClipsInferenceEngine()

    expected = {
        "fma": 5.0,
        "incline": 4.9,
        "vec1ay": 163.83,
        "newton_friction": 4.04,
    }
    for pid, ans in expected.items():
        prob = repo.get(pid)
        graph = engine.solve(prob)
        assert graph.has_inferred_solution, f"CLIPSpy không suy diễn được bài {pid}"
        assert len(graph.trace) >= 1
        assert graph.derived_answer is not None
        assert abs(graph.derived_answer - ans) <= prob.tolerance


def test_sympy_equivalence_and_error_diagnosis():
    # Bài mặt phẳng nghiêng: hệ chuẩn có 2 phương trình P = m*g và m*a = P*sin(alpha)
    canon = ["P = m * g", "m * a = P * sin(alpha)"]
    givens = {"m": 2.0, "alpha": 30.0, "g": 9.8}

    # Chấp nhận mọi dạng biến đổi tương đương & gộp bước
    for valid_eq in (
        "P = m * g",
        "a = g * sin(alpha)",
        "m * a = m * g * sin(alpha)",
        "a - g * sin(alpha) = 0",
        "g * sin(α) = a",
    ):
        res = check_student_equation(valid_eq, canon, givens, "a")
        assert res.valid, f"Phải chấp nhận '{valid_eq}': {res.reason}"

    # Tự động phát hiện lỗi lượng giác sin <-> cos
    trig_err = check_student_equation("a = g * cos(alpha)", canon, givens, "a")
    assert not trig_err.valid
    assert trig_err.error_kind == "trig_swap"

    # Tự động phát hiện lỗi dấu
    sign_err = check_student_equation("a = -g * sin(alpha)", canon, givens, "a")
    assert not sign_err.valid
    assert sign_err.error_kind == "sign_error"

    # Từ chối gán đáp số trần và đồng nhất thức
    assert not check_student_equation("a = 4.9", canon, givens, "a").valid
    assert check_student_equation("a = a", canon, givens, "a").error_kind == "trivial"


def test_newton_friction_zero_hardcoded_patterns_multi_step_and_combined():
    repo = ProblemRepository()
    tutor = ExpertTutorService(repo)
    tutor.open_problem("newton_friction")

    graph = tutor.solution_graph()
    assert graph is not None
    # CLIPSpy tự suy diễn 4 phương trình: P, N, f_ms, Newton II
    assert len(graph.equations) == 4
    assert abs(graph.derived_answer - 4.04) < 0.02

    # Cách 1: sinh viên viết phương trình gộp trực tiếp `a = (F - mu*m*g)/m`
    snap_combined = WorkspaceSnapshot(
        vectors=[VectorEntry("v1", "F", 120.0, 0.0)],
        equations=[EquationEntry("eq_1", 1, "a = (F - mu * m * g) / m")],
        answer_text="4.04",
    )
    resp1 = tutor.check_workspace(snap_combined)
    assert resp1.solved and resp1.score_percent == 100

    # Cách 2: sinh viên viết sai dấu ma sát `F + f_ms = m * a` -> SymPy bắt lỗi sign_error!
    snap_wrong_sign = WorkspaceSnapshot(
        vectors=[VectorEntry("v1", "F", 120.0, 0.0)],
        equations=[EquationEntry("eq_1", 1, "F + f_ms = m * a")],
        answer_text="",
    )
    resp2 = tutor.check_workspace(snap_wrong_sign)
    assert not resp2.solved
    assert any("dấu" in m.text.lower() for m in resp2.messages)


def test_expert_tutor_plugged_into_mainwindow_no_ui_change(qapp, tmp_path: Path):
    repo = ProblemRepository()
    hist = HistoryRepository(tmp_path / "exp.db")
    srepo = SettingsRepository(tmp_path / "exp_settings.json")
    tutor = ExpertTutorService(repo)
    win = MainWindow(
        tutor=tutor,
        problem_repo=repo,
        history_repo=hist,
        options=AppOptions(),
        settings_repo=srepo,
    )

    win._load_problem("newton_friction")
    vec = win.canvas.add_vector_programmatic(QPointF(0, 0), QPointF(100, 0), "F")
    win.eq_panel.set_first_equation("a = F/m - mu*g")
    win.tutor_panel.answer_edit.setText("4.04")
    win._check_all()

    assert vec._status == EntryStatus.CORRECT
    assert win.tutor_panel.score_label.text() == "Điểm: 100%"
    win.close()
    assert qapp is not None


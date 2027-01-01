# -*- coding: utf-8 -*-
"""Kiểm thử Phase 1: Stage/Task workflow, Workspace v2.0 và Learning Mode stage bar."""
from __future__ import annotations

import json
from pathlib import Path

from pyandes.core.i18n import i18n
from pyandes.core.schemas import (
    GivenData,
    ProblemData,
    StageSpec,
    TaskSpec,
    TaskStatus,
    VerificationStatus,
    WorkspaceState,
)
from pyandes.storage.history_repo import HistoryRepository
from pyandes.storage.problem_repo import ProblemRepository
from pyandes.storage.settings_repo import SettingsRepository
from pyandes.storage.workspace_repo import WorkspaceRepository
from pyandes.tutor.expert_service import ExpertTutorService
from pyandes.ui.main_window import MainWindow
from pyandes.ui.options import AppOptions
from PyQt6.QtCore import QPointF


def _make_window(tmp_path: Path) -> MainWindow:
    i18n.set_language("vi")
    repo = ProblemRepository()
    tutor = ExpertTutorService(repo)
    return MainWindow(
        tutor=tutor,
        problem_repo=repo,
        history_repo=HistoryRepository(tmp_path / "h.db"),
        options=AppOptions(),
        settings_repo=SettingsRepository(tmp_path / "s.json"),
    )


def test_effective_stages_for_vertical_slice_problems():
    repo = ProblemRepository()
    for pid in ("fma", "newton_friction", "vec1ay"):
        prob = repo.get(pid)
        stages = prob.effective_stages("vi")
        stage_ids = [s.stage_id for s in stages]
        assert "represent" in stage_ids
        assert "solve" in stage_ids
        assert "verify" in stage_ids
        assert prob.needs_vectors() is True

    math_prob = repo.get("math_pythagoras")
    assert math_prob.needs_vectors() is False
    math_stage_ids = [s.stage_id for s in math_prob.effective_stages("vi")]
    assert math_stage_ids == ["solve", "verify"]


def test_problem_data_roundtrip_with_explicit_stages_and_tools():
    prob = ProblemData(
        id="phase1_demo",
        title="Demo",
        topic="Mechanics",
        difficulty="Basic",
        statement="Find a.",
        givens=[GivenData("F", 10.0, "N"), GivenData("m", 2.0, "kg")],
        target="a",
        unit="m/s^2",
        answer=5.0,
        required_tools=["vector", "equation"],
        stages=[
            StageSpec(
                stage_id="represent",
                title="Draw forces",
                tasks=[TaskSpec(task_id="vec_f", task_type="vectors", title="Draw F")],
            ),
            StageSpec(
                stage_id="solve",
                title="Write equation",
                tasks=[TaskSpec(task_id="eq_nsl", task_type="equation", title="Write F=ma")],
            ),
        ],
    )
    restored = ProblemData.from_dict(prob.to_dict())
    assert restored.required_tools == ["vector", "equation"]
    assert len(restored.stages) == 2
    assert restored.stages[0].tasks[0].task_id == "vec_f"
    assert VerificationStatus.NOT_CHECKED.value == "not_checked"


def test_workspace_repo_backward_compat_and_v2_roundtrip(tmp_path: Path):
    ws = WorkspaceRepository(tmp_path / "workspaces")
    # 1) Legacy v1.0 file with only `items`
    legacy_path = tmp_path / "workspaces" / "legacy.json"
    legacy_path.parent.mkdir(parents=True, exist_ok=True)
    legacy_path.write_text(
        json.dumps({"schema_version": "1.0", "problem_id": "legacy", "items": [{"type": "vector"}]}),
        encoding="utf-8",
    )
    loaded_legacy = ws.load_state("legacy")
    assert loaded_legacy is not None
    assert loaded_legacy.schema_version == "1.0"
    assert loaded_legacy.items == [{"type": "vector"}]
    assert loaded_legacy.equations == []
    assert ws.load("legacy") == [{"type": "vector"}]

    # 2) Full v2.0 state roundtrip
    state = WorkspaceState(
        items=[{"type": "vector", "entry_id": "v1", "state": {}}],
        equations=["F = m * a"],
        answer_text="5",
        stage_id="verify",
        task_states={"represent": TaskStatus.COMPLETED.value},
        hint_levels={"equation": 1},
    )
    ws.save_state("fma", state)
    loaded = ws.load_state("fma")
    assert loaded is not None
    assert loaded.schema_version == "2.0"
    assert loaded.equations == ["F = m * a"]
    assert loaded.answer_text == "5"
    assert loaded.stage_id == "verify"
    assert loaded.task_states["represent"] == "completed"
    assert loaded.hint_levels["equation"] == 1
    # Legacy loader still sees `items`
    assert ws.load("fma") == state.items


def test_mainwindow_stage_bar_and_full_workspace_persistence(qapp, tmp_path: Path):
    win = _make_window(tmp_path)
    win._load_problem("fma", save_current=False)
    assert not win.stage_bar.isHidden()
    assert len(win._stage_labels) == 3

    # User draws vector, enters equation and answer, then switches to another problem
    win.canvas.add_vector_programmatic(QPointF(0, 0), QPointF(100, 0), "F")
    win.eq_panel.set_first_equation("F = m * a")
    win.tutor_panel.set_answer_text("5")
    win._check_all()
    assert all(lbl.text().lstrip(" ->").startswith("[x]") for lbl in win._stage_labels)

    win._load_problem("newton_friction")
    assert win.eq_panel.equations() == []
    assert win.tutor_panel.answer_text() == ""

    # Returning to fma restores canvas, equation, answer, and completed stages
    win._load_problem("fma")
    assert len(win.canvas.vectors()) == 1
    assert [e.raw_text for e in win.eq_panel.equations()] == ["F = m * a"]
    assert win.tutor_panel.answer_text() == "5"
    assert all(lbl.text().lstrip(" ->").startswith("[x]") for lbl in win._stage_labels)

    # Resetting clears saved workspace state
    win._reset_current()
    assert len(win.canvas.vectors()) == 0
    assert win.eq_panel.equations() == []
    assert win.tutor_panel.answer_text() == ""
    win.close()


def test_math_problem_hides_vector_table_and_uses_generic_hint(qapp, tmp_path: Path):
    win = _make_window(tmp_path)
    win._load_problem("math_pythagoras", save_current=False)
    assert win.var_panel.vector_table.isHidden()
    assert len(win._stage_labels) == 2
    assert win.scene._empty_hint_key == "canvas.empty_hint_generic"
    win.close()


def test_user_variables_and_hint_levels_persist_across_problem_switch(qapp, tmp_path: Path):
    win = _make_window(tmp_path)
    win._load_problem("fma", save_current=False)
    win.var_panel.add_user_variable("F_net", "Tong luc", "N")
    win._request_hint()
    saved_hints = win.tutor.hint_levels()
    assert saved_hints

    win._load_problem("math_pythagoras")
    assert win.var_panel.user_variables_state() == []
    assert win.tutor.hint_levels() == {}

    win._load_problem("fma")
    restored_vars = win.var_panel.user_variables_state()
    assert len(restored_vars) == 1
    assert restored_vars[0]["symbol"] == "F_net"
    assert win.tutor.hint_levels() == saved_hints
    win.close()

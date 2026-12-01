# -*- coding: utf-8 -*-
"""Kiểm thử tầng core, storage (JSON + SQLite) và LocalTutorService (2 chế độ)."""
from __future__ import annotations

from pathlib import Path

from pyandes.core.schemas import (
    EntryStatus,
    EquationEntry,
    GivenData,
    ProblemData,
    VectorEntry,
    WorkspaceSnapshot,
)
from pyandes.storage.history_repo import HistoryRepository
from pyandes.storage.problem_repo import ProblemRepository, validate_problem_dict
from pyandes.tutor.service import LocalTutorService


def test_problem_repo_loads_default_json_problems():
    repo = ProblemRepository()
    ids = {s.id for s in repo.list_summaries()}
    assert {"fma", "incline", "vec1ay"}.issubset(ids)


def test_problem_validation_and_save(tmp_path: Path):
    repo = ProblemRepository(tmp_path)
    bad = {"id": "x", "title": ""}
    assert len(validate_problem_dict(bad)) >= 3

    prob = ProblemData(
        id="test_p1",
        title="Bài thử nghiệm",
        topic="Động học",
        difficulty="Cơ bản",
        statement="Tính quãng đường s = v*t với v=5 m/s, t=4 s.",
        givens=[GivenData("v", 5.0, "m/s"), GivenData("t", 4.0, "s")],
        target="s",
        unit="m",
        answer=20.0,
        equation_patterns=["s=v*t"],
    )
    saved = repo.save(prob)
    assert saved.exists()
    repo.reload()
    assert repo.get("test_p1").answer == 20.0


def test_tutor_manual_check_and_buggy_rules():
    repo = ProblemRepository()
    tutor = LocalTutorService(repo)
    tutor.open_problem("fma")

    # Lỗi hiểu sai phổ biến: nhân F * m = 20
    snap_bug = WorkspaceSnapshot(answer_text="20")
    resp_bug = tutor.check_workspace(snap_bug)
    assert not resp_bug.solved
    assert resp_bug.buggy_key == "multiply"

    # Lời giải đúng hoàn chỉnh
    snap_ok = WorkspaceSnapshot(
        vectors=[VectorEntry("v1", "F", 120.0, 0.0)],
        equations=[EquationEntry("eq_1", 1, "F = m * a")],
        answer_text="5",
    )
    resp_ok = tutor.check_workspace(snap_ok)
    assert resp_ok.solved
    assert resp_ok.score_percent == 100
    statuses = {u.entry_id: u.status for u in resp_ok.entry_updates}
    assert statuses["v1"] == EntryStatus.CORRECT
    assert statuses["eq_1"] == EntryStatus.CORRECT


def test_tutor_instant_entry_evaluation_and_hints():
    repo = ProblemRepository()
    tutor = LocalTutorService(repo)
    tutor.open_problem("fma")

    # Vectơ sai hướng (sang trái)
    bad_vec = VectorEntry("v_bad", "F", -90.0, 0.0)
    resp = tutor.evaluate_entry(bad_vec, WorkspaceSnapshot(vectors=[bad_vec]))
    assert resp.entry_updates[0].status == EntryStatus.INCORRECT

    # Gợi ý tăng dần 3 mức
    h1 = tutor.request_hint(WorkspaceSnapshot())
    h2 = tutor.request_hint(WorkspaceSnapshot())
    h3 = tutor.request_hint(WorkspaceSnapshot())
    assert h1.level == 1 and h2.level == 2 and h3.level == 3
    assert tutor.hints_used() == 3


def test_history_repository_sqlite(tmp_path: Path):
    hist = HistoryRepository(tmp_path / "hist.db")
    hist.add_record("fma", "Newton II", "Động lực học", 45, 100, True, 1, 2)
    recs = hist.list_records()
    assert len(recs) == 1
    assert recs[0].solved is True
    assert "fma" in hist.solved_problem_ids()
    assert hist.topic_averages()["Động lực học"] == 1.0


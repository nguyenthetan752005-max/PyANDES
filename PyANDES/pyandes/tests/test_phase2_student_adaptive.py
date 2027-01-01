# -*- coding: utf-8 -*-
"""Kiem thu Phase 2: StudentRepository (BKT persistence), Diagnostic taxonomy, AdaptiveTutoringEngine."""
from __future__ import annotations

from pathlib import Path

from pyandes.core.diagnostics import DiagnosticCategory, classify_error_kind
from pyandes.core.schemas import (
    EquationEntry,
    EvidenceType,
    KnowledgeEvidence,
    WorkspaceSnapshot,
)
from pyandes.storage.problem_repo import ProblemRepository
from pyandes.storage.student_repo import StudentRepository
from pyandes.tutor.adaptive import (
    AdaptiveTutoringEngine,
    DisclosureLevel,
    TutorAction,
    TutorPolicyContext,
)
from pyandes.tutor.expert_service import ExpertTutorService


def test_student_repository_persists_mastery_and_deduplicates_evidence(tmp_path: Path):
    db = tmp_path / "student.db"
    repo = StudentRepository(db)

    ev = KnowledgeEvidence(
        evidence_id="ev-001",
        student_id="default",
        session_id="s1",
        problem_id="fma",
        principle_key="kb.p.newton2",
        evidence_type=EvidenceType.INDEPENDENT_CORRECT,
        hint_level=0,
        attempt_count=1,
        timestamp="2027-01-01T18:00:00",
        source="symbolic_verifier",
    )
    assert repo.record_evidence(ev) is True
    assert repo.record_evidence(ev) is False  # idempotent

    repo.save_mastery("default", "kb.p.newton2", 0.72, "2027-01-01T18:00:00")
    repo2 = StudentRepository(db)
    assert abs(repo2.load_mastery("default")["kb.p.newton2"] - 0.72) < 1e-9
    assert len(repo2.list_evidence("default")) == 1

    repo2.clear_student("default")
    assert repo2.load_mastery("default") == {}
    assert repo2.list_evidence("default") == []


def test_expert_tutor_preserves_persistent_bkt_across_problems(tmp_path: Path):
    student_repo = StudentRepository(tmp_path / "student.db")
    prob_repo = ProblemRepository()

    tutor1 = ExpertTutorService(prob_repo, student_repo=student_repo)
    tutor1.open_problem("fma")
    snap = WorkspaceSnapshot(
        equations=[EquationEntry("eq_1", 1, "F = m * a")],
        answer_text="5",
        answer_unit="m/s^2",
    )
    tutor1.check_workspace(snap)
    before = tutor1.principle_mastery()
    assert len(before) >= 1

    # Opening a new problem keeps persistent BKT mastery
    tutor1.open_problem("math_pythagoras")
    assert tutor1.principle_mastery() == before

    # New service instance restores mastery from SQLite
    tutor2 = ExpertTutorService(prob_repo, student_repo=student_repo)
    for k, v in before.items():
        assert abs(tutor2.principle_mastery()[k] - v) < 1e-9


def test_diagnostic_taxonomy_mapping():
    unit_err = classify_error_kind("dim_eq", "F = m + a", ["kb.p.newton2"])
    assert unit_err.category == DiagnosticCategory.UNIT_ERROR
    assert unit_err.source == "symbolic_checker"
    assert unit_err.related_principles == ("kb.p.newton2",)

    sign_err = classify_error_kind("sign_error", "a = -F/m")
    assert sign_err.category == DiagnosticCategory.SIGN_ERROR

    trig_err = classify_error_kind("trig_swap", "dy = d * sin(theta)")
    assert trig_err.category == DiagnosticCategory.REPRESENTATION_ERROR

    unknown = classify_error_kind("never_seen_before", "?")
    assert unknown.category == DiagnosticCategory.UNKNOWN_ERROR
    assert unknown.confidence == 0.5


def test_adaptive_tutoring_engine_policies():
    engine = AdaptiveTutoringEngine()

    # 1) Outside KB scope
    d_scope = engine.decide(TutorPolicyContext(stage_id="solve", in_kb_scope=False))
    assert d_scope.action == TutorAction.STATE_SCOPE_LIMITATION
    assert d_scope.disclosure_level == DisclosureLevel.D0

    # 2) Solved -> offer reflection
    d_done = engine.decide(TutorPolicyContext(stage_id="verify", solved=True))
    assert d_done.action == TutorAction.OFFER_REFLECTION

    # 3) No attempt yet -> ask guiding question
    d_start = engine.decide(TutorPolicyContext(stage_id="solve", has_attempt=False))
    assert d_start.action == TutorAction.ASK_GUIDING_QUESTION
    assert d_start.disclosure_level == DisclosureLevel.D1

    # 4) Low mastery conceptual error -> recommend prerequisite
    diag_setup = classify_error_kind("wrong", "a = F + m")
    d_pre = engine.decide(
        TutorPolicyContext(
            stage_id="solve", has_attempt=True, mastery=0.15, diagnostic=diag_setup
        )
    )
    assert d_pre.action == TutorAction.RECOMMEND_PREREQUISITE

    # 5) Repeated error after hints -> switch to similar example (capped at D4 in Learning Mode)
    diag_sign = classify_error_kind("sign_error", "a = -F/m")
    d_rep = engine.decide(
        TutorPolicyContext(
            stage_id="solve",
            has_attempt=True,
            repeated_error=True,
            hint_level=2,
            diagnostic=diag_sign,
            allow_full_solution=False,
        )
    )
    assert d_rep.action == TutorAction.SHOW_SIMILAR_EXAMPLE
    assert d_rep.disclosure_level == DisclosureLevel.D4

    # 6) Unit error -> explain concept
    diag_dim = classify_error_kind("dim_add", "F = m + a")
    d_dim = engine.decide(
        TutorPolicyContext(stage_id="solve", has_attempt=True, diagnostic=diag_dim)
    )
    assert d_dim.action == TutorAction.EXPLAIN_CONCEPT


def test_expert_tutor_attaches_diagnostic_and_recommended_action():
    prob_repo = ProblemRepository()
    tutor = ExpertTutorService(prob_repo)
    tutor.open_problem("fma")

    # Missing required vector -> diagram_error + action
    resp_vec = tutor.check_workspace(WorkspaceSnapshot())
    assert resp_vec.solved is False
    assert resp_vec.diagnostic is not None
    assert resp_vec.diagnostic.category == DiagnosticCategory.DIAGRAM_ERROR
    assert resp_vec.recommended_action is not None

    # Wrong equation with valid vector -> structured diagnostic attached
    from pyandes.core.schemas import VectorEntry

    resp_eq = tutor.check_workspace(
        WorkspaceSnapshot(
            vectors=[VectorEntry("v1", "F", 100.0, 0.0)],
            equations=[EquationEntry("eq_1", 1, "a = F + m")],
        )
    )
    assert resp_eq.solved is False
    assert resp_eq.diagnostic is not None
    assert resp_eq.diagnostic.category == DiagnosticCategory.UNIT_ERROR
    assert resp_eq.recommended_action == TutorAction.EXPLAIN_CONCEPT.value

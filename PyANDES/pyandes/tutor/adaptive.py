# -*- coding: utf-8 -*-
"""AdaptiveTutoringEngine (rule-based) — dieu phoi hanh dong su pham.

Thiet ke theo `Thiet ke lai PyAndes.md` muc 5.4 va muc 7:
- Chinh sach xac dinh (deterministic), kiem thu duoc, khong phu thuoc LLM.
- Chon `TutorAction`, muc ho tro (0..4) va muc tiet lo (`D0..D5`) dua tren
  stage hien tai, chan doan loi, so lan thu, muc goi y va mastery BKT.
"""
from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Optional

from ..core.diagnostics import DiagnosticCategory, DiagnosticRecord


class TutorAction(str, Enum):
    ASK_GUIDING_QUESTION = "ask_guiding_question"
    EXPLAIN_CONCEPT = "explain_concept"
    SHOW_HINT = "show_hint"
    REQUEST_STUDENT_ATTEMPT = "request_student_attempt"
    SHOW_SIMILAR_EXAMPLE = "show_similar_example"
    RECOMMEND_PREREQUISITE = "recommend_prerequisite"
    CONFIRM_STEP = "confirm_step"
    REQUEST_REVISION = "request_revision"
    ADVANCE_STAGE = "advance_stage"
    OFFER_REFLECTION = "offer_reflection"
    STATE_SCOPE_LIMITATION = "state_scope_limitation"


class DisclosureLevel(str, Enum):
    D0 = "D0"  # giai thich khai niem tong quat
    D1 = "D1"  # dinh huong tu duy
    D2 = "D2"  # nhac nguyen ly lien quan
    D3 = "D3"  # chi dan thao tac tiep theo
    D4 = "D4"  # vi du tuong tu / loi giai mot phan
    D5 = "D5"  # loi giai hoan chinh (bi cam mac dinh o Learning Mode)


@dataclass(frozen=True)
class TutorPolicyContext:
    stage_id: str
    solved: bool = False
    has_attempt: bool = False
    attempt_count: int = 0
    hint_level: int = 0
    repeated_error: bool = False
    mastery: float = 0.30
    diagnostic: Optional[DiagnosticRecord] = None
    in_kb_scope: bool = True
    allow_full_solution: bool = False


@dataclass(frozen=True)
class AdaptiveDecision:
    action: TutorAction
    support_level: int  # 0..4
    disclosure_level: DisclosureLevel
    rationale: str


class AdaptiveTutoringEngine:
    """Chinh sach dieu phoi su pham xac dinh (khong de LLM tu quyet dinh stage/mastery)."""

    def decide(self, ctx: TutorPolicyContext) -> AdaptiveDecision:
        if not ctx.in_kb_scope:
            return AdaptiveDecision(
                action=TutorAction.STATE_SCOPE_LIMITATION,
                support_level=0,
                disclosure_level=DisclosureLevel.D0,
                rationale="outside_kb_scope",
            )

        if ctx.solved:
            return AdaptiveDecision(
                action=TutorAction.OFFER_REFLECTION,
                support_level=0,
                disclosure_level=DisclosureLevel.D0,
                rationale="problem_solved",
            )

        if not ctx.has_attempt:
            return AdaptiveDecision(
                action=TutorAction.ASK_GUIDING_QUESTION,
                support_level=1,
                disclosure_level=DisclosureLevel.D1,
                rationale="no_attempt_yet",
            )

        diag = ctx.diagnostic
        if diag is None:
            return AdaptiveDecision(
                action=TutorAction.ADVANCE_STAGE,
                support_level=0,
                disclosure_level=DisclosureLevel.D0,
                rationale="step_valid_advance",
            )

        # Thieu kien thuc tien quyet / mastery rat thap -> goi y on tap / giai thich khai niem
        if ctx.mastery < 0.25 and diag.category in (
            DiagnosticCategory.CONCEPTUAL_ERROR,
            DiagnosticCategory.MODEL_SELECTION_ERROR,
            DiagnosticCategory.EQUATION_SETUP_ERROR,
        ):
            return AdaptiveDecision(
                action=TutorAction.RECOMMEND_PREREQUISITE,
                support_level=2,
                disclosure_level=DisclosureLevel.D2,
                rationale="low_mastery_prerequisite",
            )

        # Lap lai cung loi nhieu lan -> doi chien luoc sang vi du tuong tu (khong lap goi y cu)
        if ctx.repeated_error and ctx.hint_level >= 2:
            max_disc = DisclosureLevel.D5 if ctx.allow_full_solution else DisclosureLevel.D4
            return AdaptiveDecision(
                action=TutorAction.SHOW_SIMILAR_EXAMPLE,
                support_level=4,
                disclosure_level=max_disc,
                rationale="repeated_error_switch_strategy",
            )

        # Loi cu phap / chua du bai lam
        if diag.category == DiagnosticCategory.PROCEDURAL_ERROR:
            return AdaptiveDecision(
                action=TutorAction.REQUEST_REVISION,
                support_level=1,
                disclosure_level=DisclosureLevel.D1,
                rationale="syntax_or_procedural_revision",
            )

        if diag.category == DiagnosticCategory.INSUFFICIENT_WORK:
            return AdaptiveDecision(
                action=TutorAction.REQUEST_STUDENT_ATTEMPT,
                support_level=1,
                disclosure_level=DisclosureLevel.D1,
                rationale="insufficient_work",
            )

        # Loi thu nguyen / don vi -> giai thich khai niem truoc
        if diag.category == DiagnosticCategory.UNIT_ERROR:
            return AdaptiveDecision(
                action=TutorAction.EXPLAIN_CONCEPT,
                support_level=2,
                disclosure_level=DisclosureLevel.D2,
                rationale="unit_or_dimension_error",
            )

        # Cac loi con lai (dau, bieu dien, ve vecto, so hoc) -> goi y tang dan
        next_support = min(3, max(1, ctx.hint_level + 1))
        disclosure = (
            DisclosureLevel.D1
            if next_support == 1
            else (DisclosureLevel.D2 if next_support == 2 else DisclosureLevel.D3)
        )
        return AdaptiveDecision(
            action=TutorAction.SHOW_HINT,
            support_level=next_support,
            disclosure_level=disclosure,
            rationale=f"targeted_hint_{diag.category.value}",
        )

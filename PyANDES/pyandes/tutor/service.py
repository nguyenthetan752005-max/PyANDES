# -*- coding: utf-8 -*-
"""LocalTutorService — Bộ gia sư dựa trên luật mẫu JSON (không phụ thuộc CLIPSpy/SymPy).

Kế thừa ngang hàng từ `BaseTutorService` (cùng anh em với `ExpertTutorService`),
sử dụng 100% chuỗi đa ngôn ngữ qua `tr(...)`.
"""
from __future__ import annotations

from typing import List, Optional

from ..core.i18n import tr
from ..core.protocol import AnyEntry, EntryUpdate, FeedbackMessage, TutorResponse
from ..core.schemas import (
    AxesEntry,
    EntryStatus,
    EquationEntry,
    ProblemData,
    VariableEntry,
    VectorEntry,
    WorkspaceSnapshot,
    norm_label,
    parse_number,
    vector_matches_spec,
)
from .base import BaseTutorService, StudentModel

__all__ = ["BaseTutorService", "LocalTutorService", "StudentModel"]


class LocalTutorService(BaseTutorService):
    """Bộ gia sư cục bộ dựa trên dữ liệu bài tập JSON."""

    # -- Chấm tức thời 1 entry (chế độ Instant) --------------------------

    def evaluate_entry(
        self, entry: AnyEntry, snapshot: WorkspaceSnapshot
    ) -> TutorResponse:
        prob = self._problem
        updates: List[EntryUpdate] = []
        messages: List[FeedbackMessage] = []
        failed_step: Optional[str] = None

        if isinstance(entry, VectorEntry):
            ok, msg = self._check_single_vector(entry, prob)
            status = EntryStatus.CORRECT if ok else EntryStatus.INCORRECT
            updates.append(EntryUpdate(entry.entry_id, status, msg))
            messages.append(FeedbackMessage(msg, "correct" if ok else "error"))
            self.student.record(tr("tutor.skill.vectors"), ok)
            if not ok:
                failed_step = "vectors"

        elif isinstance(entry, EquationEntry):
            if not entry.raw_text.strip():
                updates.append(EntryUpdate(entry.entry_id, EntryStatus.UNKNOWN))
            else:
                bug = self._match_equation_buggy(entry.raw_text, prob)
                if bug is not None:
                    updates.append(
                        EntryUpdate(entry.entry_id, EntryStatus.INCORRECT, bug.message)
                    )
                    messages.append(FeedbackMessage(bug.message, "error"))
                    self.student.record(tr("tutor.skill.equation"), False)
                    failed_step = "equation"
                else:
                    ok = self._equation_matches_patterns(entry.raw_text, prob)
                    status = EntryStatus.CORRECT if ok else EntryStatus.INCORRECT
                    msg = (
                        tr("tutor.eq_line_valid", line=entry.line_no, expr=entry.raw_text)
                        if ok
                        else tr("tutor.eq_line_invalid", line=entry.line_no)
                    )
                    updates.append(EntryUpdate(entry.entry_id, status, msg))
                    messages.append(FeedbackMessage(msg, "correct" if ok else "error"))
                    self.student.record(tr("tutor.skill.equation"), ok)
                    if not ok:
                        failed_step = "equation"

        elif isinstance(entry, AxesEntry):
            msg = tr(
                "tutor.axes_set",
                x=entry.x_label,
                y=entry.y_label,
                angle=f"{entry.angle_deg:g}",
            )
            updates.append(EntryUpdate(entry.entry_id, EntryStatus.CORRECT, msg))
            messages.append(FeedbackMessage(msg, "info"))

        elif isinstance(entry, VariableEntry):
            ok = bool(entry.symbol.strip())
            updates.append(
                EntryUpdate(
                    entry.entry_id,
                    EntryStatus.CORRECT if ok else EntryStatus.INCORRECT,
                    "" if ok else tr("tutor.var_empty"),
                )
            )
            if ok:
                messages.append(
                    FeedbackMessage(
                        tr("tutor.var_declared", symbol=entry.symbol), "info"
                    )
                )

        score, solved = self._compute_score(snapshot, prob)
        if failed_step:
            self._last_failed_step = failed_step
        return TutorResponse(
            solved=solved,
            score_percent=score,
            failed_step=failed_step,
            entry_updates=updates,
            messages=messages,
            skills=self.student.snapshot(),
        )

    # -- Chấm tổng thể (được gọi qua Template Method `check_workspace`) --

    def _evaluate_workspace(self, snapshot: WorkspaceSnapshot) -> TutorResponse:
        prob = self._problem
        self._attempts += 1
        updates: List[EntryUpdate] = []
        messages: List[FeedbackMessage] = []

        for vec in snapshot.vectors:
            ok, tip = self._check_single_vector(vec, prob)
            updates.append(
                EntryUpdate(
                    vec.entry_id,
                    EntryStatus.CORRECT if ok else EntryStatus.INCORRECT,
                    tip,
                )
            )

        for eq in snapshot.equations:
            if not eq.raw_text.strip():
                updates.append(EntryUpdate(eq.entry_id, EntryStatus.UNKNOWN))
                continue
            ok = self._equation_matches_patterns(eq.raw_text, prob)
            updates.append(
                EntryUpdate(
                    eq.entry_id,
                    EntryStatus.CORRECT if ok else EntryStatus.INCORRECT,
                    tr("tutor.eq_valid_short" if ok else "tutor.eq_invalid_short"),
                )
            )

        for ax in snapshot.axes:
            updates.append(EntryUpdate(ax.entry_id, EntryStatus.CORRECT))

        for var in snapshot.variables:
            if var.is_given:
                updates.append(EntryUpdate(var.entry_id, EntryStatus.LOCKED))
            elif var.symbol.strip():
                updates.append(EntryUpdate(var.entry_id, EntryStatus.CORRECT))

        bug = self._find_buggy_rule(snapshot, prob)
        if bug is not None:
            self._last_failed_step = bug.step_key
            self._record_step_skill(bug.step_key, False)
            score, _ = self._compute_score(snapshot, prob)
            messages.append(FeedbackMessage(bug.message, "error"))
            return TutorResponse(
                solved=False,
                score_percent=score,
                failed_step=bug.step_key,
                buggy_key=bug.key,
                entry_updates=updates,
                messages=messages,
                skills=self.student.snapshot(),
            )

        for spec in prob.vector_specs:
            if spec.optional:
                continue
            if not any(vector_matches_spec(v, spec) for v in snapshot.vectors):
                self._last_failed_step = "vectors"
                self._record_step_skill("vectors", False)
                score, _ = self._compute_score(snapshot, prob)
                dir_hint = self._direction_text(spec.direction, spec.angle_deg)
                messages.append(
                    FeedbackMessage(
                        tr("tutor.vec_missing", label=spec.label, dir=dir_hint),
                        "error",
                    )
                )
                return TutorResponse(
                    solved=False,
                    score_percent=score,
                    failed_step="vectors",
                    entry_updates=updates,
                    messages=messages,
                    skills=self.student.snapshot(),
                )
        if any(not s.optional for s in prob.vector_specs):
            self._record_step_skill("vectors", True)

        has_eq_req = bool(prob.equation_patterns or prob.equation_required_tokens)
        if has_eq_req:
            non_empty = [e for e in snapshot.equations if e.raw_text.strip()]
            if not non_empty:
                self._last_failed_step = "equation"
                self._record_step_skill("equation", False)
                score, _ = self._compute_score(snapshot, prob)
                messages.append(FeedbackMessage(tr("tutor.eq_missing"), "error"))
                return TutorResponse(
                    solved=False,
                    score_percent=score,
                    failed_step="equation",
                    entry_updates=updates,
                    messages=messages,
                    skills=self.student.snapshot(),
                )
            if not any(
                self._equation_matches_patterns(e.raw_text, prob) for e in non_empty
            ):
                self._last_failed_step = "equation"
                self._record_step_skill("equation", False)
                score, _ = self._compute_score(snapshot, prob)
                messages.append(FeedbackMessage(tr("tutor.eq_wrong"), "error"))
                return TutorResponse(
                    solved=False,
                    score_percent=score,
                    failed_step="equation",
                    entry_updates=updates,
                    messages=messages,
                    skills=self.student.snapshot(),
                )
            self._record_step_skill("equation", True)

        ans_val = parse_number(snapshot.answer_text)
        if ans_val is None:
            self._last_failed_step = "answer"
            self._record_step_skill("answer", False)
            score, _ = self._compute_score(snapshot, prob)
            messages.append(FeedbackMessage(tr("tutor.ans_missing"), "error"))
            return TutorResponse(
                solved=False,
                score_percent=score,
                failed_step="answer",
                entry_updates=updates,
                messages=messages,
                skills=self.student.snapshot(),
            )
        if abs(ans_val - prob.answer) > prob.tolerance:
            self._last_failed_step = "answer"
            self._record_step_skill("answer", False)
            score, _ = self._compute_score(snapshot, prob)
            messages.append(FeedbackMessage(tr("tutor.ans_wrong"), "error"))
            return TutorResponse(
                solved=False,
                score_percent=score,
                failed_step="answer",
                entry_updates=updates,
                messages=messages,
                skills=self.student.snapshot(),
            )

        self._record_step_skill("answer", True)
        self._last_failed_step = None
        messages.append(
            FeedbackMessage(
                tr(
                    "tutor.solved",
                    target=prob.target,
                    ans=f"{prob.answer:g}",
                    unit=prob.unit,
                ),
                "correct",
            )
        )
        return TutorResponse(
            solved=True,
            score_percent=100,
            failed_step=None,
            entry_updates=updates,
            messages=messages,
            skills=self.student.snapshot(),
        )

    def _is_workspace_solved(self, snapshot: WorkspaceSnapshot) -> bool:
        _, solved = self._compute_score(snapshot, self._problem)
        return solved

    def _detect_next_step(
        self, snapshot: WorkspaceSnapshot, prob: ProblemData
    ) -> Optional[str]:
        if self._last_failed_step:
            return self._last_failed_step
        for spec in prob.vector_specs:
            if not spec.optional and not any(
                vector_matches_spec(v, spec) for v in snapshot.vectors
            ):
                return "vectors"
        has_eq = bool(prob.equation_patterns or prob.equation_required_tokens)
        if has_eq and not any(
            self._equation_matches_patterns(e.raw_text, prob)
            for e in snapshot.equations
        ):
            return "equation"
        return "answer"

    def _check_single_vector(
        self, vec: VectorEntry, prob: ProblemData
    ) -> tuple[bool, str]:
        if not prob.vector_specs:
            return True, tr("tutor.vec_drawn", label=vec.label)
        for spec in prob.vector_specs:
            if norm_label(vec.label) == norm_label(spec.label):
                if vector_matches_spec(vec, spec):
                    return True, tr("tutor.vec_ok", label=vec.label)
                dir_hint = self._direction_text(spec.direction, spec.angle_deg)
                return False, tr("tutor.vec_bad_dir", label=vec.label, dir=dir_hint)
        return False, tr("tutor.vec_unknown_name", label=vec.label)

    def _compute_score(
        self, snapshot: WorkspaceSnapshot, prob: ProblemData
    ) -> tuple[int, bool]:
        total_parts = 0
        passed_parts = 0

        req_vecs = [s for s in prob.vector_specs if not s.optional]
        if req_vecs:
            total_parts += 1
            if all(
                any(vector_matches_spec(v, spec) for v in snapshot.vectors)
                for spec in req_vecs
            ):
                passed_parts += 1

        if prob.equation_patterns or prob.equation_required_tokens:
            total_parts += 1
            if any(
                self._equation_matches_patterns(e.raw_text, prob)
                for e in snapshot.equations
            ):
                passed_parts += 1

        total_parts += 1
        ans = parse_number(snapshot.answer_text)
        if ans is not None and abs(ans - prob.answer) <= prob.tolerance:
            passed_parts += 1

        if total_parts == 0:
            return 0, False
        score = int(round(100.0 * passed_parts / total_parts))
        return score, passed_parts == total_parts

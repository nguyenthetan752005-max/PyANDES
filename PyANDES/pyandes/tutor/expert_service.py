# -*- coding: utf-8 -*-
"""ExpertTutorService — Gia sư Hệ chuyên gia CLIPSpy + Đại số SymPy + Thứ nguyên SI.

Kế thừa độc lập từ `BaseTutorService` (ngang hàng với `LocalTutorService`),
cài đặt chuẩn `ITutorService` & `IInspectableTutor` và dùng 100% chuỗi i18n qua `tr(...)`.
"""
from __future__ import annotations

from pathlib import Path
from typing import List, Optional

from ..core.diagnostics import DiagnosticRecord, classify_error_kind
from ..core.i18n import tr
from ..core.protocol import (
    AnyEntry,
    EntryUpdate,
    EquationCheckSummary,
    FeedbackMessage,
    HintResponse,
    TutorResponse,
)
from ..core.schemas import (
    AxesEntry,
    BuggyRuleSpec,
    EntryStatus,
    EquationEntry,
    ProblemData,
    VariableEntry,
    VectorEntry,
    VectorSpec,
    WorkspaceSnapshot,
    norm_label,
    vector_matches_spec,
)
from ..core.units import parse_quantity_answer
from ..engine.algebra import (
    AlgebraCheckResult,
    check_student_equation,
    equations_equivalent,
)
from ..engine.error_matching import pattern_matches
from ..engine.inference import ClipsInferenceEngine
from ..engine.solution_graph import SolutionGraph
from ..storage.problem_repo import ProblemRepository
from ..storage.student_repo import StudentRepository
from .adaptive import AdaptiveTutoringEngine, TutorPolicyContext
from .base import BaseTutorService
from .socratic import IConversationalAdvisor


class ExpertTutorService(BaseTutorService):
    """Bộ gia sư thông minh kết hợp CLIPSpy (suy luận luật) + SymPy (đại số ký hiệu)."""

    def __init__(
        self,
        repo: ProblemRepository,
        inference_engine: ClipsInferenceEngine | None = None,
        student_repo: Optional[StudentRepository] = None,
        student_id: str = "default",
        advisor: Optional[IConversationalAdvisor] = None,
        policy_engine: Optional[AdaptiveTutoringEngine] = None,
    ) -> None:
        self.engine = inference_engine or ClipsInferenceEngine()
        self.policy_engine = policy_engine or AdaptiveTutoringEngine()
        self._graph: Optional[SolutionGraph] = None
        self._last_error_code: Optional[str] = None
        super().__init__(
            repo,
            advisor=advisor,
            student_repo=student_repo,
            student_id=student_id,
        )
        self._rebuild_solution_graph()

    def _build_diagnostic_and_action(
        self,
        *,
        stage_id: str,
        solved: bool = False,
        error_kind: str = "",
        evidence: str = "",
        source: str = "symbolic_checker",
    ) -> tuple[Optional[DiagnosticRecord], str]:
        if solved:
            self._last_error_code = None
            decision = self.policy_engine.decide(
                TutorPolicyContext(stage_id=stage_id, solved=True, has_attempt=True)
            )
            return None, decision.action.value
        diag = classify_error_kind(
            error_kind,
            observed_evidence=evidence,
            related_principles=list(self.principle_mastery().keys()),
            source=source,
        )
        repeated = self._last_error_code == diag.error_code
        self._last_error_code = diag.error_code
        mastery_vals = list(self.principle_mastery().values())
        avg_mastery = sum(mastery_vals) / len(mastery_vals) if mastery_vals else 0.30
        decision = self.policy_engine.decide(
            TutorPolicyContext(
                stage_id=stage_id,
                solved=False,
                has_attempt=True,
                attempt_count=self._attempts,
                hint_level=max(self._hint_levels.values(), default=0),
                repeated_error=repeated,
                mastery=avg_mastery,
                diagnostic=diag,
            )
        )
        return diag, decision.action.value

    def open_problem(self, problem_id: str) -> ProblemData:
        prob = super().open_problem(problem_id)
        self._rebuild_solution_graph()
        return prob

    def reload_problems(self) -> None:
        super().reload_problems()
        self._rebuild_solution_graph()

    # -- IInspectableTutor (DIP/ISP) -------------------------------------

    def solution_graph(self) -> Optional[SolutionGraph]:
        return self._graph

    def kb_rule_files(self) -> List[Path]:
        return self.engine.rule_files(self._problem.subject)

    def inspect_equation(self, raw_expr: str) -> EquationCheckSummary:
        res = self._check_equation_symbolic(raw_expr)
        return EquationCheckSummary(
            valid=res.valid,
            reason=res.reason,
            error_kind=res.error_kind or "",
        )

    def _rebuild_solution_graph(self) -> None:
        try:
            self._graph = self.engine.solve(self._problem)
        except Exception:
            self._graph = None

    # -- Hợp nhất đặc tả giữa SolutionGraph (CLIPSpy) và JSON ------------

    def _effective_vector_specs(self) -> List[VectorSpec]:
        specs: List[VectorSpec] = []
        seen: set[str] = set()
        if self._graph:
            for vn in self._graph.vectors:
                key = norm_label(vn.spec.label)
                if key not in seen:
                    specs.append(vn.spec)
                    seen.add(key)
        for sp in self._problem.vector_specs:
            key = norm_label(sp.label)
            if key not in seen:
                specs.append(sp)
                seen.add(key)
        return specs

    def _effective_answer(self) -> float:
        if self._graph and self._graph.derived_answer is not None:
            return self._graph.derived_answer
        return self._problem.answer

    def _kb_buggy_rules(self) -> List[BuggyRuleSpec]:
        """Chuyển các sự kiện `error-diagnosis` từ KB (`error_rules.clp`) sang `BuggyRuleSpec`."""
        if not self._graph or not self._graph.error_rules:
            return []
        return [
            BuggyRuleSpec(
                key=er.id,
                step_key=er.step_key,
                kind=er.kind,
                params={"needle": er.needle},
                message=er.message,
            )
            for er in self._graph.error_rules
        ]

    def _match_equation_buggy(
        self, raw_text: str, prob: ProblemData
    ) -> Optional[BuggyRuleSpec]:
        hit = super()._match_equation_buggy(raw_text, prob)
        if hit is not None:
            return hit
        for rule in self._kb_buggy_rules():
            if rule.kind == "eq_contains":
                needle = str(rule.params.get("needle", ""))
                if needle and pattern_matches(raw_text, needle):
                    return rule
        return None

    def _find_buggy_rule(
        self,
        snapshot: WorkspaceSnapshot,
        prob: ProblemData,
        invalid_equations: Optional[List[EquationEntry]] = None,
    ) -> Optional[BuggyRuleSpec]:
        eq_scope = (
            invalid_equations
            if invalid_equations is not None
            else list(snapshot.equations)
        )
        filtered_snap = WorkspaceSnapshot(
            vectors=snapshot.vectors,
            axes=snapshot.axes,
            variables=snapshot.variables,
            equations=eq_scope,
            answer_text=snapshot.answer_text,
            answer_unit=snapshot.answer_unit,
        )
        hit = super()._find_buggy_rule(filtered_snap, prob)
        if hit is not None:
            return hit
        for rule in self._kb_buggy_rules():
            if rule.kind == "eq_contains":
                needle = str(rule.params.get("needle", ""))
                if needle and any(
                    pattern_matches(e.raw_text, needle) for e in eq_scope
                ):
                    return rule
        return None

    def _check_equation_symbolic(self, raw_text: str) -> AlgebraCheckResult:
        """Kiểm tra phương trình bằng SymPy trên hệ phương trình CLIPSpy suy diễn."""
        if self._graph and self._graph.has_inferred_solution:
            givens_map = {g.name: g.value for g in self._problem.givens}
            units_map = {g.name: g.unit for g in self._problem.givens}
            return check_student_equation(
                student_raw=raw_text,
                canonical_eqs=self._graph.equation_expressions(),
                givens=givens_map,
                target=self._problem.target,
                angle_units=units_map,
                target_unit=self._problem.unit,
                check_dimensions=(self._problem.subject in ("physics", "chemistry")),
                subject=self._problem.subject,
            )
        # Fallback cho bài tập tùy chỉnh chưa có luật trong KB
        ok = self._equation_matches_patterns(raw_text, self._problem)
        return AlgebraCheckResult(
            valid=ok,
            reason=tr("tutor.eq_valid_pattern" if ok else "tutor.eq_invalid_pattern"),
            error_kind=None if ok else "wrong",
        )

    def _principle_for_equation(self, raw_text: str) -> Optional[str]:
        """Tìm ``principle-key`` của phương trình chuẩn tương đương với bài làm."""
        if not self._graph:
            return None
        for node in self._graph.equations:
            expr = node.expr or ""
            key = node.principle_key or ""
            if key and expr and equations_equivalent(raw_text, expr):
                return key
        return None

    def _check_single_vector_expert(self, vec: VectorEntry) -> tuple[bool, str]:
        specs = self._effective_vector_specs()
        if not specs:
            return True, tr("tutor.vec_ok", label=vec.label)
        for spec in specs:
            if norm_label(vec.label) == norm_label(spec.label):
                if vector_matches_spec(vec, spec):
                    return True, tr("tutor.vec_ok", label=vec.label)
                dir_hint = self._direction_text(spec.direction, spec.angle_deg)
                return False, tr("tutor.vec_bad_dir", label=vec.label, dir=dir_hint)
        return False, tr("tutor.vec_unknown_name", label=vec.label)

    # -- Chấm tức thời 1 entry (Instant mode) ----------------------------

    def evaluate_entry(
        self, entry: AnyEntry, snapshot: WorkspaceSnapshot
    ) -> TutorResponse:
        prob = self._problem
        updates: List[EntryUpdate] = []
        messages: List[FeedbackMessage] = []
        failed_step: Optional[str] = None

        if isinstance(entry, VectorEntry):
            ok, msg = self._check_single_vector_expert(entry)
            updates.append(
                EntryUpdate(
                    entry.entry_id,
                    EntryStatus.CORRECT if ok else EntryStatus.INCORRECT,
                    msg,
                )
            )
            messages.append(FeedbackMessage(msg, "correct" if ok else "error"))
            self.student.record(tr("tutor.skill.vectors"), ok)
            if not ok:
                failed_step = "vectors"

        elif isinstance(entry, EquationEntry):
            if not entry.raw_text.strip():
                updates.append(EntryUpdate(entry.entry_id, EntryStatus.UNKNOWN))
            else:
                res = self._check_equation_symbolic(entry.raw_text)
                if res.valid:
                    updates.append(
                        EntryUpdate(entry.entry_id, EntryStatus.CORRECT, res.reason)
                    )
                    messages.append(
                        FeedbackMessage(
                            tr("tutor.eq_line_feedback", line=entry.line_no, reason=res.reason),
                            "correct",
                        )
                    )
                    self.student.record(tr("tutor.skill.equation"), True)
                    self._record_principle(
                        self._principle_for_equation(entry.raw_text), True
                    )
                else:
                    bug = self._match_equation_buggy(entry.raw_text, prob)
                    err_msg = bug.message if bug is not None else res.reason
                    updates.append(
                        EntryUpdate(entry.entry_id, EntryStatus.INCORRECT, err_msg)
                    )
                    messages.append(
                        FeedbackMessage(
                            bug.message
                            if bug is not None
                            else tr("tutor.eq_line_feedback", line=entry.line_no, reason=res.reason),
                            "error",
                        )
                    )
                    self.student.record(tr("tutor.skill.equation"), False)
                    failed_step = "equation"

        elif isinstance(entry, AxesEntry):
            updates.append(EntryUpdate(entry.entry_id, EntryStatus.CORRECT))
            messages.append(
                FeedbackMessage(
                    tr(
                        "tutor.axes_set",
                        x=entry.x_label,
                        y=entry.y_label,
                        angle=f"{entry.angle_deg:g}",
                    ),
                    "info",
                )
            )

        elif isinstance(entry, VariableEntry):
            ok = bool(entry.symbol.strip())
            updates.append(
                EntryUpdate(
                    entry.entry_id,
                    EntryStatus.CORRECT if ok else EntryStatus.INCORRECT,
                )
            )

        score, solved = self._compute_expert_score(snapshot)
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

    # -- Chấm tổng thể (Template Method gọi `_evaluate_workspace`) -------

    def _evaluate_workspace(self, snapshot: WorkspaceSnapshot) -> TutorResponse:
        prob = self._problem
        self._attempts += 1
        updates: List[EntryUpdate] = []
        messages: List[FeedbackMessage] = []

        for vec in snapshot.vectors:
            ok, tip = self._check_single_vector_expert(vec)
            updates.append(
                EntryUpdate(
                    vec.entry_id,
                    EntryStatus.CORRECT if ok else EntryStatus.INCORRECT,
                    tip,
                )
            )

        eq_results: List[tuple[EquationEntry, AlgebraCheckResult]] = []
        for eq in snapshot.equations:
            if not eq.raw_text.strip():
                updates.append(EntryUpdate(eq.entry_id, EntryStatus.UNKNOWN))
                continue
            res = self._check_equation_symbolic(eq.raw_text)
            eq_results.append((eq, res))
            updates.append(
                EntryUpdate(
                    eq.entry_id,
                    EntryStatus.CORRECT if res.valid else EntryStatus.INCORRECT,
                    res.reason,
                )
            )

        for eq, res in eq_results:
            if res.valid:
                self._record_principle(self._principle_for_equation(eq.raw_text), True)

        for ax in snapshot.axes:
            updates.append(EntryUpdate(ax.entry_id, EntryStatus.CORRECT))
        for var in snapshot.variables:
            if var.is_given:
                updates.append(EntryUpdate(var.entry_id, EntryStatus.LOCKED))
            elif var.symbol.strip():
                updates.append(EntryUpdate(var.entry_id, EntryStatus.CORRECT))

        invalid_eqs = [eq for eq, res in eq_results if not res.valid]
        bug = self._find_buggy_rule(snapshot, prob, invalid_equations=invalid_eqs)
        if bug is not None:
            self._last_failed_step = bug.step_key
            self._record_step_skill(bug.step_key, False)
            score, _ = self._compute_expert_score(snapshot)
            messages.append(FeedbackMessage(bug.message, "error"))
            diag, action = self._build_diagnostic_and_action(
                stage_id=bug.step_key,
                error_kind=bug.kind or "wrong",
                evidence=bug.message,
                source="rule",
            )
            return TutorResponse(
                solved=False,
                score_percent=score,
                failed_step=bug.step_key,
                buggy_key=bug.key,
                entry_updates=updates,
                messages=messages,
                skills=self.student.snapshot(),
                diagnostic=diag,
                recommended_action=action,
            )

        req_vecs = [s for s in self._effective_vector_specs() if not s.optional]
        for spec in req_vecs:
            if not any(vector_matches_spec(v, spec) for v in snapshot.vectors):
                self._last_failed_step = "vectors"
                self._record_step_skill("vectors", False)
                score, _ = self._compute_expert_score(snapshot)
                dir_hint = self._direction_text(spec.direction, spec.angle_deg)
                msg = tr("tutor.vec_missing", label=spec.label, dir=dir_hint)
                messages.append(FeedbackMessage(msg, "error"))
                diag, action = self._build_diagnostic_and_action(
                    stage_id="represent",
                    error_kind="missing_vector",
                    evidence=msg,
                    source="rule",
                )
                return TutorResponse(
                    solved=False,
                    score_percent=score,
                    failed_step="vectors",
                    entry_updates=updates,
                    messages=messages,
                    skills=self.student.snapshot(),
                    diagnostic=diag,
                    recommended_action=action,
                )
        if req_vecs:
            self._record_step_skill("vectors", True)

        has_eq_req = bool(
            (self._graph and self._graph.has_inferred_solution)
            or prob.equation_patterns
            or prob.equation_required_tokens
        )
        if has_eq_req:
            if not eq_results:
                self._last_failed_step = "equation"
                self._record_step_skill("equation", False)
                score, _ = self._compute_expert_score(snapshot)
                msg = tr("tutor.eq_missing")
                messages.append(FeedbackMessage(msg, "error"))
                diag, action = self._build_diagnostic_and_action(
                    stage_id="solve",
                    error_kind="eq_missing",
                    evidence=msg,
                )
                return TutorResponse(
                    solved=False,
                    score_percent=score,
                    failed_step="equation",
                    entry_updates=updates,
                    messages=messages,
                    skills=self.student.snapshot(),
                    diagnostic=diag,
                    recommended_action=action,
                )
            if not any(res.valid for _, res in eq_results):
                self._last_failed_step = "equation"
                self._record_step_skill("equation", False)
                score, _ = self._compute_expert_score(snapshot)
                diag_res = next(
                    (
                        r
                        for _, r in eq_results
                        if r.error_kind
                        in (
                            "dim_add",
                            "dim_eq",
                            "dim_trig",
                            "trig_swap",
                            "sign_error",
                            "trivial",
                            "syntax",
                        )
                    ),
                    eq_results[0][1],
                )
                messages.append(FeedbackMessage(diag_res.reason, "error"))
                diag, action = self._build_diagnostic_and_action(
                    stage_id="solve",
                    error_kind=diag_res.error_kind or "wrong",
                    evidence=diag_res.reason,
                )
                return TutorResponse(
                    solved=False,
                    score_percent=score,
                    failed_step="equation",
                    entry_updates=updates,
                    messages=messages,
                    skills=self.student.snapshot(),
                    diagnostic=diag,
                    recommended_action=action,
                )
            self._record_step_skill("equation", True)

        expected_ans = self._effective_answer()
        qty_res = parse_quantity_answer(snapshot.answer_text, prob.unit)
        if not qty_res.ok or qty_res.value_in_expected_unit is None:
            self._last_failed_step = "answer"
            self._record_step_skill("answer", False)
            score, _ = self._compute_expert_score(snapshot)
            messages.append(FeedbackMessage(qty_res.message, "error"))
            err_code = "unit_mismatch" if qty_res.error_kind == "unit_mismatch" else "ans_missing"
            diag, action = self._build_diagnostic_and_action(
                stage_id="verify",
                error_kind=err_code,
                evidence=qty_res.message,
            )
            return TutorResponse(
                solved=False,
                score_percent=score,
                failed_step="answer",
                entry_updates=updates,
                messages=messages,
                skills=self.student.snapshot(),
                diagnostic=diag,
                recommended_action=action,
            )
        ans_val = qty_res.value_in_expected_unit
        if abs(ans_val - expected_ans) > prob.tolerance:
            self._last_failed_step = "answer"
            self._record_step_skill("answer", False)
            score, _ = self._compute_expert_score(snapshot)
            msg = tr("tutor.ans_wrong")
            messages.append(FeedbackMessage(msg, "error"))
            diag, action = self._build_diagnostic_and_action(
                stage_id="verify",
                error_kind="ans_wrong",
                evidence=msg,
            )
            return TutorResponse(
                solved=False,
                score_percent=score,
                failed_step="answer",
                entry_updates=updates,
                messages=messages,
                skills=self.student.snapshot(),
                diagnostic=diag,
                recommended_action=action,
            )

        self._record_step_skill("answer", True)
        self._last_failed_step = None
        if qty_res.converted and qty_res.raw_value is not None:
            messages.append(
                FeedbackMessage(
                    tr(
                        "unit.converted_note",
                        raw=f"{qty_res.raw_value:g}",
                        entered=qty_res.entered_unit,
                        converted=f"{ans_val:.4g}",
                        expected=prob.unit,
                    ),
                    "info",
                )
            )
        messages.append(
            FeedbackMessage(
                tr(
                    "tutor.solved",
                    target=prob.target,
                    ans=f"{expected_ans:.4g}",
                    unit=prob.unit,
                ),
                "correct",
            )
        )
        _diag, action = self._build_diagnostic_and_action(
            stage_id="verify", solved=True
        )
        return TutorResponse(
            solved=True,
            score_percent=100,
            failed_step=None,
            entry_updates=updates,
            messages=messages,
            skills=self.student.snapshot(),
            recommended_action=action,
        )

    # -- Gợi ý theo SolutionGraph (tự dịch VI/EN qua i18n keys) ----------

    def _detect_next_step(
        self, snapshot: WorkspaceSnapshot, prob: ProblemData
    ) -> Optional[str]:
        if self._last_failed_step:
            return self._last_failed_step
        for spec in self._effective_vector_specs():
            if not spec.optional and not any(
                vector_matches_spec(v, spec) for v in snapshot.vectors
            ):
                return "vectors"
        has_eq = bool(
            (self._graph and self._graph.has_inferred_solution)
            or prob.equation_patterns
            or prob.equation_required_tokens
        )
        if has_eq and not any(
            self._check_equation_symbolic(e.raw_text).valid
            for e in snapshot.equations
            if e.raw_text.strip()
        ):
            return "equation"
        return "answer"

    def _is_workspace_solved(self, snapshot: WorkspaceSnapshot) -> bool:
        _, solved = self._compute_expert_score(snapshot)
        return solved

    def request_hint(self, snapshot: WorkspaceSnapshot) -> HintResponse:
        if self._is_workspace_solved(snapshot):
            return HintResponse(
                step_key=None,
                level=0,
                max_level=0,
                text=tr("tutor.hint_already_solved"),
                exhausted=True,
            )
        if self._graph and self._graph.has_inferred_solution:
            req_vecs = [vn for vn in self._graph.vectors if not vn.spec.optional]
            for vn in req_vecs:
                if not any(vector_matches_spec(v, vn.spec) for v in snapshot.vectors):
                    if vn.hints:
                        return self._deliver_hint(
                            f"kb_vec_{vn.spec.label}",
                            tr("tutor.hint_vec_title", label=vn.spec.label),
                            vn.hints,
                        )
            non_empty = [e for e in snapshot.equations if e.raw_text.strip()]
            if not any(self._check_equation_symbolic(e.raw_text).valid for e in non_empty):
                eq_node = next(
                    (en for en in reversed(self._graph.equations) if en.hints),
                    None,
                )
                if eq_node is not None:
                    return self._deliver_hint(
                        f"kb_eq_{eq_node.id}", eq_node.principle, eq_node.hints
                    )
        return super().request_hint(snapshot)

    def _compute_expert_score(self, snapshot: WorkspaceSnapshot) -> tuple[int, bool]:
        total = 0
        passed = 0

        req_vecs = [s for s in self._effective_vector_specs() if not s.optional]
        if req_vecs:
            total += 1
            if all(
                any(vector_matches_spec(v, s) for v in snapshot.vectors)
                for s in req_vecs
            ):
                passed += 1

        has_eq = bool(
            (self._graph and self._graph.has_inferred_solution)
            or self._problem.equation_patterns
            or self._problem.equation_required_tokens
        )
        if has_eq:
            total += 1
            if any(
                self._check_equation_symbolic(e.raw_text).valid
                for e in snapshot.equations
                if e.raw_text.strip()
            ):
                passed += 1

        total += 1
        qty_res = parse_quantity_answer(snapshot.answer_text, self._problem.unit)
        expected = self._effective_answer()
        if (
            qty_res.ok
            and qty_res.value_in_expected_unit is not None
            and abs(qty_res.value_in_expected_unit - expected) <= self._problem.tolerance
        ):
            passed += 1

        if total == 0:
            return 0, False
        return int(round(100.0 * passed / total)), passed == total

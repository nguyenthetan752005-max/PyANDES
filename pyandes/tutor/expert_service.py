# -*- coding: utf-8 -*-
"""ExpertTutorService — Gia sư dựa trên Hệ chuyên gia CLIPSpy + Đại số ký hiệu SymPy.

Cài đặt cùng hợp đồng `ITutorService` với `LocalTutorService`, nên cắm trực tiếp vào
`MainWindow` mà không phải sửa một dòng giao diện nào.
"""
from __future__ import annotations

from typing import Dict, List, Optional

from ..core.i18n import i18n, tr
from ..core.protocol import AnyEntry, EntryUpdate, FeedbackMessage, HintResponse, TutorResponse
from ..core.units import parse_quantity_answer
from ..core.schemas import (
    AxesEntry,
    EntryStatus,
    EquationEntry,
    ProblemData,
    VariableEntry,
    VectorEntry,
    VectorSpec,
    WorkspaceSnapshot,
    norm_label,
    parse_number,
    vector_matches_spec,
)
from ..engine.algebra import AlgebraCheckResult, check_student_equation
from ..engine.inference import ClipsInferenceEngine
from ..engine.solution_graph import SolutionGraph
from ..storage.problem_repo import ProblemRepository
from .service import LocalTutorService


class ExpertTutorService(LocalTutorService):
    """Bộ gia sư thông minh kết hợp CLIPSpy (suy luận luật) + SymPy (đại số ký hiệu)."""

    def __init__(
        self,
        repo: ProblemRepository,
        inference_engine: ClipsInferenceEngine | None = None,
    ) -> None:
        self.engine = inference_engine or ClipsInferenceEngine()
        self._graph: Optional[SolutionGraph] = None
        super().__init__(repo)
        self._rebuild_solution_graph()

    def open_problem(self, problem_id: str) -> ProblemData:
        prob = super().open_problem(problem_id)
        self._rebuild_solution_graph()
        return prob

    def reload_problems(self) -> None:
        super().reload_problems()
        self._rebuild_solution_graph()

    def solution_graph(self) -> Optional[SolutionGraph]:
        return self._graph

    def _rebuild_solution_graph(self) -> None:
        try:
            self._graph = self.engine.solve(self._problem)
        except Exception:
            self._graph = None

    # -- Helper lấy đặc tả hợp nhất giữa SolutionGraph (CLIPSpy) và JSON --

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
            )
        # Fallback cho bài tập tùy chỉnh chưa có luật trong KB
        ok = self._equation_matches(raw_text, self._problem)
        return AlgebraCheckResult(
            valid=ok,
            reason=(
                "Phương trình khớp với mẫu bài tập."
                if ok
                else "Phương trình chưa đúng với mô hình bài toán."
            ),
            error_kind=None if ok else "wrong",
        )

    def _check_single_vector_expert(self, vec: VectorEntry) -> tuple[bool, str]:
        specs = self._effective_vector_specs()
        if not specs:
            return True, tr("tutor.vec_ok", label=vec.label)
        for spec in specs:
            if norm_label(vec.label) == norm_label(spec.label):
                if vector_matches_spec(vec, spec):
                    return True, tr("tutor.vec_ok", label=vec.label)
                dir_hint = self._direction_vi(spec.direction, spec.angle_deg)
                return False, tr("tutor.vec_bad_dir", label=vec.label, dir=dir_hint)
        return False, tr("tutor.vec_unknown_name", label=vec.label)

    # -- Ghi đè chấm tức thời (Instant mode) -----------------------------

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
            self.student.record("Biểu diễn lực/vectơ", ok)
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
                    self.student.record("Lập phương trình", False)
                    failed_step = "equation"
                else:
                    res = self._check_equation_symbolic(entry.raw_text)
                    updates.append(
                        EntryUpdate(
                            entry.entry_id,
                            EntryStatus.CORRECT if res.valid else EntryStatus.INCORRECT,
                            res.reason,
                        )
                    )
                    messages.append(
                        FeedbackMessage(
                            tr("tutor.eq_line_feedback", line=entry.line_no, reason=res.reason),
                            "correct" if res.valid else "error",
                        )
                    )
                    self.student.record(tr("tutor.skill.equation"), res.valid)
                    if not res.valid:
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

    # -- Ghi đè chấm tổng thể (Manual Check — mặc định) ------------------

    def _evaluate_workspace(self, snapshot: WorkspaceSnapshot) -> TutorResponse:
        prob = self._problem
        self._attempts += 1
        updates: List[EntryUpdate] = []
        messages: List[FeedbackMessage] = []

        # 1) Chấm từng vectơ theo SolutionGraph (CLIPSpy)
        for vec in snapshot.vectors:
            ok, tip = self._check_single_vector_expert(vec)
            updates.append(
                EntryUpdate(
                    vec.entry_id,
                    EntryStatus.CORRECT if ok else EntryStatus.INCORRECT,
                    tip,
                )
            )

        # 2) Chấm từng phương trình bằng SymPy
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

        for ax in snapshot.axes:
            updates.append(EntryUpdate(ax.entry_id, EntryStatus.CORRECT))
        for var in snapshot.variables:
            if var.is_given:
                updates.append(EntryUpdate(var.entry_id, EntryStatus.LOCKED))
            elif var.symbol.strip():
                updates.append(EntryUpdate(var.entry_id, EntryStatus.CORRECT))

        # 3) Ưu tiên Buggy Rules khai báo trong bài
        bug = self._find_buggy_rule(snapshot, prob)
        if bug is not None:
            self._last_failed_step = bug.step_key
            self._record_step_skill(bug.step_key, False)
            score, _ = self._compute_expert_score(snapshot)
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

        # 4) Kiểm tra vectơ bắt buộc từ CLIPSpy + JSON
        req_vecs = [s for s in self._effective_vector_specs() if not s.optional]
        for spec in req_vecs:
            if not any(vector_matches_spec(v, spec) for v in snapshot.vectors):
                self._last_failed_step = "vectors"
                self._record_step_skill("vectors", False)
                score, _ = self._compute_expert_score(snapshot)
                dir_hint = self._direction_vi(spec.direction, spec.angle_deg)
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
        if req_vecs:
            self._record_step_skill("vectors", True)

        # 5) Kiểm tra phương trình qua SymPy + phản hồi chẩn đoán lỗi đại số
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
                messages.append(FeedbackMessage(tr("tutor.eq_missing"), "error"))
                return TutorResponse(
                    solved=False,
                    score_percent=score,
                    failed_step="equation",
                    entry_updates=updates,
                    messages=messages,
                    skills=self.student.snapshot(),
                )
            if not any(res.valid for _, res in eq_results):
                self._last_failed_step = "equation"
                self._record_step_skill("equation", False)
                score, _ = self._compute_expert_score(snapshot)
                # Lấy chẩn đoán cụ thể nhất (thứ nguyên / lượng giác / dấu / cú pháp)
                diag = next(
                    (
                        r.reason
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
                    eq_results[0][1].reason,
                )
                messages.append(FeedbackMessage(diag, "error"))
                return TutorResponse(
                    solved=False,
                    score_percent=score,
                    failed_step="equation",
                    entry_updates=updates,
                    messages=messages,
                    skills=self.student.snapshot(),
                )
            self._record_step_skill("equation", True)

        # 6) Kiểm tra đáp số kèm quy đổi & kiểm tra thứ nguyên đơn vị
        expected_ans = self._effective_answer()
        qty_res = parse_quantity_answer(snapshot.answer_text, prob.unit)
        if not qty_res.ok or qty_res.value_in_expected_unit is None:
            self._last_failed_step = "answer"
            self._record_step_skill("answer", False)
            score, _ = self._compute_expert_score(snapshot)
            messages.append(FeedbackMessage(qty_res.message, "error"))
            return TutorResponse(
                solved=False,
                score_percent=score,
                failed_step="answer",
                entry_updates=updates,
                messages=messages,
                skills=self.student.snapshot(),
            )
        ans_val = qty_res.value_in_expected_unit
        if abs(ans_val - expected_ans) > prob.tolerance:
            self._last_failed_step = "answer"
            self._record_step_skill("answer", False)
            score, _ = self._compute_expert_score(snapshot)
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
        return TutorResponse(
            solved=True,
            score_percent=100,
            failed_step=None,
            entry_updates=updates,
            messages=messages,
            skills=self.student.snapshot(),
        )

    # -- Gợi ý theo SolutionGraph (CLIPSpy) ------------------------------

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
        # Nếu đang ở ngôn ngữ không phải 'vi' (vd 'en') và đề bài có bản dịch steps,
        # ưu tiên lấy gợi ý đã dịch đúng ngôn ngữ hiện tại.
        if i18n.language() != "vi" and self._problem.i18n.get(i18n.language(), {}).get("steps"):
            return super().request_hint(snapshot)
        if self._graph and self._graph.has_inferred_solution:
            # Ưu tiên gợi ý từ các nút chưa hoàn thành trên SolutionGraph
            req_vecs = [vn for vn in self._graph.vectors if not vn.spec.optional]
            for vn in req_vecs:
                if not any(vector_matches_spec(v, vn.spec) for v in snapshot.vectors):
                    if vn.hints:
                        return self._deliver_hint(
                            f"kb_vec_{vn.spec.label}", f"Vectơ {vn.spec.label}", vn.hints
                        )
            non_empty = [e for e in snapshot.equations if e.raw_text.strip()]
            if not any(self._check_equation_symbolic(e.raw_text).valid for e in non_empty):
                # Lấy phương trình chính (nút cuối chứa biến mục tiêu)
                eq_node = next(
                    (
                        en
                        for en in reversed(self._graph.equations)
                        if en.hints
                    ),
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


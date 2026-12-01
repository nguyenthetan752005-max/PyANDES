# -*- coding: utf-8 -*-
"""LocalTutorService — Bộ gia sư chạy cục bộ cài đặt chuẩn ITutorService.

Hỗ trợ cả 2 chế độ:
- Manual Check (mặc định): chấm tổng thể khi bấm nút Kiểm tra (`check_workspace`).
- Instant Check (tùy chọn trong Tuỳ chọn): chấm tức thời từng đối tượng ngay khi
  vẽ vectơ / thêm biến / nhập dòng phương trình (`evaluate_entry`).

Sau này khi hoàn thiện engine CLIPSpy + SymPy, chỉ cần tạo `ExpertTutorService`
cài đặt đúng `ITutorService` và cắm vào `MainWindow` mà không cần sửa UI.
"""
from __future__ import annotations

from typing import Dict, List, Optional

from ..core.i18n import i18n, tr
from ..core.protocol import (
    AnyEntry,
    EntryUpdate,
    FeedbackMessage,
    HintResponse,
    ProblemSummary,
    TutorResponse,
)
from ..core.schemas import (
    AxesEntry,
    BuggyRuleSpec,
    EntryStatus,
    EquationEntry,
    ProblemData,
    StepSpec,
    VariableEntry,
    VectorEntry,
    WorkspaceSnapshot,
    norm_equation,
    norm_label,
    parse_number,
    vector_matches_spec,
)
from ..storage.problem_repo import ProblemRepository


class StudentModel:
    """Theo dõi mức nắm kỹ năng theo từng bước giải (làm mượt Laplace)."""

    def __init__(self) -> None:
        self._stats: Dict[str, List[int]] = {}  # skill -> [attempts, correct, hints]

    def _row(self, skill: str) -> List[int]:
        return self._stats.setdefault(skill, [0, 0, 0])

    def record(self, skill: str, correct: bool) -> None:
        row = self._row(skill)
        row[0] += 1
        if correct:
            row[1] += 1

    def record_hint(self, skill: str) -> None:
        self._row(skill)[2] += 1

    def mastery(self, skill: str) -> float:
        attempts, correct, _ = self._row(skill)
        return (correct + 1.0) / (attempts + 2.0)

    def snapshot(self) -> Dict[str, float]:
        return {k: self.mastery(k) for k in self._stats}

    def reset(self) -> None:
        self._stats.clear()


class LocalTutorService:
    """Bộ gia sư cục bộ dựa trên dữ liệu bài tập JSON."""

    def __init__(self, repo: ProblemRepository) -> None:
        self.repo = repo
        self.student = StudentModel()
        self._problem: ProblemData = self._first_problem()
        self._hint_levels: Dict[str, int] = {}
        self._hints_used = 0
        self._attempts = 0
        self._last_failed_step: Optional[str] = None
        self._last_checked_fp: Optional[tuple] = None
        self._last_checked_response: Optional[TutorResponse] = None
        self._duplicate_check_count = 0

    def _first_problem(self) -> ProblemData:
        summaries = self.repo.list_summaries()
        if not summaries:
            raise RuntimeError("Không có bài tập JSON nào trong thư mục data/problems.")
        return self.repo.get(summaries[0].id)

    # -- ITutorService ---------------------------------------------------

    def list_problems(self) -> List[ProblemSummary]:
        return self.repo.list_summaries()

    def reload_problems(self) -> None:
        self.repo.reload()
        self._problem = self.repo.get(self._problem.id)

    def open_problem(self, problem_id: str) -> ProblemData:
        self._problem = self.repo.get(problem_id)
        self.reset_session()
        return self._problem

    def current_problem(self) -> ProblemData:
        return self._problem

    def reset_session(self) -> None:
        self.student.reset()
        self._hint_levels.clear()
        self._hints_used = 0
        self._attempts = 0
        self._last_failed_step = None
        self._last_checked_fp = None
        self._last_checked_response = None
        self._duplicate_check_count = 0

    def current_skills(self) -> Dict[str, float]:
        return self.student.snapshot()

    def hints_used(self) -> int:
        return self._hints_used

    def attempts_count(self) -> int:
        return self._attempts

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
                    ok = self._equation_matches(entry.raw_text, prob)
                    status = EntryStatus.CORRECT if ok else EntryStatus.INCORRECT
                    msg = (
                        f"Phương trình dòng {entry.line_no} hợp lệ: {entry.raw_text}"
                        if ok
                        else f"Phương trình dòng {entry.line_no} chưa khớp với mô hình bài toán."
                    )
                    updates.append(EntryUpdate(entry.entry_id, status, msg))
                    messages.append(FeedbackMessage(msg, "correct" if ok else "error"))
                    self.student.record("Lập phương trình", ok)
                    if not ok:
                        failed_step = "equation"

        elif isinstance(entry, AxesEntry):
            updates.append(
                EntryUpdate(
                    entry.entry_id,
                    EntryStatus.CORRECT,
                    f"Đã đặt hệ trục ({entry.x_label}, {entry.y_label}) góc {entry.angle_deg:g}°.",
                )
            )
            messages.append(
                FeedbackMessage(
                    f"Đã thiết lập hệ trục ({entry.x_label}, {entry.y_label}) nghiêng {entry.angle_deg:g}°.",
                    "info",
                )
            )

        elif isinstance(entry, VariableEntry):
            ok = bool(entry.symbol.strip())
            status = EntryStatus.CORRECT if ok else EntryStatus.INCORRECT
            updates.append(EntryUpdate(entry.entry_id, status))
            if ok:
                messages.append(
                    FeedbackMessage(f"Đã khai báo biến '{entry.symbol}'.", "info")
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

    # -- Chấm tổng thể (mặc định: khi bấm nút Kiểm tra) ------------------

    def check_workspace(self, snapshot: WorkspaceSnapshot) -> TutorResponse:
        """Template Method: chặn chấm trùng cùng đầu vào, sau đó gọi `_evaluate_workspace`."""
        fp = (i18n.language(), snapshot.fingerprint())
        if (
            self._last_checked_fp is not None
            and fp == self._last_checked_fp
            and self._last_checked_response is not None
        ):
            self._duplicate_check_count += 1
            prev = self._last_checked_response
            notice_key = (
                "tutor.check_unchanged_solved"
                if prev.solved
                else "tutor.check_unchanged"
            )
            msgs = (
                [FeedbackMessage(tr(notice_key), "info")]
                if self._duplicate_check_count == 1
                else []
            )
            return TutorResponse(
                solved=prev.solved,
                score_percent=prev.score_percent,
                failed_step=prev.failed_step,
                buggy_key=prev.buggy_key,
                entry_updates=list(prev.entry_updates),
                messages=msgs,
                skills=self.student.snapshot(),
                duplicate_submission=True,
            )

        self._duplicate_check_count = 0
        resp = self._evaluate_workspace(snapshot)
        self._last_checked_fp = fp
        self._last_checked_response = resp
        return resp

    def _evaluate_workspace(self, snapshot: WorkspaceSnapshot) -> TutorResponse:
        prob = self._problem
        self._attempts += 1
        updates: List[EntryUpdate] = []
        messages: List[FeedbackMessage] = []

        # 1) Cập nhật trạng thái màu cho từng vectơ & phương trình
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
            ok = self._equation_matches(eq.raw_text, prob)
            updates.append(
                EntryUpdate(
                    eq.entry_id,
                    EntryStatus.CORRECT if ok else EntryStatus.INCORRECT,
                    "Phương trình hợp lệ" if ok else "Phương trình chưa đúng",
                )
            )

        for ax in snapshot.axes:
            updates.append(EntryUpdate(ax.entry_id, EntryStatus.CORRECT))

        for var in snapshot.variables:
            if var.is_given:
                updates.append(EntryUpdate(var.entry_id, EntryStatus.LOCKED))
            elif var.symbol.strip():
                updates.append(EntryUpdate(var.entry_id, EntryStatus.CORRECT))

        # 2) Ưu tiên kiểm tra luật hiểu sai phổ biến (Buggy Rules)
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

        # 3) Kiểm tra vectơ bắt buộc
        for spec in prob.vector_specs:
            if spec.optional:
                continue
            if not any(vector_matches_spec(v, spec) for v in snapshot.vectors):
                self._last_failed_step = "vectors"
                self._record_step_skill("vectors", False)
                score, _ = self._compute_score(snapshot, prob)
                dir_hint = self._direction_vi(spec.direction, spec.angle_deg)
                messages.append(
                    FeedbackMessage(
                        f"Sơ đồ vectơ chưa đủ/chưa đúng: cần vectơ '{spec.label}'{dir_hint}.",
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

        # 4) Kiểm tra phương trình
        has_eq_req = bool(prob.equation_patterns or prob.equation_required_tokens)
        if has_eq_req:
            non_empty = [e for e in snapshot.equations if e.raw_text.strip()]
            if not non_empty:
                self._last_failed_step = "equation"
                self._record_step_skill("equation", False)
                score, _ = self._compute_score(snapshot, prob)
                messages.append(
                    FeedbackMessage(
                        "Chưa có phương trình nào trong khung phương trình hoặc trên canvas.",
                        "error",
                    )
                )
                return TutorResponse(
                    solved=False,
                    score_percent=score,
                    failed_step="equation",
                    entry_updates=updates,
                    messages=messages,
                    skills=self.student.snapshot(),
                )
            if not any(self._equation_matches(e.raw_text, prob) for e in non_empty):
                self._last_failed_step = "equation"
                self._record_step_skill("equation", False)
                score, _ = self._compute_score(snapshot, prob)
                messages.append(
                    FeedbackMessage(
                        "Phương trình chưa đúng. Hãy kiểm tra lại định luật Vật lý và ký hiệu biến.",
                        "error",
                    )
                )
                return TutorResponse(
                    solved=False,
                    score_percent=score,
                    failed_step="equation",
                    entry_updates=updates,
                    messages=messages,
                    skills=self.student.snapshot(),
                )
            self._record_step_skill("equation", True)

        # 5) Kiểm tra đáp án số
        ans_val = parse_number(snapshot.answer_text)
        if ans_val is None:
            self._last_failed_step = "answer"
            self._record_step_skill("answer", False)
            score, _ = self._compute_score(snapshot, prob)
            messages.append(FeedbackMessage("Chưa nhập đáp án số hợp lệ.", "error"))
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
            messages.append(
                FeedbackMessage(
                    "Đáp án số chưa chính xác. Hãy kiểm tra lại phép tính và đơn vị.",
                    "error",
                )
            )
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
                f"Chính xác! {prob.target} = {prob.answer:g} {prob.unit}. Hoàn thành bài tập!",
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

    # -- Hệ thống gợi ý nhiều mức (Next-Step Help) -----------------------

    def _is_workspace_solved(self, snapshot: WorkspaceSnapshot) -> bool:
        _, solved = self._compute_score(snapshot, self._problem)
        return solved

    def _deliver_hint(
        self, key: str, title: str, hints: List[str]
    ) -> HintResponse:
        """Cấp gợi ý theo từng mức (1..N) và dừng sạch khi đã hết gợi ý của bước này."""
        if not hints:
            return HintResponse(
                step_key=key,
                level=0,
                max_level=0,
                text=tr("tutor.hint_empty"),
                exhausted=True,
            )

        shown = self._hint_levels.get(key, 0)
        total = len(hints)
        if shown >= total:
            return HintResponse(
                step_key=key,
                level=total,
                max_level=total,
                text=tr("tutor.hint_exhausted", title=title, max=total),
                exhausted=True,
            )

        self._hint_levels[key] = shown + 1
        self._hints_used += 1
        self.student.record_hint(title)
        return HintResponse(
            step_key=key,
            level=shown + 1,
            max_level=total,
            text=tr(
                "tutor.hint_prefix",
                cur=shown + 1,
                max=total,
                title=title,
                text=hints[shown],
            ),
            exhausted=False,
        )

    def request_hint(self, snapshot: WorkspaceSnapshot) -> HintResponse:
        prob = self._problem
        if self._is_workspace_solved(snapshot):
            return HintResponse(
                step_key=None,
                level=0,
                max_level=0,
                text=tr("tutor.hint_already_solved"),
                exhausted=True,
            )

        step_key = self._detect_next_step(snapshot, prob)
        step = self._find_step(prob, step_key)
        if step is None:
            return HintResponse(
                step_key=None,
                level=0,
                max_level=0,
                text=tr("tutor.hint_empty"),
                exhausted=True,
            )

        return self._deliver_hint(step.key, step.title, step.hints)

    # -- Hàm nội bộ ------------------------------------------------------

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
            self._equation_matches(e.raw_text, prob) for e in snapshot.equations
        ):
            return "equation"
        return "answer"

    @staticmethod
    def _find_step(prob: ProblemData, key: Optional[str]) -> Optional[StepSpec]:
        steps = prob.get_steps(i18n.language())
        if key:
            for s in steps:
                if s.key == key:
                    return s
        return steps[0] if steps else None

    def _record_step_skill(self, step_key: str, ok: bool) -> None:
        step = self._find_step(self._problem, step_key)
        label = step.title if step else step_key
        self.student.record(label, ok)

    def _check_single_vector(
        self, vec: VectorEntry, prob: ProblemData
    ) -> tuple[bool, str]:
        if not prob.vector_specs:
            return True, f"Đã vẽ vectơ '{vec.label}'."
        for spec in prob.vector_specs:
            if norm_label(vec.label) == norm_label(spec.label):
                if vector_matches_spec(vec, spec):
                    return True, f"Vectơ '{vec.label}' đúng phương chiều."
                dir_hint = self._direction_vi(spec.direction, spec.angle_deg)
                return False, f"Vectơ '{vec.label}' chưa đúng hướng/độ lớn (cần{dir_hint})."
        return (
            False,
            f"Tên vectơ '{vec.label}' chưa khớp với đại lượng cần biểu diễn trong bài.",
        )

    @staticmethod
    def _equation_matches(raw_text: str, prob: ProblemData) -> bool:
        norm = norm_equation(raw_text)
        if not norm:
            return False
        if norm in {norm_equation(p) for p in prob.equation_patterns}:
            return True
        if prob.equation_required_tokens:
            return all(tok.lower() in norm for tok in prob.equation_required_tokens)
        return False

    def _match_equation_buggy(
        self, raw_text: str, prob: ProblemData
    ) -> Optional[BuggyRuleSpec]:
        norm = norm_equation(raw_text)
        for rule in prob.get_buggy_rules(i18n.language()):
            if rule.kind == "eq_contains":
                needle = norm_equation(str(rule.params.get("needle", "")))
                if needle and needle in norm:
                    return rule
        return None

    def _find_buggy_rule(
        self, snapshot: WorkspaceSnapshot, prob: ProblemData
    ) -> Optional[BuggyRuleSpec]:
        ans_val = parse_number(snapshot.answer_text)
        for rule in prob.get_buggy_rules(i18n.language()):
            if rule.kind == "answer_near" and ans_val is not None:
                val = float(rule.params.get("value", 0.0))
                tol = float(rule.params.get("tol", 0.2))
                if abs(ans_val - val) <= tol:
                    return rule
            elif rule.kind == "eq_contains":
                needle = norm_equation(str(rule.params.get("needle", "")))
                if needle and any(
                    needle in norm_equation(e.raw_text) for e in snapshot.equations
                ):
                    return rule
            elif rule.kind == "vector_direction":
                target_lbl = norm_label(str(rule.params.get("label", "")))
                wrong_dir = str(rule.params.get("wrong_direction", "")).lower()
                same = [
                    v for v in snapshot.vectors if norm_label(v.label) == target_lbl
                ]
                if same and self._all_in_direction(same, wrong_dir):
                    return rule
        return None

    @staticmethod
    def _all_in_direction(vectors: List[VectorEntry], direction: str) -> bool:
        if direction == "left":
            return all(v.dx < -5 for v in vectors)
        if direction == "right":
            return all(v.dx > 5 for v in vectors)
        if direction == "up":
            return all(v.dy < -5 for v in vectors)
        if direction == "down":
            return all(v.dy > 5 for v in vectors)
        return False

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
                self._equation_matches(e.raw_text, prob) for e in snapshot.equations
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

    @staticmethod
    def _direction_vi(direction: str, angle_deg: Optional[float]) -> str:
        d = (direction or "any").lower()
        if d in ("right", "left", "up", "down"):
            return tr(f"dir.{d}")
        if d == "angle" and angle_deg is not None:
            return tr("dir.angle", angle=f"{angle_deg:g}")
        return ""


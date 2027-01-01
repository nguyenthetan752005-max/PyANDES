# -*- coding: utf-8 -*-
"""Lớp nền dùng chung cho các bộ gia sư (`BaseTutorService` & `StudentModel`).

Tách riêng theo nguyên lý LSP & Composition để `LocalTutorService` và
`ExpertTutorService` là hai lớp anh em độc lập (tránh Fragile Base Class),
cùng chia sẻ vòng đời phiên học, gợi ý có giới hạn (`_deliver_hint`),
chống chấm trùng (`check_workspace` Template Method) và nhận diện `buggy_rules`.
"""
from __future__ import annotations

from abc import ABC, abstractmethod
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional
from uuid import uuid4

from ..core.i18n import i18n, tr
from ..core.protocol import (
    AnyEntry,
    DialogueResponse,
    DialogueTurn,
    EquationCheckSummary,
    FeedbackMessage,
    HintResponse,
    ProblemSummary,
    TutorResponse,
)
from ..core.schemas import (
    BuggyRuleSpec,
    EvidenceType,
    KnowledgeEvidence,
    ProblemData,
    StepSpec,
    VectorEntry,
    WorkspaceSnapshot,
    norm_equation,
    norm_label,
    parse_number,
)
from ..engine.error_matching import pattern_matches
from ..storage.problem_repo import ProblemRepository
from ..storage.student_repo import StudentRepository
from .bkt import BayesianKnowledgeTracing, StudentModel
from .socratic import (
    DialogueContext,
    IConversationalAdvisor,
    RuleBasedSocraticAdvisor,
)


class BaseTutorService(ABC):
    """Lớp nền chung cho mọi dịch vụ gia sư cài đặt `ITutorService` & `IInspectableTutor`."""

    def __init__(
        self,
        repo: ProblemRepository,
        advisor: Optional[IConversationalAdvisor] = None,
        student_repo: Optional[StudentRepository] = None,
        student_id: str = "default",
    ) -> None:
        self.repo = repo
        self.student_repo = student_repo
        self.student_id = student_id
        self._session_id = str(uuid4())
        self.student = StudentModel()
        self.principle_model = BayesianKnowledgeTracing()
        if self.student_repo is not None:
            self.principle_model.load_snapshot(
                self.student_repo.load_mastery(self.student_id)
            )
        self.advisor: IConversationalAdvisor = advisor or RuleBasedSocraticAdvisor()
        self._problem: ProblemData = self._first_problem()
        self._hint_levels: Dict[str, int] = {}
        self._hints_used = 0
        self._attempts = 0
        self._last_failed_step: Optional[str] = None
        self._last_checked_fp: Optional[tuple] = None
        self._last_checked_response: Optional[TutorResponse] = None
        self._duplicate_check_count = 0
        self._dialogue_history: List[DialogueTurn] = []

    def _first_problem(self) -> ProblemData:
        summaries = self.repo.list_summaries()
        if not summaries:
            raise RuntimeError("No JSON problem files found in data/problems.")
        for s in summaries:
            if s.id == "fma":
                return self.repo.get(s.id)
        return self.repo.get(summaries[0].id)

    # -- Vòng đời phiên làm bài (ITutorService) --------------------------

    def list_problems(self) -> List[ProblemSummary]:
        return self.repo.list_summaries()

    def reload_problems(self) -> None:
        self.repo.reload()
        try:
            self._problem = self.repo.get(self._problem.id)
        except KeyError:
            self._problem = self._first_problem()

    def open_problem(self, problem_id: str) -> ProblemData:
        self._problem = self.repo.get(problem_id)
        self.reset_session()
        return self._problem

    def current_problem(self) -> ProblemData:
        return self._problem

    def reset_problem_state(self) -> None:
        """Reset trang thai phien bai lam hien tai nhung GIU NGUYEN BKT dai han."""
        self._session_id = str(uuid4())
        self._hint_levels.clear()
        self._hints_used = 0
        self._attempts = 0
        self._last_failed_step = None
        self._last_checked_fp = None
        self._last_checked_response = None
        self._duplicate_check_count = 0
        self._dialogue_history.clear()

    def reset_session(self) -> None:
        """Reset phien lam bai; chi xoa BKT trong RAM khi khong co `student_repo` ben vung."""
        self.student.reset()
        if self.student_repo is None:
            self.principle_model.reset()
        self.reset_problem_state()

    # -- Đối thoại Socratic theo ngữ cảnh bài hiện tại (IConversationalTutor) --

    def onboarding_prompt(self) -> DialogueResponse:
        return self.advisor.onboarding_prompt(self._problem)

    def ask_question(
        self, question: str, snapshot: WorkspaceSnapshot
    ) -> DialogueResponse:
        clean_q = (question or "").strip()
        ctx = DialogueContext(
            problem=self._problem,
            snapshot=snapshot,
            graph=self.solution_graph(),
            history=list(self._dialogue_history),
            solved=self._is_workspace_solved(snapshot),
        )
        resp = self.advisor.respond(clean_q, ctx)
        if clean_q:
            self._dialogue_history.append(DialogueTurn("student", clean_q))
            self._dialogue_history.append(DialogueTurn("tutor", resp.text))
        return resp

    def dialogue_history(self) -> List[DialogueTurn]:
        return list(self._dialogue_history)

    def current_skills(self) -> Dict[str, float]:
        return self.student.snapshot()

    def principle_mastery(self) -> Dict[str, float]:
        """Mức nắm vững BKT theo từng ``principle-key`` (cấp nguyên lý con)."""
        return self.principle_model.snapshot()

    def _record_principle(
        self,
        principle_key: Optional[str],
        ok: bool,
        evidence_id: Optional[str] = None,
        source: str = "symbolic_verifier",
    ) -> None:
        """Cập nhật BKT cho một nguyên lý và lưu evidence bền vững nếu có `student_repo`."""
        if not principle_key:
            return
        if self._hints_used > 0 and ok:
            ev_type = EvidenceType.CORRECT_AFTER_HINT
        elif ok:
            ev_type = EvidenceType.INDEPENDENT_CORRECT
        else:
            ev_type = EvidenceType.INDEPENDENT_INCORRECT

        if self.student_repo is not None:
            eid = evidence_id or f"{self._session_id}:{self._problem.id}:{principle_key}:{self._attempts}:{ev_type.value}"
            ev = KnowledgeEvidence(
                evidence_id=eid,
                student_id=self.student_id,
                session_id=self._session_id,
                problem_id=self._problem.id,
                principle_key=principle_key,
                evidence_type=ev_type,
                hint_level=self._hints_used,
                attempt_count=max(1, self._attempts),
                timestamp=datetime.now().isoformat(timespec="seconds"),
                source=source,
            )
            inserted = self.student_repo.record_evidence(ev)
            if not inserted:
                return
            updated = self.principle_model.observe(principle_key, ok)
            self.student_repo.save_mastery(
                self.student_id,
                principle_key,
                updated,
                ev.timestamp,
            )
            return

        self.principle_model.observe(principle_key, ok)

    def hints_used(self) -> int:
        return self._hints_used

    def hint_levels(self) -> Dict[str, int]:
        """Ban sao muc goi y hien tai theo tung buoc de luu workspace."""
        return dict(self._hint_levels)

    def restore_hint_levels(self, levels: Dict[str, int]) -> None:
        """Khoi phuc muc goi y da luu theo bai (an toan voi gia tri am/hong)."""
        self._hint_levels = {
            str(k): max(0, int(v)) for k, v in (levels or {}).items()
        }
        self._hints_used = sum(self._hint_levels.values())

    def attempts_count(self) -> int:
        return self._attempts

    # -- Giao thức soi vết mặc định (IInspectableTutor) ------------------

    def solution_graph(self) -> Optional[Any]:
        return None

    def kb_rule_files(self) -> List[Path]:
        return []

    def inspect_equation(self, raw_expr: str) -> EquationCheckSummary:
        ok = self._equation_matches_patterns(raw_expr, self._problem)
        return EquationCheckSummary(
            valid=ok,
            reason=tr("tutor.eq_valid_pattern" if ok else "tutor.eq_invalid_pattern"),
            error_kind="" if ok else "wrong",
        )

    # -- Chấm tổng thể (Template Method chống chấm trùng đầu vào) --------

    def check_workspace(self, snapshot: WorkspaceSnapshot) -> TutorResponse:
        """Template Method: chặn chấm trùng cùng đầu vào & ngôn ngữ, sau đó gọi `_evaluate_workspace`."""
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

    @abstractmethod
    def evaluate_entry(
        self, entry: AnyEntry, snapshot: WorkspaceSnapshot
    ) -> TutorResponse: ...

    @abstractmethod
    def _evaluate_workspace(self, snapshot: WorkspaceSnapshot) -> TutorResponse: ...

    @abstractmethod
    def _is_workspace_solved(self, snapshot: WorkspaceSnapshot) -> bool: ...

    @abstractmethod
    def _detect_next_step(
        self, snapshot: WorkspaceSnapshot, prob: ProblemData
    ) -> Optional[str]: ...

    # -- Hệ thống gợi ý 3 mức có giới hạn sạch (Next-Step Help) ----------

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

    # -- Helper dùng chung cho các bộ gia sư -----------------------------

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

    @staticmethod
    def _equation_matches_patterns(raw_text: str, prob: ProblemData) -> bool:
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
        for rule in prob.get_buggy_rules(i18n.language()):
            if rule.kind == "eq_contains":
                needle = str(rule.params.get("needle", ""))
                if needle and pattern_matches(raw_text, needle):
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
                needle = str(rule.params.get("needle", ""))
                if needle and any(
                    pattern_matches(e.raw_text, needle) for e in snapshot.equations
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

    @staticmethod
    def _direction_text(direction: str, angle_deg: Optional[float]) -> str:
        d = (direction or "any").lower()
        if d in ("right", "left", "up", "down"):
            return tr(f"dir.{d}")
        if d == "angle" and angle_deg is not None:
            return tr("dir.angle", angle=f"{angle_deg:g}")
        return ""


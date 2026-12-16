# -*- coding: utf-8 -*-
"""Bộ đối thoại Gia sư Socratic (`IConversationalAdvisor` + `RuleBasedSocraticAdvisor` + `AntiSpoilerGuard`).

Thiết kế Neuro-Symbolic sẵn sàng kết hợp Model AI (LLM):
- Ngữ cảnh đối thoại (`DialogueContext`) được khóa chặt vào:
  (1) bài tập hiện tại + `SolutionGraph`, (2) các câu hỏi trước trong chính bài này,
  (3) câu hỏi hiện tại. Khi đổi bài sẽ xóa sạch ngữ cảnh.
- Lớp `AntiSpoilerGuard` bảo đảm hệ thống (kể cả khi cắm LLM bên ngoài) không bao giờ
  tiết lộ đáp án cuối cùng; luôn dẫn dắt người học tự suy luận và hiểu bản chất bài toán.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Protocol, Tuple

from ..core.i18n import i18n, tr
from ..core.protocol import DialogueResponse, DialogueTurn
from ..core.schemas import ProblemData, WorkspaceSnapshot, norm_label


@dataclass
class DialogueContext:
    """Ngữ cảnh đối thoại giới hạn nghiêm ngặt trong phạm vi bài tập hiện tại."""

    problem: ProblemData
    snapshot: WorkspaceSnapshot
    graph: Optional[Any] = None
    history: List[DialogueTurn] = field(default_factory=list)
    solved: bool = False

    def to_safe_ai_payload(self) -> Dict[str, Any]:
        """Xuất gói ngữ cảnh JSON an toàn cho LLM (CHỦ ĐỘNG LOẠI BỎ đáp số cuối)."""
        lang = i18n.language()
        principles: List[str] = []
        eq_deps: List[List[str]] = []
        if self.graph is not None and getattr(self.graph, "has_inferred_solution", False):
            principles = [t.principle for t in self.graph.trace if t.principle]
            eq_deps = [list(e.deps) for e in self.graph.equations]
        return {
            "subject": self.problem.subject,
            "problem_id": self.problem.id,
            "title": self.problem.get_title(lang),
            "statement": self.problem.get_statement(lang),
            "givens": [
                {
                    "name": g.name,
                    "value": g.value,
                    "unit": g.unit,
                    "description": g.description,
                }
                for g in self.problem.get_givens(lang)
            ],
            "target": self.problem.target,
            "target_unit": self.problem.unit,
            "principles": principles,
            "equation_variables": eq_deps,
            "student_equations": [
                e.raw_text.strip() for e in self.snapshot.equations if e.raw_text.strip()
            ],
            "student_vectors": [v.label for v in self.snapshot.vectors],
            "dialogue_history": [
                {"role": t.role, "text": t.text} for t in self.history[-8:]
            ],
            "policy": "socratic_no_final_answer",
        }


class IConversationalAdvisor(Protocol):
    """Giao diện cho bộ đối thoại Socratic (có thể thay thế bằng adapter LLM bất kỳ)."""

    def onboarding_prompt(self, problem: ProblemData) -> DialogueResponse: ...
    def respond(self, question: str, ctx: DialogueContext) -> DialogueResponse: ...


class AntiSpoilerGuard:
    """Rào chắn xác định (deterministic guardrail) ngăn lộ đáp án dưới mọi hình thức."""

    _SPOILER_PATTERNS = re.compile(
        r"("
        r"đáp\s*án|đáp\s*số|kết\s*quả\s*(cuối|là|bằng)|bằng\s*bao\s*nhiêu|"
        r"ra\s*bao\s*nhiêu|giải\s*(hộ|giùm|luôn|hết)|nói\s*thẳng\s*(kết\s*quả|đáp)|"
        r"cho\s*(mình|tôi|em)\s*(đáp\s*án|kết\s*quả)|"
        r"final\s*answer|tell\s*me\s*the\s*answer|what\s*is\s*the\s*(answer|result)|"
        r"give\s*me\s*the\s*(answer|number|solution)|solve\s*(it|this)\s*for\s*me"
        r")",
        re.IGNORECASE,
    )
    _NUM_RE = re.compile(r"(?<![A-Za-z0-9_])([+-]?\d+(?:\.\d+)?)(?![A-Za-z0-9_])")

    @classmethod
    def is_spoiler_request(cls, question: str) -> bool:
        return bool(cls._SPOILER_PATTERNS.search(question or ""))

    @classmethod
    def sanitize_response(
        cls,
        text: str,
        problem: ProblemData,
        derived_answer: Optional[float] = None,
        solved: bool = False,
    ) -> Tuple[str, bool]:
        """Lọc hậu kiểm: nếu bài chưa giải xong mà câu trả lời vô tình chứa đáp số -> che ngay."""
        if solved or not text:
            return text, False

        given_vals = {round(float(g.value), 4) for g in problem.givens}
        forbidden: List[float] = [float(problem.answer)]
        if derived_answer is not None:
            forbidden.append(float(derived_answer))

        # Chỉ chặn các số đáp án KHÔNG trùng với số dữ kiện đề bài đã cho sẵn
        targets = [
            v
            for v in forbidden
            if not any(abs(v - gv) <= 1e-4 for gv in given_vals)
        ]
        if not targets:
            return text, False

        blocked = False

        def _repl(match: re.Match) -> str:
            nonlocal blocked
            try:
                val = float(match.group(1))
            except ValueError:
                return match.group(0)
            for t in targets:
                tol = max(1e-6, abs(t) * 0.005)
                if abs(val - t) <= tol:
                    blocked = True
                    return "[?]"
            return match.group(0)

        cleaned = cls._NUM_RE.sub(_repl, text)
        if blocked:
            cleaned = f"{cleaned}\n{tr('socratic.anti_spoiler_footer')}"
        return cleaned, blocked


class RuleBasedSocraticAdvisor:
    """Gia sư đối thoại Socratic chạy cục bộ (không cần API key), dựa trên ProblemData + SolutionGraph."""

    _UNDERSTAND_RE = re.compile(
        r"(hiểu\s*đề|yêu\s*cầu|tìm\s*gì|đề\s*bài|mục\s*tiêu|tóm\s*tắt|"
        r"explain\s*(the\s*)?problem|what\s*(is\s*)?(asked|required)|goal|understand)",
        re.IGNORECASE,
    )
    _MEANING_RE = re.compile(
        r"(ý\s*nghĩa|đại\s*lượng|ký\s*hiệu|biến|là\s*gì|nghĩa\s*là|đối\s*tượng|"
        r"meaning|symbol|variable|quantity|what\s+does|what\s+is)",
        re.IGNORECASE,
    )
    _RELATION_RE = re.compile(
        r"(quan\s*hệ|liên\s*hệ|công\s*thức|phương\s*trình|định\s*luật|bắt\s*đầu|"
        r"cách\s*(làm|giải|thực\s*hiện)|làm\s*sao|hướng\s*dẫn|bước|"
        r"relation|formula|equation|law|principle|how\s*to|start|approach|step)",
        re.IGNORECASE,
    )
    _FOLLOWUP_RE = re.compile(
        r"(chưa\s*hiểu|rõ\s*hơn|giải\s*thích\s*thêm|cụ\s*thể\s*hơn|tiếp\s*theo|"
        r"still\s*confused|explain\s*more|more\s*detail|clarify|next)",
        re.IGNORECASE,
    )
    _READY_RE = re.compile(
        r"(hiểu\s*rồi|bắt\s*đầu\s*giải|ok|rõ\s*rồi|got\s*it|i\s*understand|ready)",
        re.IGNORECASE,
    )

    def _default_quick_prompts(self) -> List[str]:
        return [
            tr("socratic.qp.explain_problem"),
            tr("socratic.qp.variables"),
            tr("socratic.qp.how_to_start"),
        ]

    def onboarding_prompt(self, problem: ProblemData) -> DialogueResponse:
        unit_txt = f" ({problem.unit})" if problem.unit else ""
        return DialogueResponse(
            text=tr("socratic.onboarding", target=problem.target, unit=unit_txt),
            spoiler_blocked=False,
            quick_prompts=self._default_quick_prompts(),
        )

    def respond(self, question: str, ctx: DialogueContext) -> DialogueResponse:
        q = (question or "").strip()
        if not q:
            return self.onboarding_prompt(ctx.problem)

        lang = i18n.language()
        prob = ctx.problem
        derived_ans = getattr(ctx.graph, "derived_answer", None) if ctx.graph else None

        if ctx.solved:
            return DialogueResponse(
                text=tr("socratic.already_solved", target=prob.target),
                spoiler_blocked=False,
                quick_prompts=[],
            )

        # 1) Chặn tuyệt đối yêu cầu xin thẳng đáp án cuối
        if AntiSpoilerGuard.is_spoiler_request(q):
            guide = self._guide_without_spoiler(ctx)
            raw_reply = tr("socratic.refuse_spoiler", guide=guide)
            safe_text, _ = AntiSpoilerGuard.sanitize_response(
                raw_reply, prob, derived_ans, solved=False
            )
            return DialogueResponse(
                text=safe_text,
                spoiler_blocked=True,
                quick_prompts=self._default_quick_prompts(),
            )

        # 2) Người học xác nhận đã hiểu đề -> khích lệ bắt tay bước đầu
        if self._READY_RE.search(q) and not self._UNDERSTAND_RE.search(q):
            first_step = self._current_step_title(ctx)
            return DialogueResponse(
                text=tr("socratic.ready_encourage", step=first_step),
                spoiler_blocked=False,
                quick_prompts=[
                    tr("socratic.qp.variables"),
                    tr("socratic.qp.how_to_start"),
                ],
            )

        # 3) Kiểm tra câu hỏi có nhắc đích danh 1 biến/ký hiệu trong bài hiện tại không
        mentioned = self._find_mentioned_variable(q, prob, lang)
        if mentioned is not None:
            sym, val_txt, desc = mentioned
            raw = tr(
                "socratic.var_detail",
                sym=sym,
                val=val_txt,
                desc=desc,
                target=prob.target,
            )
            safe, blocked = AntiSpoilerGuard.sanitize_response(raw, prob, derived_ans, False)
            return DialogueResponse(
                text=safe,
                spoiler_blocked=blocked,
                quick_prompts=[tr("socratic.qp.how_to_start"), tr("socratic.qp.explain_problem")],
            )

        # 4) Hỏi tiếp nối dựa trên các câu hỏi trước trong bài hiện tại
        if self._FOLLOWUP_RE.search(q) and ctx.history:
            raw = self._followup_from_history(ctx)
            safe, blocked = AntiSpoilerGuard.sanitize_response(raw, prob, derived_ans, False)
            return DialogueResponse(
                text=safe,
                spoiler_blocked=blocked,
                quick_prompts=self._default_quick_prompts(),
            )

        # 5) Giải thích đề bài & yêu cầu cần tìm
        if self._UNDERSTAND_RE.search(q):
            givens_str = ", ".join(g.as_text() for g in prob.get_givens(lang))
            unit_txt = f" ({prob.unit})" if prob.unit else ""
            raw = tr(
                "socratic.explain_problem",
                givens=givens_str,
                target=prob.target,
                unit=unit_txt,
                step=self._current_step_title(ctx),
            )
            safe, blocked = AntiSpoilerGuard.sanitize_response(raw, prob, derived_ans, False)
            return DialogueResponse(
                text=safe,
                spoiler_blocked=blocked,
                quick_prompts=[tr("socratic.qp.variables"), tr("socratic.qp.how_to_start")],
            )

        # 6) Giải thích ý nghĩa các đại lượng / đối tượng trong bài
        if self._MEANING_RE.search(q):
            lines = [
                f"• {g.name} ({g.as_text()}): {g.description}"
                for g in prob.get_givens(lang)
            ]
            unit_txt = f" ({prob.unit})" if prob.unit else ""
            lines.append(
                f"• {prob.target}{unit_txt}: {tr('panel.variables.target_desc')}"
            )
            raw = tr("socratic.variables_overview", items="\n".join(lines), target=prob.target)
            safe, blocked = AntiSpoilerGuard.sanitize_response(raw, prob, derived_ans, False)
            return DialogueResponse(
                text=safe,
                spoiler_blocked=blocked,
                quick_prompts=[tr("socratic.qp.how_to_start")],
            )

        # 7) Quan hệ giữa các đại lượng / cách thực hiện / định luật áp dụng
        if self._RELATION_RE.search(q):
            raw = self._guide_without_spoiler(ctx)
            safe, blocked = AntiSpoilerGuard.sanitize_response(raw, prob, derived_ans, False)
            return DialogueResponse(
                text=safe,
                spoiler_blocked=blocked,
                quick_prompts=[tr("socratic.qp.variables"), tr("socratic.qp.explain_more")],
            )

        # 8) Ngoài phạm vi bài hiện tại -> nhắc lịch sự giữ tập trung vào bài hiện tại
        raw = tr(
            "socratic.out_of_scope",
            title=prob.get_title(lang),
            target=prob.target,
        )
        return DialogueResponse(
            text=raw,
            spoiler_blocked=False,
            quick_prompts=self._default_quick_prompts(),
        )

    @staticmethod
    def _find_mentioned_variable(
        question: str, problem: ProblemData, lang: str
    ) -> Optional[Tuple[str, str, str]]:
        tokens = set(re.findall(r"[A-Za-z_][A-Za-z0-9_]*", question))
        norm_tokens = {norm_label(t) for t in tokens}
        all_names = [g.name for g in problem.get_givens(lang)] + [problem.target]
        lower_counts: Dict[str, int] = {}
        for nm in all_names:
            k = norm_label(nm)
            lower_counts[k] = lower_counts.get(k, 0) + 1

        for g in problem.get_givens(lang):
            unambiguous = lower_counts.get(norm_label(g.name), 0) == 1
            if g.name in tokens or (
                (len(g.name) >= 2 or unambiguous) and norm_label(g.name) in norm_tokens
            ):
                return (
                    g.name,
                    g.as_text(),
                    g.description or tr("panel.variables.given_default"),
                )
        target_unambiguous = lower_counts.get(norm_label(problem.target), 0) == 1
        if problem.target in tokens or (
            (len(problem.target) >= 2 or target_unambiguous)
            and norm_label(problem.target) in norm_tokens
        ):
            return (
                problem.target,
                f"? {problem.unit}".strip(),
                tr("panel.variables.target_desc"),
            )
        return None

    @staticmethod
    def _current_step_title(ctx: DialogueContext) -> str:
        steps = ctx.problem.get_steps(i18n.language())
        if not steps:
            return ctx.problem.target
        has_eq = any(e.raw_text.strip() for e in ctx.snapshot.equations)
        has_vec = bool(ctx.snapshot.vectors)
        req_vecs = bool(
            [s for s in ctx.problem.vector_specs if not s.optional]
            or (
                ctx.graph
                and any(not vn.spec.optional for vn in ctx.graph.vectors)
            )
        )
        if req_vecs and not has_vec:
            for s in steps:
                if s.key == "vectors":
                    return s.title
        if not has_eq:
            for s in steps:
                if s.key == "equation":
                    return s.title
        return steps[-1].title

    def _guide_without_spoiler(self, ctx: DialogueContext) -> str:
        """Dẫn dắt bằng nguyên lý & biến phụ thuộc từ SolutionGraph — tuyệt đối không nói đáp án."""
        graph = ctx.graph
        if graph is not None and getattr(graph, "has_inferred_solution", False):
            principles = list(dict.fromkeys(e.principle for e in graph.equations if e.principle))
            all_deps = list(
                dict.fromkeys(d for e in graph.equations for d in e.deps)
            )
            first_hint = ""
            for eq in graph.equations:
                if eq.hints:
                    first_hint = eq.hints[0]
                    break
            return tr(
                "socratic.guide_kb",
                principles=", ".join(principles) or ctx.problem.get_topic(i18n.language()),
                vars=", ".join(all_deps),
                prompt=first_hint or self._current_step_title(ctx),
            )
        steps = ctx.problem.get_steps(i18n.language())
        first_hint = steps[0].hints[0] if (steps and steps[0].hints) else ""
        return tr(
            "socratic.guide_basic",
            step=self._current_step_title(ctx),
            prompt=first_hint,
        )

    def _followup_from_history(self, ctx: DialogueContext) -> str:
        """Dựa vào các lượt hỏi trước trong bài hiện tại để đào sâu thêm 1 mức (vẫn không lộ đáp án)."""
        prior_student_qs = [t.text for t in ctx.history if t.role == "student"]
        depth = min(len(prior_student_qs), 2)
        steps = ctx.problem.get_steps(i18n.language())
        for step in steps:
            if step.key in ("equation", "vectors") and step.hints:
                # Chỉ lấy tối đa mức 2 (không đọc thẳng đáp số ở mức cuối)
                idx = min(depth, max(0, len(step.hints) - 2))
                return tr(
                    "socratic.followup",
                    step=step.title,
                    detail=step.hints[idx],
                )
        return self._guide_without_spoiler(ctx)


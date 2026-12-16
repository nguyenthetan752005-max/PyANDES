# -*- coding: utf-8 -*-
"""Đánh giá định lượng Cơ sở Tri thức PyANDES theo 5 tiêu chí Kỹ nghệ Tri thức.

Công cụ này hiện thực hóa mục §4 của `docs/KNOWLEDGE_BASE_SPEC.md`:

1. **Tính đúng đắn (Soundness)** — đáp số suy diễn trùng khớp đáp số khai báo.
2. **Độ phủ (Coverage)** — mọi bài đều có `SolutionGraph` suy diễn được (không
   dựa vào mẫu phương trình hardcode).
3. **Nhất quán & Dừng (Consistency & Termination)** — mỗi đồ thị không trùng id
   phương trình, số bước vết hữu hạn, không lỗi khi chạy suy diễn.
4. **Không dư thừa (Non-redundancy)** — tên `defrule` và id phương trình duy nhất
   trong toàn bộ KB; kèm báo cáo độ phủ luật (rule exercise) của bộ đề mẫu.
5. **Mô-đun & Tách ngôn ngữ (Modularity & i18n)** — `.clp` thuần tiếng Anh, mọi
   khóa `kb.*` có bản dịch VI + EN.

Chạy: ``python -m pyandes.evaluate --write`` để in và ghi `docs/KB_EVALUATION.md`.
"""
from __future__ import annotations

import re
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Set, Tuple

from ..core.i18n import default_i18n_dir
from ..core.schemas import ProblemData
from .inference import ClipsInferenceEngine, default_kb_dir

_VI_CHARS = re.compile(
    r"[àáạảãâầấậẩẫăằắặẳẵèéẹẻẽêềếệểễìíịỉĩòóọỏõôồốộổỗơờớợởỡùúụủũưừứựửữỳýỵỷỹđĐ]"
)
_RULE_RE = re.compile(r"\(defrule\s+([^\s()]+)")
_RULE_BLOCK_RE = re.compile(r"\(defrule\b.*?(?=\(defrule\b|\Z)", re.DOTALL)
_EQN_ID_RE = re.compile(r'\(equation-derived\s*\(id\s+"([^"]+)"')
_KB_KEY_RE = re.compile(r'"(kb\.[A-Za-z0-9_.]+)"')

_ANSWER_TOL_RATIO = 0.01
_ANSWER_TOL_ABS = 1e-6
_MAX_TRACE_STEPS = 500


@dataclass
class ProblemEvaluation:
    """Kết quả đánh giá một bài toán đơn lẻ."""

    problem_id: str
    subject: str
    inferred: bool
    trace_steps: int
    derived_answer: Optional[float]
    expected_answer: float
    answer_ok: bool
    consistent: bool
    fired_rules: List[str] = field(default_factory=list)
    notes: List[str] = field(default_factory=list)


@dataclass
class CriterionResult:
    """Điểm của một tiêu chí chất lượng (0..1) và trạng thái đạt/không đạt."""

    key: str
    label: str
    score: float
    passed: bool
    detail: str


@dataclass
class EvaluationReport:
    """Báo cáo tổng hợp 5 tiêu chí trên toàn bộ bộ đề được đánh giá."""

    problems: List[ProblemEvaluation]
    criteria: Dict[str, CriterionResult]
    kb_dir: str
    rule_files: int = 0
    rules_declared: int = 0
    trace_rules: int = 0
    error_rules: int = 0
    rules_fired: int = 0
    coverage_cases: int = 0
    uncovered_rules: List[str] = field(default_factory=list)

    @property
    def all_passed(self) -> bool:
        return all(c.passed for c in self.criteria.values())

    def to_markdown(self) -> str:
        """Sinh báo cáo Markdown (dùng cho `docs/KB_EVALUATION.md`)."""
        total = len(self.problems)
        lines: List[str] = []
        lines.append("# PyANDES — Báo cáo Đánh giá Cơ sở Tri thức")
        lines.append("")
        lines.append(f"- Thư mục KB: `{self.kb_dir}`")
        lines.append(f"- Số bài đánh giá: **{total}**")
        lines.append(f"- Số ca test bổ sung (coverage): **{self.coverage_cases}**")
        lines.append("- Sinh tự động bởi: `python -m pyandes.evaluate --write`")
        lines.append("")
        lines.append("## 1. Năm tiêu chí chất lượng")
        lines.append("")
        lines.append("| # | Tiêu chí | Điểm | Đạt | Chi tiết |")
        lines.append("|---|---|---|---|---|")
        for idx, key in enumerate(
            ("soundness", "coverage", "consistency", "non_redundancy", "modularity_i18n"),
            start=1,
        ):
            crit = self.criteria[key]
            mark = "✅" if crit.passed else "❌"
            lines.append(
                f"| {idx} | {crit.label} | {crit.score:.0%} | {mark} | {crit.detail} |"
            )
        lines.append("")
        lines.append("## 2. Kết quả từng bài")
        lines.append("")
        lines.append("| Bài | Môn | Suy diễn | Đáp số | Kỳ vọng | Đúng | Nhất quán |")
        lines.append("|---|---|---|---|---|---|---|")
        for p in self.problems:
            got = "—" if p.derived_answer is None else f"{p.derived_answer:.4g}"
            # Tránh dấu '|' làm vỡ bảng Markdown.
            subject = p.subject.replace("|", "/")
            lines.append(
                f"| `{p.problem_id}` | {subject} | {'✓' if p.inferred else '✗'} | "
                f"{got} | {p.expected_answer:.4g} | {'✓' if p.answer_ok else '✗'} | "
                f"{'✓' if p.consistent else '✗'} |"
            )
        lines.append("")
        lines.append("## 3. Độ phủ luật (bộ đề mẫu + test corpus)")
        lines.append("")
        lines.append(f"- Tệp luật: **{self.rule_files}**")
        lines.append(
            f"- Tổng luật khai báo: **{self.rules_declared}** "
            f"(phát vết: {self.trace_rules}, chẩn đoán lỗi: {self.error_rules})"
        )
        lines.append(
            f"- Luật phát vết đã kích hoạt trên bộ đề + {self.coverage_cases} ca test: "
            f"**{self.rules_fired}/{self.trace_rules}**"
        )
        if self.uncovered_rules:
            lines.append(
                f"- Luật chưa được kiểm chứng ({len(self.uncovered_rules)}): "
                + ", ".join(f"`{r}`" for r in self.uncovered_rules)
            )
        else:
            lines.append("- Mọi luật phát vết đều đã được kiểm chứng (bộ đề mẫu + test corpus).")
        lines.append("")
        lines.append("## 4. Diễn giải & giới hạn")
        lines.append("")
        lines.append(
            "- Điểm 100% đo trên **bộ đề mẫu + test corpus dùng chung** (không phải "
            "tập held-out độc lập). Đây là **độ phủ luật** (rule coverage), không đồng "
            "nghĩa đã chứng minh **tổng quát hoá** cho mọi bài mới."
        )
        lines.append(
            "- Các luật 'công thức chuyên biệt ngữ cảnh' (Atwood, va chạm đàn hồi/"
            "không đàn hồi, rơi tự do, nút Kirchhoff) được phạm vi hoá bằng "
            "`(problem-scenario (kind ...))`; bài phải khai báo đúng `scenario`. "
            "Định luật phổ quát (p=mv, J=F·dt, W=F·s, K=½mv², U=IR, P=UI, kinematics…) "
            "không bị guard để giữ khả năng giải theo ký hiệu."
        )
        lines.append(
            "- Kiểm thử chống 'bắn nhầm' nằm ở `tests/test_kb_guards.py`."
        )
        lines.append("")
        return "\n".join(lines)


@dataclass
class HeldOutReport:
    """Kết quả đo trên bộ held-out độc lập (tổng quát hoá)."""

    problems: List[ProblemEvaluation]
    threshold: float = 0.9

    @property
    def total(self) -> int:
        return len(self.problems)

    @property
    def passed_count(self) -> int:
        return sum(1 for p in self.problems if p.answer_ok)

    @property
    def rate(self) -> float:
        return (self.passed_count / self.total) if self.total else 0.0

    @property
    def passed(self) -> bool:
        return self.total > 0 and self.rate >= self.threshold

    def to_markdown(self) -> str:
        """Sinh báo cáo Markdown cho kỳ thi held-out."""
        lines: List[str] = []
        lines.append("# PyANDES — Kỳ thi held-out (kiểm chứng tổng quát hoá)")
        lines.append("")
        lines.append(f"- Số bài: **{self.total}**")
        lines.append(
            f"- Giải đúng: **{self.passed_count}/{self.total}** ({self.rate:.0%})"
        )
        lines.append(
            f"- Ngưỡng đạt: **{self.threshold:.0%}** → "
            f"{'✅ ĐẠT' if self.passed else '❌ CHƯA ĐẠT'}"
        )
        lines.append("")
        lines.append("| Bài | Môn | Suy diễn | Đáp số | Kỳ vọng | Đúng | Ghi chú |")
        lines.append("|---|---|---|---|---|---|---|")
        for p in self.problems:
            got = "—" if p.derived_answer is None else f"{p.derived_answer:.4g}"
            note = "; ".join(p.notes).replace("|", "/")
            subject = p.subject.replace("|", "/")
            lines.append(
                f"| `{p.problem_id}` | {subject} | {'✓' if p.inferred else '✗'} | "
                f"{got} | {p.expected_answer:.4g} | {'✓' if p.answer_ok else '✗'} | {note} |"
            )
        return "\n".join(lines)


class KnowledgeBaseEvaluator:
    """Chấm 5 tiêu chí chất lượng KB trên một tập `ProblemData`."""

    def __init__(
        self,
        kb_dir: Optional[Path] = None,
        i18n_dir: Optional[Path] = None,
    ) -> None:
        self.engine = ClipsInferenceEngine(kb_dir)
        self.kb_dir = self.engine.kb_dir
        self.i18n_dir = Path(i18n_dir) if i18n_dir else default_i18n_dir()

    # -- Đánh giá từng bài ------------------------------------------------

    def _evaluate_problem(self, problem: ProblemData) -> ProblemEvaluation:
        subject = (problem.subject or "physics").strip().lower()
        notes: List[str] = []
        try:
            graph = self.engine.solve(problem)
        except Exception as exc:  # noqa: BLE001 - báo lỗi thay vì làm sập báo cáo
            return ProblemEvaluation(
                problem_id=problem.id,
                subject=subject,
                inferred=False,
                trace_steps=0,
                derived_answer=None,
                expected_answer=float(problem.answer),
                answer_ok=False,
                consistent=False,
                fired_rules=[],
                notes=[f"Lỗi suy diễn: {exc}"],
            )

        tol = max(_ANSWER_TOL_ABS, abs(float(problem.answer)) * _ANSWER_TOL_RATIO)
        derived = graph.derived_answer
        answer_ok = derived is not None and abs(derived - float(problem.answer)) <= tol
        if derived is None:
            notes.append("Không tính được đáp số số học.")

        ids = [eq.id for eq in graph.equations]
        consistent = len(ids) == len(set(ids)) and len(graph.trace) <= _MAX_TRACE_STEPS
        if len(ids) != len(set(ids)):
            notes.append("Trùng id phương trình trong đồ thị.")
        if len(graph.trace) > _MAX_TRACE_STEPS:
            notes.append("Vết suy diễn vượt ngưỡng (nghi lặp vô hạn).")

        fired = self._collect_fired(graph)

        return ProblemEvaluation(
            problem_id=problem.id,
            subject=subject,
            inferred=graph.has_inferred_solution,
            trace_steps=len(graph.trace),
            derived_answer=derived,
            expected_answer=float(problem.answer),
            answer_ok=answer_ok,
            consistent=consistent,
            fired_rules=sorted(fired),
            notes=notes,
        )

    @staticmethod
    def _collect_fired(graph) -> Set[str]:
        """Tập tên luật đã kích hoạt trong một `SolutionGraph`."""
        fired: Set[str] = set()
        for entry in graph.trace:
            if entry.rule:
                fired.add(entry.rule)
        for eq in graph.equations:
            if eq.rule:
                fired.add(eq.rule)
        for vec in graph.vectors:
            if vec.rule:
                fired.add(vec.rule)
        for err in graph.error_rules:
            if err.rule:
                fired.add(err.rule)
        return fired

    # -- Phân tích KB tĩnh ------------------------------------------------

    def _parse_rules(
        self,
    ) -> Tuple[Set[str], Set[str], Set[str], List[str], Set[str], List[str]]:
        """Trả về (tên luật, luật phát vết, luật lỗi, tên trùng, id, id trùng)."""
        names: List[str] = []
        trace_rules: Set[str] = set()
        error_rules: Set[str] = set()
        eq_ids: List[str] = []
        for clp in sorted(self.kb_dir.rglob("*.clp")):
            text = clp.read_text(encoding="utf-8")
            names.extend(_RULE_RE.findall(text))
            for block in _RULE_BLOCK_RE.findall(text):
                match = _RULE_RE.search(block)
                rule_name = match.group(1) if match else ""
                rhs = block.split("=>", 1)[1] if "=>" in block else ""
                if rule_name:
                    if "error-diagnosis" in rhs:
                        error_rules.add(rule_name)
                    elif "trace-step" in rhs:
                        trace_rules.add(rule_name)
                eq_ids.extend(_EQN_ID_RE.findall(rhs))
        dup_names = [k for k, n in Counter(names).items() if n > 1]
        dup_ids = [k for k, n in Counter(eq_ids).items() if n > 1]
        return set(names), trace_rules, error_rules, dup_names, set(eq_ids), dup_ids

    def _check_language(self) -> bool:
        return not any(
            _VI_CHARS.search(clp.read_text(encoding="utf-8"))
            for clp in self.kb_dir.rglob("*.clp")
        )

    def _missing_i18n_keys(self) -> List[str]:
        import json

        def load(name: str) -> Dict[str, str]:
            path = self.i18n_dir / f"{name}.json"
            if not path.exists():
                return {}
            return json.loads(path.read_text(encoding="utf-8"))

        vi = load("vi")
        en = load("en")
        missing: List[str] = []
        for clp in sorted(self.kb_dir.rglob("*.clp")):
            text = clp.read_text(encoding="utf-8")
            for key in sorted(set(_KB_KEY_RE.findall(text))):
                probe = f"{key}.1" if key.startswith("kb.hint.") else key
                if probe not in vi or probe not in en:
                    missing.append(f"{clp.name}:{key}->{probe}")
        return missing

    # -- Đánh giá tổng hợp ------------------------------------------------

    def evaluate(
        self,
        problems: Iterable[ProblemData],
        coverage_problems: Optional[Iterable[ProblemData]] = None,
    ) -> EvaluationReport:
        items = list(problems)
        details = [self._evaluate_problem(p) for p in items]
        total = len(details) or 1

        names, trace_rules, error_rules, dup_names, _eq_ids, dup_ids = self._parse_rules()
        fired: Set[str] = set()
        for d in details:
            fired.update(d.fired_rules)

        coverage_cases = 0
        for cp in coverage_problems or []:
            coverage_cases += 1
            try:
                graph = self.engine.solve(cp)
            except Exception:  # noqa: BLE001 - ca test lỗi không được làm sập báo cáo
                continue
            fired.update(self._collect_fired(graph))

        uncovered = sorted(trace_rules - fired)

        soundness = sum(1 for d in details if d.answer_ok) / total
        coverage = sum(1 for d in details if d.inferred) / total
        consistency = sum(1 for d in details if d.consistent) / total
        structural_ok = not dup_names and not dup_ids
        language_ok = self._check_language()
        missing_i18n = self._missing_i18n_keys()
        i18n_ok = not missing_i18n

        criteria: Dict[str, CriterionResult] = {
            "soundness": CriterionResult(
                key="soundness",
                label="Tính đúng đắn",
                score=soundness,
                passed=soundness >= 1.0,
                detail=f"{sum(1 for d in details if d.answer_ok)}/{len(details)} bài khớp đáp số",
            ),
            "coverage": CriterionResult(
                key="coverage",
                label="Độ phủ",
                score=coverage,
                passed=coverage >= 1.0,
                detail=f"{sum(1 for d in details if d.inferred)}/{len(details)} bài suy diễn được",
            ),
            "consistency": CriterionResult(
                key="consistency",
                label="Nhất quán & Dừng",
                score=consistency,
                passed=consistency >= 1.0,
                detail=f"{sum(1 for d in details if d.consistent)}/{len(details)} đồ thị hợp lệ",
            ),
            "non_redundancy": CriterionResult(
                key="non_redundancy",
                label="Không dư thừa",
                score=1.0 if structural_ok else 0.0,
                passed=structural_ok,
                detail=(
                    "Không trùng tên luật/id"
                    if structural_ok
                    else f"Trùng tên luật {dup_names}, trùng id {dup_ids}"
                ),
            ),
            "modularity_i18n": CriterionResult(
                key="modularity_i18n",
                label="Mô-đun & Tách ngôn ngữ",
                score=1.0 if (language_ok and i18n_ok) else 0.0,
                passed=language_ok and i18n_ok,
                detail=(
                    "CLP thuần tiếng Anh; đủ khóa VI/EN"
                    if language_ok and i18n_ok
                    else f"VI-chars={not language_ok}, thiếu i18n={missing_i18n[:5]}"
                ),
            ),
        }

        rule_files = len(
            [p for p in self.kb_dir.rglob("*.clp") if "template" not in p.stem.lower()]
        )
        package_root = Path(__file__).resolve().parent.parent
        try:
            kb_label = "pyandes/" + self.kb_dir.relative_to(package_root).as_posix()
        except ValueError:
            kb_label = str(self.kb_dir)
        return EvaluationReport(
            problems=details,
            criteria=criteria,
            kb_dir=kb_label,
            rule_files=rule_files,
            rules_declared=len(names),
            trace_rules=len(trace_rules),
            error_rules=len(error_rules),
            rules_fired=len(fired & trace_rules),
            coverage_cases=coverage_cases,
            uncovered_rules=uncovered,
        )

    def evaluate_held_out(
        self, problems: Iterable[ProblemData], threshold: float = 0.9
    ) -> HeldOutReport:
        """Đo bộ held-out: tỉ lệ bài suy ra đúng đáp số, so với ngưỡng."""
        details = [self._evaluate_problem(p) for p in problems]
        return HeldOutReport(problems=details, threshold=threshold)
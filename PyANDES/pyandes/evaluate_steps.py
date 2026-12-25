# -*- coding: utf-8 -*-
"""CLI đánh giá baseline kiểm chứng từng bước giải (Step Verification Benchmark).

Cách dùng::

    python -m pyandes.evaluate_steps            # in báo cáo Markdown ra stdout
    python -m pyandes.evaluate_steps --write    # ghi docs/STEP_VERIFICATION_REPORT.md
    python -m pyandes.evaluate_steps --json out.json

Benchmark gồm các bài Cơ học (bài mẫu + ca coverage) và 10 biểu thức học sinh
mỗi bài thuộc 9 loại (đúng chuẩn, tương đương, thay số, sai dấu, sai phép toán,
sai thứ nguyên, trùng đáp số ngẫu nhiên, sai nguyên lý, đồng nhất thức).
Nhãn ``ground_truth`` là chuẩn quy ước, độc lập với engine; script chỉ *đo* hành vi
hiện tại của ``check_student_equation``.
"""
from __future__ import annotations

import argparse
import json
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional

from .core.schemas import ProblemData
from .engine.algebra import check_student_equation
from .engine.coverage_cases import coverage_problems
from .engine.inference import ClipsInferenceEngine
from .storage.problem_repo import ProblemRepository


def default_benchmark_path() -> Path:
    return Path(__file__).resolve().parent / "data" / "benchmark" / "steps_mechanics.json"


def default_heldout_benchmark_path() -> Path:
    return Path(__file__).resolve().parent / "data" / "benchmark" / "steps_mechanics_heldout.json"


def default_report_path() -> Path:
    return Path(__file__).resolve().parent.parent / "docs" / "STEP_VERIFICATION_REPORT.md"


@dataclass
class StepResult:
    step_id: str
    problem_id: str
    category: str
    student_eq: str
    ground_truth_valid: bool
    predicted_valid: bool
    error_kind: Optional[str] = None
    reason: str = ""

    @property
    def false_acceptance(self) -> bool:
        return (not self.ground_truth_valid) and self.predicted_valid

    @property
    def false_rejection(self) -> bool:
        return self.ground_truth_valid and (not self.predicted_valid)

    @property
    def correct(self) -> bool:
        return self.ground_truth_valid == self.predicted_valid


@dataclass
class BenchmarkReport:
    benchmark_name: str
    results: List[StepResult] = field(default_factory=list)
    metrics: Dict[str, object] = field(default_factory=dict)
    per_category: Dict[str, Dict[str, int]] = field(default_factory=dict)
    error_kind_counts: Dict[str, int] = field(default_factory=dict)
    note: str = ""

    def to_markdown(self) -> str:
        m = self.metrics
        lines: List[str] = []
        lines.append("# Step Verification Benchmark — Kết quả đánh giá")
        lines.append("")
        lines.append(f"- Bộ dữ liệu: `{self.benchmark_name}`")
        lines.append(f"- Tổng số mẫu: **{m['total']}** "
                     f"(đúng: {m['valid_total']}, sai: {m['invalid_total']})")
        lines.append("- Nhãn chuẩn (`ground_truth`) là quy ước độc lập với engine; "
                     "báo cáo đo hành vi `check_student_equation` hiện tại.")
        if self.note:
            lines.append(f"- Ghi chú: {self.note}")
        lines.append("")
        lines.append("## 1. Chỉ số tổng thể")
        lines.append("")
        lines.append("| Chỉ số | Giá trị |")
        lines.append("|---|---:|")
        lines.append(f"| Accuracy | {m['accuracy']:.3f} |")
        lines.append(f"| Macro-F1 | {m['macro_f1']:.3f} |")
        lines.append(f"| F1 (Valid) | {m['f1_valid']:.3f} |")
        lines.append(f"| F1 (Invalid) | {m['f1_invalid']:.3f} |")
        lines.append(f"| False Acceptance Rate (FAR ↓) | {m['far']:.3f} "
                     f"({m['false_acceptance']}/{m['invalid_total']}) |")
        lines.append(f"| False Rejection Rate (FRR ↓) | {m['frr']:.3f} "
                     f"({m['false_rejection']}/{m['valid_total']}) |")
        lines.append(f"| True Accept | {m['true_accept']} |")
        lines.append(f"| True Reject | {m['true_reject']} |")
        lines.append("")
        lines.append("## 2. Kết quả theo loại biểu thức")
        lines.append("")
        lines.append("| Loại | n | Đúng | Sai chấp nhận (FA) | Sai từ chối (FR) | Accuracy |")
        lines.append("|---|---:|---:|---:|---:|---:|")
        for cat, row in self.per_category.items():
            acc = row["correct"] / row["total"] if row["total"] else 0.0
            lines.append(
                f"| {cat} | {row['total']} | {row['correct']} | "
                f"{row['false_acceptance']} | {row['false_rejection']} | {acc:.3f} |"
            )
        lines.append("")
        lines.append("## 3. Phân bố `error_kind` dự đoán")
        lines.append("")
        lines.append("| error_kind | Số mẫu |")
        lines.append("|---|---:|")
        for kind, count in sorted(self.error_kind_counts.items(), key=lambda kv: (-kv[1], kv[0])):
            lines.append(f"| {kind} | {count} |")
        lines.append("")

        fa = [r for r in self.results if r.false_acceptance]
        lines.append(f"## 4. False Acceptance ({len(fa)} mẫu sai bị chấm Đúng)")
        lines.append("")
        if fa:
            lines.append("| Bước | Bài | Loại | Biểu thức | error_kind |")
            lines.append("|---|---|---|---|---|")
            for r in fa:
                lines.append(
                    f"| {r.step_id} | {r.problem_id} | {r.category} | "
                    f"`{r.student_eq}` | {r.error_kind or '—'} |"
                )
        else:
            lines.append("Không có.")
        lines.append("")

        fr = [r for r in self.results if r.false_rejection]
        lines.append(f"## 5. False Rejection ({len(fr)} mẫu đúng bị chấm Sai)")
        lines.append("")
        if fr:
            lines.append("| Bước | Bài | Loại | Biểu thức | error_kind |")
            lines.append("|---|---|---|---|---|")
            for r in fr:
                lines.append(
                    f"| {r.step_id} | {r.problem_id} | {r.category} | "
                    f"`{r.student_eq}` | {r.error_kind or '—'} |"
                )
        else:
            lines.append("Không có.")
        lines.append("")
        return "\n".join(lines)

    def to_json_dict(self) -> Dict[str, object]:
        return {
            "benchmark": self.benchmark_name,
            "metrics": self.metrics,
            "per_category": self.per_category,
            "error_kind_counts": self.error_kind_counts,
            "results": [
                {
                    "id": r.step_id,
                    "problem_id": r.problem_id,
                    "category": r.category,
                    "student_eq": r.student_eq,
                    "ground_truth_valid": r.ground_truth_valid,
                    "predicted_valid": r.predicted_valid,
                    "error_kind": r.error_kind,
                    "reason": r.reason,
                }
                for r in self.results
            ],
        }


def load_benchmark(path: Path) -> Dict[str, object]:
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    if "steps" not in data or "problems" not in data:
        raise ValueError(f"Benchmark không hợp lệ (thiếu 'steps'/'problems'): {path}")
    return data


def _resolve_problems(problem_meta: List[Dict[str, object]]) -> Dict[str, ProblemData]:
    repo = ProblemRepository()
    repo.reload()
    coverage = {p.id: p for p in coverage_problems()}
    resolved: Dict[str, ProblemData] = {}
    for meta in problem_meta:
        pid = str(meta["id"])
        source = meta.get("source", "sample")
        if source == "coverage":
            if pid not in coverage:
                raise KeyError(f"Không tìm thấy ca coverage '{pid}'")
            resolved[pid] = coverage[pid]
        else:
            resolved[pid] = repo.get(pid)
    return resolved


def evaluate_benchmark(
    benchmark: Dict[str, object],
    engine: Optional[ClipsInferenceEngine] = None,
) -> BenchmarkReport:
    """Chạy `check_student_equation` trên toàn bộ mẫu của benchmark."""
    engine = engine or ClipsInferenceEngine()
    problems = _resolve_problems(list(benchmark["problems"]))  # type: ignore[arg-type]
    graphs = {}
    for pid, prob in problems.items():
        graph = engine.solve(prob)
        if not graph.has_inferred_solution:
            raise RuntimeError(f"Engine không suy diễn được bài '{pid}' của benchmark")
        graphs[pid] = graph

    results: List[StepResult] = []
    for step in benchmark["steps"]:  # type: ignore[union-attr]
        pid = str(step["problem_id"])
        prob = problems[pid]
        graph = graphs[pid]
        givens_map = {g.name: g.value for g in prob.givens}
        units_map = {g.name: g.unit for g in prob.givens}
        res = check_student_equation(
            student_raw=str(step["student_eq"]),
            canonical_eqs=graph.equation_expressions(),
            givens=givens_map,
            target=prob.target,
            angle_units=units_map,
            target_unit=prob.unit,
            check_dimensions=(prob.subject in ("physics", "chemistry")),
            subject=prob.subject,
        )
        results.append(
            StepResult(
                step_id=str(step["id"]),
                problem_id=pid,
                category=str(step["category"]),
                student_eq=str(step["student_eq"]),
                ground_truth_valid=(str(step["ground_truth"]) == "valid"),
                predicted_valid=bool(res.valid),
                error_kind=res.error_kind,
                reason=res.reason,
            )
        )

    metrics, per_category, error_kind_counts = compute_metrics(results)
    return BenchmarkReport(
        benchmark_name=str(benchmark.get("name", "step-benchmark")),
        results=results,
        metrics=metrics,
        per_category=per_category,
        error_kind_counts=error_kind_counts,
        note=str(benchmark.get("note", "")),
    )


def _ratio(num: int, den: int) -> float:
    return (num / den) if den else 0.0


def compute_metrics(results: List[StepResult]):
    """Tính chỉ số phân loại Valid/Invalid và thống kê theo loại biểu thức."""
    total = len(results)
    valid_total = sum(1 for r in results if r.ground_truth_valid)
    invalid_total = total - valid_total

    true_accept = sum(1 for r in results if r.ground_truth_valid and r.predicted_valid)
    false_rejection = sum(1 for r in results if r.false_rejection)
    false_acceptance = sum(1 for r in results if r.false_acceptance)
    true_reject = sum(1 for r in results if (not r.ground_truth_valid) and (not r.predicted_valid))

    precision_valid = _ratio(true_accept, true_accept + false_acceptance)
    recall_valid = _ratio(true_accept, valid_total)
    f1_valid = (
        2 * precision_valid * recall_valid / (precision_valid + recall_valid)
        if (precision_valid + recall_valid)
        else 0.0
    )
    precision_invalid = _ratio(true_reject, true_reject + false_rejection)
    recall_invalid = _ratio(true_reject, invalid_total)
    f1_invalid = (
        2 * precision_invalid * recall_invalid / (precision_invalid + recall_invalid)
        if (precision_invalid + recall_invalid)
        else 0.0
    )

    metrics = {
        "total": total,
        "valid_total": valid_total,
        "invalid_total": invalid_total,
        "true_accept": true_accept,
        "true_reject": true_reject,
        "false_acceptance": false_acceptance,
        "false_rejection": false_rejection,
        "accuracy": _ratio(true_accept + true_reject, total),
        "macro_f1": (f1_valid + f1_invalid) / 2.0,
        "f1_valid": f1_valid,
        "f1_invalid": f1_invalid,
        "far": _ratio(false_acceptance, invalid_total),
        "frr": _ratio(false_rejection, valid_total),
    }

    per_category: Dict[str, Dict[str, int]] = {}
    for r in results:
        row = per_category.setdefault(
            r.category,
            {"total": 0, "correct": 0, "false_acceptance": 0, "false_rejection": 0},
        )
        row["total"] += 1
        if r.correct:
            row["correct"] += 1
        if r.false_acceptance:
            row["false_acceptance"] += 1
        if r.false_rejection:
            row["false_rejection"] += 1

    error_kind_counts: Dict[str, int] = {}
    for r in results:
        kind = r.error_kind or ("valid" if r.predicted_valid else "unknown")
        error_kind_counts[kind] = error_kind_counts.get(kind, 0) + 1

    return metrics, per_category, error_kind_counts


def main(argv=None) -> int:
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    parser = argparse.ArgumentParser(
        description="Đánh giá baseline kiểm chứng từng bước giải của PyANDES."
    )
    parser.add_argument(
        "--benchmark",
        default=str(default_benchmark_path()),
        help="Đường dẫn tệp benchmark JSON.",
    )
    parser.add_argument(
        "--write",
        action="store_true",
        help="Ghi báo cáo Markdown vào docs/STEP_BENCHMARK_BASELINE.md",
    )
    parser.add_argument(
        "--out",
        default=str(default_report_path()),
        help="Đường dẫn tệp báo cáo khi dùng --write.",
    )
    parser.add_argument(
        "--json",
        default="",
        help="Nếu đặt, ghi kết quả từng bước dạng JSON ra đường dẫn này.",
    )
    args = parser.parse_args(argv)

    benchmark = load_benchmark(Path(args.benchmark))
    report = evaluate_benchmark(benchmark)
    text = report.to_markdown()
    print(text)

    if args.write:
        out = Path(args.out)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(text + "\n", encoding="utf-8")
        print(f"\nĐã ghi báo cáo: {out}")

    if args.json:
        out_json = Path(args.json)
        out_json.parent.mkdir(parents=True, exist_ok=True)
        out_json.write_text(
            json.dumps(report.to_json_dict(), ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
        print(f"Đã ghi JSON kết quả: {out_json}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())

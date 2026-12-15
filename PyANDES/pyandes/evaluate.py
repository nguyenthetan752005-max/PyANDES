# -*- coding: utf-8 -*-
"""CLI đánh giá Cơ sở Tri thức PyANDES (5 tiêu chí) và in báo cáo Markdown.

Cách dùng::

    python -m pyandes.evaluate            # in báo cáo ra stdout
    python -m pyandes.evaluate --write    # ghi thêm docs/KB_EVALUATION.md
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .core.schemas import ProblemData
from .engine.coverage_cases import coverage_problems
from .engine.evaluation import KnowledgeBaseEvaluator
from .storage.problem_repo import ProblemRepository, validate_problem_dict


def default_report_path() -> Path:
    return Path(__file__).resolve().parent.parent / "docs" / "KB_EVALUATION.md"


def default_held_out_dir() -> Path:
    return Path(__file__).resolve().parent / "data" / "held_out"


def default_held_out_report_path() -> Path:
    return Path(__file__).resolve().parent.parent / "docs" / "KB_HELDOUT.md"


def load_held_out(directory: Path):
    """Nạp bộ đề held-out từ thư mục JSON; trả về (problems, errors)."""
    problems = []
    errors = []
    for path in sorted(Path(directory).glob("*.json")):
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            errs = validate_problem_dict(data)
            if errs:
                errors.append(f"{path.name}: {errs}")
                continue
            problems.append(ProblemData.from_dict(data))
        except Exception as exc:  # noqa: BLE001 - báo lỗi, không làm sập CLI
            errors.append(f"{path.name}: {exc}")
    return problems, errors


def main(argv=None) -> int:
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    parser = argparse.ArgumentParser(
        description="Đánh giá định lượng Cơ sở Tri thức PyANDES (5 tiêu chí)."
    )
    parser.add_argument(
        "--write",
        action="store_true",
        help="Ghi báo cáo Markdown vào docs/KB_EVALUATION.md",
    )
    parser.add_argument(
        "--out",
        default=str(default_report_path()),
        help="Đường dẫn tệp báo cáo khi dùng --write",
    )
    parser.add_argument(
        "--held-out",
        action="store_true",
        help="Chạy bộ đề held-out độc lập và báo tỉ lệ giải đúng (tổng quát hoá).",
    )
    parser.add_argument(
        "--held-out-dir",
        default=str(default_held_out_dir()),
        help="Thư mục chứa đề held-out (*.json).",
    )
    parser.add_argument(
        "--threshold",
        type=float,
        default=0.9,
        help="Ngưỡng tỉ lệ đúng để coi là đạt (mặc định 0.9).",
    )
    parser.add_argument(
        "--held-out-out",
        default=str(default_held_out_report_path()),
        help="Đường dẫn báo cáo held-out khi dùng --write.",
    )
    args = parser.parse_args(argv)

    if args.held_out:
        problems, errors = load_held_out(Path(args.held_out_dir))
        if errors:
            print(f"Cảnh báo nạp held-out: {errors}")
        report = KnowledgeBaseEvaluator().evaluate_held_out(
            problems, threshold=args.threshold
        )
        text = report.to_markdown()
        print(text)
        if args.write:
            out = Path(args.held_out_out)
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_text(text + "\n", encoding="utf-8")
            print(f"\nĐã ghi báo cáo held-out: {out}")
        return 0 if report.passed else 1

    repo = ProblemRepository()
    load_errors = repo.reload()
    if load_errors:
        print(f"Cảnh báo nạp bài tập: {load_errors}")

    report = KnowledgeBaseEvaluator().evaluate(
        repo.all_problems(),
        coverage_problems=coverage_problems(),
    )
    text = report.to_markdown()
    print(text)

    if args.write:
        out = Path(args.out)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(text + "\n", encoding="utf-8")
        print(f"\nĐã ghi báo cáo: {out}")

    return 0 if report.all_passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
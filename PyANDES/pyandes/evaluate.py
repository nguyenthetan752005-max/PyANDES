# -*- coding: utf-8 -*-
"""CLI đánh giá Cơ sở Tri thức PyANDES (5 tiêu chí) và in báo cáo Markdown.

Cách dùng::

    python -m pyandes.evaluate            # in báo cáo ra stdout
    python -m pyandes.evaluate --write    # ghi thêm docs/KB_EVALUATION.md
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .engine.coverage_cases import coverage_problems
from .engine.evaluation import KnowledgeBaseEvaluator
from .storage.problem_repo import ProblemRepository


def default_report_path() -> Path:
    return Path(__file__).resolve().parent.parent / "docs" / "KB_EVALUATION.md"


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
    args = parser.parse_args(argv)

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
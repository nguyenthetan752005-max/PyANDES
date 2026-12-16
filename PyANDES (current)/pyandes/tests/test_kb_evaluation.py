# -*- coding: utf-8 -*-
"""Kiểm thử công cụ đánh giá Cơ sở Tri thức (5 tiêu chí Kỹ nghệ Tri thức)."""
from __future__ import annotations

from pyandes.engine.coverage_cases import coverage_problems
from pyandes.engine.evaluation import KnowledgeBaseEvaluator
from pyandes.storage.problem_repo import ProblemRepository


def _report():
    repo = ProblemRepository()
    assert not repo.reload()
    return KnowledgeBaseEvaluator().evaluate(
        repo.all_problems(), coverage_problems=coverage_problems()
    )


def test_report_covers_five_criteria_and_all_pass():
    report = _report()
    expected = {
        "soundness",
        "coverage",
        "consistency",
        "non_redundancy",
        "modularity_i18n",
    }
    assert set(report.criteria.keys()) == expected
    assert report.all_passed

    assert report.criteria["soundness"].score == 1.0
    assert report.criteria["coverage"].score == 1.0
    assert report.criteria["consistency"].score == 1.0
    assert report.criteria["non_redundancy"].passed
    assert report.criteria["modularity_i18n"].passed


def test_markdown_report_contains_problem_rows():
    md = _report().to_markdown()
    assert "Năm tiêu chí chất lượng" in md
    assert "`fma`" in md
    assert "Độ phủ luật" in md


def test_rule_coverage_is_reported():
    report = _report()
    assert report.rule_files > 0
    assert report.rules_declared > 0
    assert report.trace_rules > 0
    assert report.coverage_cases > 50
    assert report.rules_fired == report.trace_rules
    assert report.uncovered_rules == []
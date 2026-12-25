# -*- coding: utf-8 -*-
"""Kiểm thử nền tảng benchmark kiểm chứng từng bước giải (baseline)."""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from pyandes.engine.algebra import check_student_equation, parse_equation
from pyandes.evaluate_steps import (
    StepResult,
    compute_metrics,
    default_benchmark_path,
    default_heldout_benchmark_path,
    evaluate_benchmark,
    load_benchmark,
)

VALID_CATEGORIES = {"correct", "equivalent", "numeric_substitution"}
INVALID_CATEGORIES = {
    "sign_error",
    "wrong_operation",
    "dimensional_error",
    "coincidence",
    "wrong_principle",
    "trivial",
}
EXPECTED_CATEGORIES = VALID_CATEGORIES | INVALID_CATEGORIES
EXPECTED_PROBLEMS = 25
EXPECTED_STEPS = 250


@pytest.fixture(scope="module")
def benchmark():
    return load_benchmark(Path(default_benchmark_path()))


def test_benchmark_structure_and_labels(benchmark):
    problems = benchmark["problems"]
    steps = benchmark["steps"]
    assert len(problems) == EXPECTED_PROBLEMS
    assert len(steps) == EXPECTED_STEPS

    problem_ids = {p["id"] for p in problems}
    assert len(problem_ids) == EXPECTED_PROBLEMS
    assert {s["category"] for s in steps} == EXPECTED_CATEGORIES

    ids = [s["id"] for s in steps]
    assert len(ids) == len(set(ids)), "step id phải duy nhất"

    per_problem: dict[str, int] = {}
    for s in steps:
        assert s["problem_id"] in problem_ids
        per_problem[s["problem_id"]] = per_problem.get(s["problem_id"], 0) + 1
        if s["category"] in VALID_CATEGORIES:
            assert s["ground_truth"] == "valid", s
        else:
            assert s["ground_truth"] == "invalid", s
        assert parse_equation(s["student_eq"]) is not None, s
    assert all(count == 10 for count in per_problem.values())


def test_compute_metrics_math():
    results = [
        StepResult("a", "p", "correct", "x = 1", True, True),
        StepResult("b", "p", "sign_error", "x = -1", False, False, "sign_error"),
        StepResult("c", "p", "coincidence", "x = 2", False, True),
        StepResult("d", "p", "numeric_substitution", "x = 1 + 0", True, False, "wrong"),
    ]
    metrics, per_category, kinds = compute_metrics(results)
    assert metrics["total"] == 4
    assert metrics["valid_total"] == 2
    assert metrics["invalid_total"] == 2
    assert metrics["true_accept"] == 1
    assert metrics["true_reject"] == 1
    assert metrics["false_acceptance"] == 1
    assert metrics["false_rejection"] == 1
    assert metrics["accuracy"] == pytest.approx(0.5)
    assert metrics["far"] == pytest.approx(0.5)
    assert metrics["frr"] == pytest.approx(0.5)
    assert per_category["coincidence"]["false_acceptance"] == 1
    assert per_category["numeric_substitution"]["false_rejection"] == 1
    assert kinds["sign_error"] == 1
    assert kinds["valid"] == 2


def test_evaluate_benchmark_runs_subset(benchmark):
    subset_ids = {"fma", "momentum"}
    subset = {
        **benchmark,
        "problems": [p for p in benchmark["problems"] if p["id"] in subset_ids],
        "steps": [s for s in benchmark["steps"] if s["problem_id"] in subset_ids],
    }
    report = evaluate_benchmark(subset)
    assert len(report.results) == 20
    m = report.metrics
    assert m["total"] == 20
    assert m["valid_total"] == 8
    assert m["invalid_total"] == 12
    assert m["true_accept"] + m["false_rejection"] == m["valid_total"]
    assert m["true_reject"] + m["false_acceptance"] == m["invalid_total"]
    assert m["accuracy"] == pytest.approx(
        (m["true_accept"] + m["true_reject"]) / 20
    )
    md = report.to_markdown()
    for heading in (
        "Chỉ số tổng thể",
        "Kết quả theo loại biểu thức",
        "False Acceptance",
        "False Rejection",
    ):
        assert heading in md
    json_dict = report.to_json_dict()
    assert len(json_dict["results"]) == 20
    json.dumps(json_dict, ensure_ascii=False)


def test_wrong_formula_coinciding_numerically_is_not_accepted():
    cases = [
        ("a = F - m", ["F = m * a"], {"F": 4.0, "m": 2.0}, "a"),
        ("a = m + 3", ["F = m * a"], {"F": 10.0, "m": 2.0}, "a"),
        ("v = v0 + t + 3", ["v = v0 + a * t"], {"v0": 5.0, "a": 2.0, "t": 3.0}, "v"),
        ("p = m + 4", ["p = m * v"], {"m": 2.0, "v": 3.0}, "p"),
    ]
    for expr, canon, givens, target in cases:
        res = check_student_equation(expr, canon, givens, target)
        assert res.valid is False, f"'{expr}' là công thức sai, không được chấp nhận"


def test_valid_numeric_substitution_is_still_accepted():
    cases = [
        ("a = F / 2", ["F = m * a"], {"F": 10.0, "m": 2.0}, "a"),
        ("10 = 2 * a", ["F = m * a"], {"F": 10.0, "m": 2.0}, "a"),
        ("v = a * t + 5", ["v = v0 + a * t"], {"v0": 5.0, "a": 2.0, "t": 3.0}, "v"),
        ("p = m * 3", ["p = m * v"], {"m": 2.0, "v": 3.0}, "p"),
    ]
    for expr, canon, givens, target in cases:
        res = check_student_equation(expr, canon, givens, target)
        assert res.valid is True, f"'{expr}' là bước thay số hợp lệ, phải được chấp nhận"


@pytest.fixture(scope="module")
def heldout_benchmark():
    return load_benchmark(Path(default_heldout_benchmark_path()))


def test_heldout_benchmark_structure_and_labels(heldout_benchmark):
    problems = heldout_benchmark["problems"]
    steps = heldout_benchmark["steps"]
    assert len(problems) == 10
    assert len(steps) == 100
    main_ids = {
        p["id"]
        for p in load_benchmark(Path(default_benchmark_path()))["problems"]
    }
    heldout_ids = {p["id"] for p in problems}
    assert not (main_ids & heldout_ids), "tập held-out phải dùng dạng bài chưa có trong bộ chính"
    assert {s["category"] for s in steps} == EXPECTED_CATEGORIES
    for s in steps:
        assert s["problem_id"] in heldout_ids
        if s["category"] in VALID_CATEGORIES:
            assert s["ground_truth"] == "valid", s
        else:
            assert s["ground_truth"] == "invalid", s
        assert parse_equation(s["student_eq"]) is not None, s


def test_heldout_evaluation_generalizes(heldout_benchmark):
    report = evaluate_benchmark(heldout_benchmark)
    m = report.metrics
    assert m["total"] == 100
    assert m["valid_total"] == 40
    assert m["invalid_total"] == 60
    assert m["false_acceptance"] == 0, [r.step_id for r in report.results if r.false_acceptance]
    assert m["false_rejection"] == 0, [r.step_id for r in report.results if r.false_rejection]
    assert m["accuracy"] == pytest.approx(1.0)

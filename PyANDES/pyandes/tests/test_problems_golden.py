# -*- coding: utf-8 -*-
"""Golden test: mọi bài trong `data/problems` phải suy diễn đúng `answer` đã khai báo."""
from __future__ import annotations

from pyandes.engine.inference import ClipsInferenceEngine
from pyandes.storage.problem_repo import ProblemRepository


def test_all_problems_derive_declared_answer():
    repo = ProblemRepository()
    load_errors = repo.reload()
    assert not load_errors, f"Lỗi nạp bài tập: {load_errors}"

    engine = ClipsInferenceEngine()
    failures = []
    for problem in repo.all_problems():
        graph = engine.solve(problem)
        got = graph.derived_answer
        tol = max(1e-6, abs(problem.answer) * 0.01)
        if got is None or abs(got - problem.answer) > tol:
            failures.append((problem.id, got, problem.answer))

    assert not failures, f"Bài suy diễn sai đáp số: {failures}"
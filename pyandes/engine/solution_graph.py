# -*- coding: utf-8 -*-
"""Đồ thị lời giải (SolutionGraph) — phiên bản Python gọn nhẹ của Andes BubbleGraph."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Optional

from ..core.schemas import VectorSpec


@dataclass
class VectorNode:
    spec: VectorSpec
    rule: str
    hints: List[str] = field(default_factory=list)


@dataclass
class EquationNode:
    id: str
    principle: str
    expr: str
    rule: str
    deps: List[str] = field(default_factory=list)
    hints: List[str] = field(default_factory=list)


@dataclass
class TraceEntry:
    step_no: int
    rule: str
    principle: str
    detail: str


@dataclass
class SolutionGraph:
    """Kết quả suy luận từ CLIPSpy + SymPy cho một bài toán cụ thể."""

    problem_id: str
    scenario_kind: str
    input_facts: List[str] = field(default_factory=list)
    vectors: List[VectorNode] = field(default_factory=list)
    equations: List[EquationNode] = field(default_factory=list)
    trace: List[TraceEntry] = field(default_factory=list)
    symbolic_solutions: Dict[str, str] = field(default_factory=dict)
    derived_answer: Optional[float] = None

    @property
    def has_inferred_solution(self) -> bool:
        return bool(self.equations)

    def equation_expressions(self) -> List[str]:
        return [e.expr for e in self.equations]

    def summary_lines(self) -> List[str]:
        lines = [f"Kịch bản suy luận: {self.scenario_kind}"]
        for t in self.trace:
            lines.append(f"  {t.step_no}. [{t.principle}] {t.detail}")
        if self.derived_answer is not None:
            lines.append(f"  => Đáp số SymPy giải được: {self.derived_answer:.4g}")
        return lines


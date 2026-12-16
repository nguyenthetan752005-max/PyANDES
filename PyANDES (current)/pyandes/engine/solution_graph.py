# -*- coding: utf-8 -*-
"""Đồ thị lời giải (SolutionGraph) — phiên bản Python gọn nhẹ của Andes BubbleGraph.

Lưu khóa i18n chuẩn (language-agnostic) từ CLIPSpy và giải mã theo ngôn ngữ hiện hành qua `tr()`.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Optional

from ..core.i18n import tr
from ..core.schemas import VectorSpec


def _resolve_params(params: Dict[str, str]) -> Dict[str, str]:
    """Dịch các tham số có sẵn khóa con (vd dir='right' -> 'hướng sang phải' / 'pointing right')."""
    out = dict(params)
    if "dir" in out:
        d = out["dir"].lower()
        if d in ("right", "left", "up", "down"):
            out["dir"] = tr(f"dir.{d}")
    return out


def _resolve_hints(
    hint_key: str,
    hint_params: Dict[str, str],
    fallback_hints: List[str],
) -> List[str]:
    if hint_key:
        resolved_params = _resolve_params(hint_params)
        out: List[str] = []
        for lvl in (1, 2, 3):
            k = f"{hint_key}.{lvl}"
            txt = tr(k, **resolved_params)
            if txt != k:
                out.append(txt)
        if out:
            return out
    return list(fallback_hints)


@dataclass
class VectorNode:
    spec: VectorSpec
    rule: str
    hint_key: str = ""
    hint_params: Dict[str, str] = field(default_factory=dict)
    _fallback_hints: List[str] = field(default_factory=list)

    @property
    def hints(self) -> List[str]:
        return _resolve_hints(self.hint_key, self.hint_params, self._fallback_hints)


@dataclass
class EquationNode:
    id: str
    principle_key: str
    expr: str
    rule: str
    deps: List[str] = field(default_factory=list)
    hint_key: str = ""
    hint_params: Dict[str, str] = field(default_factory=dict)
    _fallback_hints: List[str] = field(default_factory=list)

    @property
    def principle(self) -> str:
        return tr(self.principle_key) if self.principle_key else ""

    @property
    def hints(self) -> List[str]:
        return _resolve_hints(self.hint_key, self.hint_params, self._fallback_hints)


@dataclass
class TraceEntry:
    step_no: int
    rule: str
    principle_key: str
    detail_key: str
    detail_params: Dict[str, str] = field(default_factory=dict)

    @property
    def principle(self) -> str:
        return tr(self.principle_key) if self.principle_key else ""

    @property
    def detail(self) -> str:
        if not self.detail_key:
            return ""
        return tr(self.detail_key, **_resolve_params(self.detail_params))


@dataclass
class ErrorRuleNode:
    """Luật chẩn đoán lỗi sai suy diễn từ KB (ánh xạ `KB/errors.cl` của Andes)."""

    id: str
    step_key: str
    kind: str
    needle: str
    msg_key: str
    msg_params: Dict[str, str] = field(default_factory=dict)
    rule: str = ""

    @property
    def message(self) -> str:
        if not self.msg_key:
            return ""
        return tr(self.msg_key, **_resolve_params(self.msg_params))


@dataclass
class SolutionGraph:
    """Kết quả suy luận từ CLIPSpy + SymPy cho một bài toán cụ thể."""

    problem_id: str
    scenario_kind: str
    input_facts: List[str] = field(default_factory=list)
    vectors: List[VectorNode] = field(default_factory=list)
    equations: List[EquationNode] = field(default_factory=list)
    error_rules: List[ErrorRuleNode] = field(default_factory=list)
    trace: List[TraceEntry] = field(default_factory=list)
    symbolic_solutions: Dict[str, str] = field(default_factory=dict)
    derived_answer: Optional[float] = None

    @property
    def has_inferred_solution(self) -> bool:
        return bool(self.equations)

    def equation_expressions(self) -> List[str]:
        return [e.expr for e in self.equations]

    def summary_lines(self) -> List[str]:
        lines = [tr("kb.summary.scenario", kind=self.scenario_kind)]
        for t in self.trace:
            lines.append(f"  {t.step_no}. [{t.principle}] {t.detail}")
        if self.derived_answer is not None:
            lines.append(tr("kb.summary.derived", ans=f"{self.derived_answer:.4g}"))
        return lines

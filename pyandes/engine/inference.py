# -*- coding: utf-8 -*-
"""Bộ máy suy luận dựa trên tập luật chuyên gia CLIPSpy + SymPy (tuân thủ OCP).

Quy trình (ánh xạ trực tiếp SGG của Andes gốc):
1. Tự động nạp `kb/templates.clp` và toàn bộ các tệp luật `kb/*.clp` (Open/Closed:
   thêm chuyên đề mới như `work_energy.clp`, `optics.clp` không cần sửa code Python).
2. Nạp sự kiện đầu vào từ `ProblemData`: ưu tiên `problem.scenario` & `problem.facts`
   tường minh (giống `Knowledge/Problem.cl`), chỉ dùng bộ suy đoán fallback cho bài cũ.
3. Chạy suy diễn tiến `env.run()` và trích xuất `SolutionGraph` (lưu khóa i18n chuẩn).
4. Dùng `engine/algebra.py` (SymPy) giải hệ phương trình suy diễn ra nghiệm ký hiệu & số.
"""
from __future__ import annotations

from pathlib import Path
from typing import Dict, List

import clips

from ..core.schemas import ProblemData, QuantityKind, VectorSpec, norm_label
from .algebra import solve_numeric_target, solve_symbolic_system
from .solution_graph import EquationNode, SolutionGraph, TraceEntry, VectorNode


def default_kb_dir() -> Path:
    return Path(__file__).resolve().parent.parent / "kb"


def _parse_kv_params(items) -> Dict[str, str]:
    """Chuyển multislot CLIPS kiểu `("sym=F" "dir=right")` thành dict `{"sym": "F", "dir": "right"}`."""
    params: Dict[str, str] = {}
    for raw in items:
        s = str(raw)
        if "=" in s:
            k, v = s.split("=", 1)
            params[k.strip()] = v.strip()
    return params


class ClipsInferenceEngine:
    """Bộ suy luận hệ chuyên gia dùng CLIPSpy + SymPy, tự động nạp mọi file luật `*.clp`."""

    def __init__(self, kb_dir: Path | None = None) -> None:
        self.kb_dir = Path(kb_dir) if kb_dir else default_kb_dir()
        self.templates_file = self.kb_dir / "templates.clp"

    def rule_files(self) -> List[Path]:
        """Tự động khám phá tất cả tệp luật `*.clp` trong `kb_dir` (trừ `templates.clp`)."""
        if not self.kb_dir.exists():
            return []
        return sorted(
            p for p in self.kb_dir.glob("*.clp") if p.name != "templates.clp"
        )

    @property
    def rules_file(self) -> Path:
        """Giữ tương thích ngược: trả về tệp luật đầu tiên (thường là `mechanics.clp`)."""
        files = self.rule_files()
        return files[0] if files else (self.kb_dir / "mechanics.clp")

    def solve(self, problem: ProblemData) -> SolutionGraph:
        env = clips.Environment()
        env.load(str(self.templates_file))
        for rf in self.rule_files():
            env.load(str(rf))
        env.reset()

        scenario = problem.scenario or self._infer_scenario(problem)
        asserted_facts = self._assert_problem_facts(env, problem, scenario)
        env.run()

        graph = self._extract_graph(env, problem, scenario)
        graph.input_facts = asserted_facts

        # Dùng SymPy giải hệ phương trình mà CLIPSpy vừa suy diễn ra
        if graph.equations:
            givens_map = {g.name: g.value for g in problem.givens}
            units_map = {g.name: g.unit for g in problem.givens}
            eq_exprs = graph.equation_expressions()
            sym_sols = solve_symbolic_system(eq_exprs, givens_map.keys())
            graph.symbolic_solutions = {k.name: str(v) for k, v in sym_sols.items()}
            graph.derived_answer = solve_numeric_target(
                eq_exprs, givens_map, problem.target, angle_units=units_map
            )

        return graph

    @staticmethod
    def _infer_scenario(problem: ProblemData) -> str:
        """Fallback nhẹ cho các bài JSON cũ chưa khai báo tường minh `scenario`/`facts`."""
        given_names = {norm_label(g.name) for g in problem.givens}
        target = norm_label(problem.target)
        text = f"{problem.id} {problem.title} {problem.statement}".lower()

        if "d" in given_names and "theta" in given_names and target in ("dy", "dx"):
            return "vector-projection"
        if ("alpha" in given_names or "incline" in text) and "g" in given_names:
            return "inclined-plane"
        if "v0" in given_names and "a" in given_names and "t" in given_names and target == "v":
            return "kinematics"
        if "f" in given_names and "m" in given_names and target == "a":
            return "horizontal-pull"
        return "generic"

    @staticmethod
    def _assert_problem_facts(
        env: clips.Environment, problem: ProblemData, scenario: str
    ) -> List[str]:
        facts_out: List[str] = []

        def _add(fact_str: str) -> None:
            env.assert_string(fact_str)
            facts_out.append(fact_str)

        _add(f'(problem-scenario (id "{problem.id}") (kind {scenario}))')

        if problem.facts:
            # Ưu tiên sự kiện tri thức tường minh khai báo trong đề bài (giống Andes Problem.cl)
            for raw_fact in problem.facts:
                cleaned = raw_fact.strip()
                if cleaned:
                    _add(cleaned)
        else:
            # Fallback sinh sự kiện mặc định cho các bài JSON cơ bản không khai báo `facts`
            given_names = {norm_label(g.name) for g in problem.givens}
            has_mu = "mu" in given_names

            if "m" in given_names:
                _add('(body (name "block") (mass-var "m"))')

            if scenario == "horizontal-pull":
                fric = "yes" if has_mu else "no"
                _add(f"(surface (kind horizontal) (has-friction {fric}))")
                direction = "right"
                for spec in problem.vector_specs:
                    if norm_label(spec.label) == "f" and spec.direction in (
                        "right",
                        "left",
                        "up",
                        "down",
                    ):
                        direction = spec.direction
                _add(f'(applied-force (symbol "F") (direction {direction}))')
            elif scenario == "inclined-plane":
                fric = "yes" if has_mu else "no"
                _add(f'(surface (kind inclined) (has-friction {fric}) (angle-var "alpha"))')

        for g in problem.givens:
            unit = (g.unit or "").replace('"', "")
            _add(f'(given (symbol "{g.name}") (value {float(g.value)}) (unit "{unit}"))')

        t_unit = (problem.unit or "").replace('"', "")
        _add(f'(goal (symbol "{problem.target}") (unit "{t_unit}"))')
        return facts_out

    @staticmethod
    def _extract_graph(
        env: clips.Environment, problem: ProblemData, scenario: str
    ) -> SolutionGraph:
        graph = SolutionGraph(problem_id=problem.id, scenario_kind=scenario)
        trace_idx = 0

        for fact in env.facts():
            tpl = fact.template.name
            if tpl == "vector-goal":
                ang = float(fact["angle-deg"])
                spec = VectorSpec(
                    label=str(fact["symbol"]),
                    direction=str(fact["direction"]),
                    angle_deg=ang if ang >= 0.0 else None,
                    angle_tolerance=float(fact["angle-tol"]),
                    quantity_kind=QuantityKind.normalize(str(fact["quantity-kind"])),
                    optional=(str(fact["optional"]) == "yes"),
                )
                graph.vectors.append(
                    VectorNode(
                        spec=spec,
                        rule=str(fact["rule"]),
                        hint_key=str(fact["hint-key"]),
                        hint_params=_parse_kv_params(fact["hint-params"]),
                    )
                )
            elif tpl == "equation-derived":
                graph.equations.append(
                    EquationNode(
                        id=str(fact["id"]),
                        principle_key=str(fact["principle-key"]),
                        expr=str(fact["expr"]),
                        rule=str(fact["rule"]),
                        deps=[str(d) for d in fact["deps"]],
                        hint_key=str(fact["hint-key"]),
                        hint_params=_parse_kv_params(fact["hint-params"]),
                    )
                )
            elif tpl == "trace-step":
                trace_idx += 1
                graph.trace.append(
                    TraceEntry(
                        step_no=trace_idx,
                        rule=str(fact["rule"]),
                        principle_key=str(fact["principle-key"]),
                        detail_key=str(fact["detail-key"]),
                        detail_params=_parse_kv_params(fact["detail-params"]),
                    )
                )

        return graph

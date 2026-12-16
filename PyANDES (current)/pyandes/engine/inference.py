# -*- coding: utf-8 -*-
"""Bộ máy suy luận dựa trên tập luật chuyên gia CLIPSpy + SymPy (Đa môn học & OCP).

Quy trình (ánh xạ trực tiếp SGG của Andes gốc, mở rộng đa môn):
1. Tự động nạp tầng `kb/general/` (templates & luật chung) + tầng `kb/<subject>/`
   (templates & luật riêng của môn: `physics`, `math`, `chemistry`, ...).
   Nhờ tách theo thư mục môn học, các ký hiệu trùng tên giữa các môn (vd `m`, `P`, `c`)
   không bao giờ xung đột nhau. Hỗ trợ tương thích ngược với thư mục `kb_dir` phẳng.
2. Cache danh sách tệp & nội dung `.clp` theo chữ ký mtime để chuyển bài mượt hơn.
3. Nạp sự kiện đầu vào từ `ProblemData` có bọc chống crash khi gặp fact JSON lỗi cú pháp.
4. Chạy suy diễn tiến `env.run()`, trích xuất `SolutionGraph` (khóa i18n chuẩn)
   và dùng SymPy giải nghiệm ký hiệu & đáp số số học.
"""
from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Dict, List, Tuple

import clips

from ..core.schemas import ProblemData, QuantityKind, VectorSpec, norm_label
from .algebra import solve_numeric_target, solve_symbolic_system
from .solution_graph import (
    EquationNode,
    ErrorRuleNode,
    SolutionGraph,
    TraceEntry,
    VectorNode,
)


def default_kb_dir() -> Path:
    return Path(__file__).resolve().parent.parent / "kb"


def default_scenarios_path() -> Path:
    """Registry dữ liệu ánh xạ `scenario -> fact mặc định` (không hardcode trong Python)."""
    return Path(__file__).resolve().parent.parent / "data" / "scenarios.json"


_SCENARIO_CACHE: Dict[str, Tuple[int, dict]] = {}


def _load_scenario_registry() -> Dict[str, dict]:
    """Đọc registry scenario, cache theo mtime; lỗi cấu hình được báo rõ ràng."""
    path = default_scenarios_path()
    if not path.exists():
        return {}
    try:
        mtime = path.stat().st_mtime_ns
        cached = _SCENARIO_CACHE.get(str(path))
        if cached is not None and cached[0] == mtime:
            return cached[1]
        data = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(data, dict):
            raise ValueError("root JSON value must be an object")
        _SCENARIO_CACHE[str(path)] = (mtime, data)
        return data
    except Exception as exc:
        raise RuntimeError(f"Invalid scenario registry '{path}': {exc}") from exc


def _parse_kv_params(items) -> Dict[str, str]:
    """Chuyển multislot CLIPS kiểu `("sym=F" "dir=right")` thành dict `{"sym": "F", "dir": "right"}`."""
    params: Dict[str, str] = {}
    for raw in items:
        s = str(raw)
        if "=" in s:
            k, v = s.split("=", 1)
            params[k.strip()] = v.strip()
    return params


def _symbol_map_pairs(problem: ProblemData) -> List[Tuple[str, str]]:
    """Cặp (canonical, display) hợp lệ từ `problem.symbol_map` (bỏ rỗng/trùng)."""
    pairs: List[Tuple[str, str]] = []
    for canonical, display in (problem.symbol_map or {}).items():
        c = str(canonical).strip()
        d = str(display).strip()
        if c and d and c != d:
            pairs.append((c, d))
    return pairs


def _order_clp_files(directory: Path) -> List[Path]:
    """Nạp đệ quy mọi tệp `.clp` dưới `directory` (kể cả thư mục con).

    Thứ tự xác định: mọi tệp `*template*` trước, rồi tới luật; trong mỗi nhóm
    sắp theo đường dẫn tương đối để kết quả ổn định giữa các lần chạy.
    """
    if not directory.exists():
        return []
    files = sorted(
        directory.rglob("*.clp"),
        key=lambda p: str(p.relative_to(directory)).lower(),
    )
    templates = [p for p in files if "template" in p.stem.lower()]
    rules = [p for p in files if "template" not in p.stem.lower()]
    return templates + rules


class ClipsInferenceEngine:
    """Bộ suy luận hệ chuyên gia CLIPSpy + SymPy hỗ trợ KB phân tầng theo môn học."""

    def __init__(self, kb_dir: Path | None = None) -> None:
        self.kb_dir = Path(kb_dir) if kb_dir else default_kb_dir()
        # Cache (subject -> (mtime_sig, ordered_paths)) để tránh quét đĩa lặp lại
        self._file_cache: Dict[str, Tuple[Tuple[Tuple[str, int], ...], List[Path]]] = {}

    @property
    def templates_file(self) -> Path:
        """Trả về tệp template gốc (`kb/general/templates.clp` hoặc `kb/templates.clp`)."""
        gen = self.kb_dir / "general" / "templates.clp"
        return gen if gen.exists() else (self.kb_dir / "templates.clp")

    def _discover_ordered_files(self, subject: str = "physics") -> List[Path]:
        """Khám phá thứ tự nạp: `general/**` -> `<subject>/**` (đệ quy; hoặc phẳng nếu `kb_dir` tùy biến)."""
        if not self.kb_dir.exists():
            return []
        subj = (subject or "physics").strip().lower()
        gen_dir = self.kb_dir / "general"
        if gen_dir.is_dir():
            ordered: List[Path] = []
            ordered.extend(_order_clp_files(gen_dir))
            subj_dir = self.kb_dir / subj
            if subj_dir.is_dir() and subj_dir != gen_dir:
                ordered.extend(_order_clp_files(subj_dir))
            return ordered
        # Tương thích ngược với thư mục phẳng (dùng trong test tạm)
        return _order_clp_files(self.kb_dir)

    def loaded_files_for(self, subject: str = "physics") -> List[Path]:
        subj = (subject or "physics").strip().lower()
        files = self._discover_ordered_files(subj)
        sig = tuple((str(p), p.stat().st_mtime_ns) for p in files if p.exists())
        cached = self._file_cache.get(subj)
        if cached is not None and cached[0] == sig:
            return list(cached[1])
        self._file_cache[subj] = (sig, files)
        return list(files)

    def rule_files(self, subject: str = "physics") -> List[Path]:
        """Trả về các tệp luật (không tính `*templates*.clp`) nạp cho môn `subject`."""
        return [
            p
            for p in self.loaded_files_for(subject)
            if "template" not in p.stem.lower()
        ]

    @property
    def rules_file(self) -> Path:
        """Tương thích ngược: trả về tệp luật đầu tiên của môn mặc định (`physics`)."""
        files = self.rule_files("physics")
        return files[0] if files else (self.kb_dir / "physics" / "mechanics" / "dynamics.clp")

    def solve(self, problem: ProblemData) -> SolutionGraph:
        subject = (problem.subject or "physics").strip().lower()
        env = clips.Environment()
        for clp_path in self.loaded_files_for(subject):
            env.load(str(clp_path))
        env.reset()

        scenario = problem.scenario or self._infer_scenario(problem)
        asserted_facts, warnings = self._assert_problem_facts(env, problem, scenario, subject)
        env.run()

        graph = self._extract_graph(env, problem, scenario)
        graph.input_facts = asserted_facts
        for w in warnings:
            graph.trace.append(
                TraceEntry(
                    step_no=len(graph.trace) + 1,
                    rule="fact-validator",
                    principle_key="kb.p.warning",
                    detail_key=w,
                )
            )

        # Dùng SymPy giải hệ phương trình mà CLIPSpy vừa suy diễn ra
        if graph.equations:
            givens_map = {g.name: g.value for g in problem.givens}
            units_map = {g.name: g.unit for g in problem.givens}
            target = problem.target
            for canonical, display in _symbol_map_pairs(problem):
                if display in givens_map:
                    givens_map.setdefault(canonical, givens_map[display])
                    units_map.setdefault(canonical, units_map.get(display, ""))
                if target.strip() == display:
                    target = canonical
            eq_exprs = graph.equation_expressions()
            sym_sols = solve_symbolic_system(eq_exprs, givens_map.keys())
            graph.symbolic_solutions = {k.name: str(v) for k, v in sym_sols.items()}
            graph.derived_answer = solve_numeric_target(
                eq_exprs, givens_map, target, angle_units=units_map
            )

        self._displayize_graph(graph, problem)
        return graph

    @staticmethod
    def _infer_scenario(problem: ProblemData) -> str:
        """Fallback nhẹ cho các bài JSON cũ chưa khai báo tường minh `scenario`/`facts`."""
        subject = (problem.subject or "physics").strip().lower()
        given_names = {norm_label(g.name) for g in problem.givens}
        raw_names = {g.name.strip() for g in problem.givens}
        target = norm_label(problem.target)
        text = f"{problem.id} {problem.title} {problem.statement}".lower()

        if subject == "math":
            if {"a", "b"} <= given_names and target == "c":
                return "right-triangle"
            if {"a", "b", "c"} <= given_names and target == "x":
                return "linear-equation"
            return "generic"

        if subject == "chemistry":
            if {"m", "M", "V"} <= raw_names and problem.target.strip() == "C":
                return "molarity"
            if {"m", "M"} <= raw_names and problem.target.strip() == "n":
                return "stoichiometry"
            return "generic"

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
        env: clips.Environment,
        problem: ProblemData,
        scenario: str,
        subject: str,
    ) -> Tuple[List[str], List[str]]:
        facts_out: List[str] = []
        warnings: List[str] = []

        def _add(fact_str: str) -> None:
            try:
                env.assert_string(fact_str)
                facts_out.append(fact_str)
            except Exception as exc:
                warnings.append(f"Skipped invalid fact '{fact_str}': {exc}")

        # Kiểm tra template `problem-scenario` có slot `subject` không (tương thích KB phẳng cũ)
        has_subj_slot = False
        try:
            tpl = env.find_template("problem-scenario")
            has_subj_slot = "subject" in [s.name for s in tpl.slots]
        except Exception:
            has_subj_slot = False

        if has_subj_slot:
            _add(f'(problem-scenario (id "{problem.id}") (subject {subject}) (kind {scenario}))')
        else:
            _add(f'(problem-scenario (id "{problem.id}") (kind {scenario}))')

        if problem.facts:
            for raw_fact in problem.facts:
                cleaned = raw_fact.strip()
                if cleaned:
                    _add(cleaned)
        else:
            given_names = {norm_label(g.name) for g in problem.givens}
            fric = "yes" if "mu" in given_names else "no"
            direction = "right"
            for spec in problem.vector_specs:
                if norm_label(spec.label) == "f" and spec.direction in (
                    "right",
                    "left",
                    "up",
                    "down",
                ):
                    direction = spec.direction

            # Fact mặc định lấy từ registry dữ liệu (`data/scenarios.json`), không hardcode.
            registry = _load_scenario_registry()
            entries = list(registry.get("defaults", {}).get(subject, []))
            # Scenario được scope theo môn: không lẫn fact của môn khác.
            subject_scenarios = registry.get("scenarios", {}).get(subject, {})
            entries += list(subject_scenarios.get(scenario, []))
            for entry in entries:
                fact = str(entry.get("fact", ""))
                if not fact:
                    continue
                required = entry.get("when_given")
                if required and norm_label(required) not in given_names:
                    continue
                _add(fact.replace("{fric}", fric).replace("{direction}", direction))

        alias_to_canonical = {d: c for c, d in _symbol_map_pairs(problem)}
        for g in problem.givens:
            unit = (g.unit or "").replace('"', "")
            sym = (g.name or "").replace('"', "")
            _add(f'(given (symbol "{sym}") (value {float(g.value)}) (unit "{unit}"))')
            canonical = alias_to_canonical.get(sym)
            if canonical and canonical != sym:
                _add(
                    f'(given (symbol "{canonical}") (value {float(g.value)}) (unit "{unit}"))'
                )

        t_unit = (problem.unit or "").replace('"', "")
        t_sym = (problem.target or "").replace('"', "")
        _add(f'(goal (symbol "{t_sym}") (unit "{t_unit}"))')
        canonical_t = alias_to_canonical.get(t_sym)
        if canonical_t and canonical_t != t_sym:
            _add(f'(goal (symbol "{canonical_t}") (unit "{t_unit}"))')
        return facts_out, warnings

    @staticmethod
    def _displayize_graph(graph: SolutionGraph, problem: ProblemData) -> None:
        """Đổi ký hiệu canonical trong SolutionGraph về ký hiệu hiển thị của đề.

        Chỉ tác động khi bài có `symbol_map`; bài không khai báo giữ nguyên 100%.
        """
        pairs = _symbol_map_pairs(problem)
        if not pairs:
            return
        ordered = sorted(pairs, key=lambda p: len(p[0]), reverse=True)
        lookup = {c: d for c, d in ordered}
        pattern = re.compile(
            "|".join(
                r"(?<![A-Za-z0-9_])" + re.escape(c) + r"(?![A-Za-z0-9_])"
                for c, _ in ordered
            )
        )

        def fix(text) -> str:
            return pattern.sub(lambda m: lookup.get(m.group(0), m.group(0)), str(text))

        for eq in graph.equations:
            eq.expr = fix(eq.expr)
            eq.deps = [fix(d) for d in eq.deps]
            if eq.hint_params:
                eq.hint_params = {k: fix(v) for k, v in eq.hint_params.items()}
        for vec in graph.vectors:
            vec.spec.label = fix(vec.spec.label)
            if vec.hint_params:
                vec.hint_params = {k: fix(v) for k, v in vec.hint_params.items()}
        for step in graph.trace:
            if step.detail_params:
                step.detail_params = {k: fix(v) for k, v in step.detail_params.items()}
        for err in graph.error_rules:
            err.needle = fix(err.needle)
            if err.msg_params:
                err.msg_params = {k: fix(v) for k, v in err.msg_params.items()}
        if graph.symbolic_solutions:
            graph.symbolic_solutions = {
                fix(k): fix(v) for k, v in graph.symbolic_solutions.items()
            }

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
            elif tpl == "error-diagnosis":
                graph.error_rules.append(
                    ErrorRuleNode(
                        id=str(fact["id"]),
                        step_key=str(fact["step-key"]),
                        kind=str(fact["kind"]),
                        needle=str(fact["needle"]),
                        msg_key=str(fact["msg-key"]),
                        msg_params=_parse_kv_params(fact["msg-params"]),
                        rule=str(fact["rule"]),
                    )
                )

        return graph

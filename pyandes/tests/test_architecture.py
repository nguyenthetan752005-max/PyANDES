# -*- coding: utf-8 -*-
"""Kiểm thử rào chắn kiến trúc SOLID (SRP, OCP, LSP, ISP, DIP) và tách ngôn ngữ KB."""
from __future__ import annotations

import ast
import builtins
import json
import re
import shutil
import warnings
from pathlib import Path

from pyandes.core.i18n import i18n
from pyandes.core.protocol import IInspectableTutor
from pyandes.core.schemas import GivenData, ProblemData, QuantityKind
from pyandes.engine.inference import ClipsInferenceEngine, default_kb_dir
from pyandes.storage.problem_repo import ProblemRepository
from pyandes.tutor.base import BaseTutorService
from pyandes.tutor.expert_service import ExpertTutorService
from pyandes.tutor.service import LocalTutorService

_VI_CHARS = re.compile(r"[àáạảãâầấậẩẫăằắặẳẵèéẹẻẽêềếệểễìíịỉĩòóọỏõôồốộổỗơờớợởỡùúụủũưừứựửữỳýỵỷỹđĐ]")


def test_kb_clp_files_are_strictly_english_language_agnostic():
    """SRP + i18n: toàn bộ tệp luật `.clp` (mọi thư mục môn học) không chứa chuỗi tiếng Việt gắn cứng."""
    kb_dir = default_kb_dir()
    clp_files = sorted(kb_dir.rglob("*.clp"))
    assert len(clp_files) >= 5
    for clp in clp_files:
        text = clp.read_text(encoding="utf-8")
        m = _VI_CHARS.search(text)
        assert m is None, f"Phát hiện ký tự tiếng Việt '{m.group(0)}' trong {clp}"


def test_ui_layer_never_imports_engine_directly():
    """DIP: tầng giao diện `pyandes/ui/` chỉ giao tiếp qua `ITutorService`/`IInspectableTutor`."""
    ui_dir = Path(__file__).resolve().parent.parent / "ui"
    bad_import = re.compile(r"^\s*(from\s+\.+engine|import\s+pyandes\.engine|from\s+pyandes\.engine)", re.MULTILINE)
    for py_file in ui_dir.rglob("*.py"):
        content = py_file.read_text(encoding="utf-8")
        assert bad_import.search(content) is None, f"Vi phạm DIP: {py_file} import trực tiếp engine/"


def test_clips_engine_auto_loads_new_clp_and_explicit_facts(tmp_path: Path):
    """OCP: thả thêm tệp luật `work_energy.clp` mới + bài toán khai báo `facts` -> chạy ngay không sửa Python."""
    shutil.copy(default_kb_dir() / "general" / "templates.clp", tmp_path / "templates.clp")
    shutil.copy(default_kb_dir() / "physics" / "physics_templates.clp", tmp_path / "physics_templates.clp")
    (tmp_path / "work_energy.clp").write_text(
        """
(defrule r-mechanical-work
   (problem-scenario (kind mechanical-work))
   (given (symbol "F"))
   (given (symbol "s"))
   (goal (symbol "W"))
   (not (equation-derived (id "work_eq")))
   =>
   (assert (equation-derived
      (id "work_eq")
      (principle-key "Work Definition")
      (expr "W = F * s")
      (rule "r-mechanical-work")
      (deps "W" "F" "s")))
   (assert (trace-step
      (rule "r-mechanical-work")
      (principle-key "Work Definition")
      (detail-key "W = F * s"))))
""",
        encoding="utf-8",
    )

    prob = ProblemData(
        id="work_demo",
        title="Mechanical Work",
        topic="Work-Energy",
        difficulty="Basic",
        statement="Compute work W = F * s.",
        givens=[GivenData("F", 10.0, "N"), GivenData("s", 5.0, "m")],
        target="W",
        unit="J",
        answer=50.0,
        scenario="mechanical-work",
        facts=['(body (name "block") (mass-var "m"))'],
    )
    engine = ClipsInferenceEngine(kb_dir=tmp_path)
    assert [p.name for p in engine.rule_files()] == ["work_energy.clp"]
    graph = engine.solve(prob)
    assert graph.has_inferred_solution
    assert graph.derived_answer is not None and abs(graph.derived_answer - 50.0) < 1e-6


def test_solution_graph_translates_dynamically_between_vi_and_en():
    """Tách ngôn ngữ KB: cùng một SolutionGraph đổi VI <-> EN tức thời qua i18n."""
    repo = ProblemRepository()
    engine = ClipsInferenceEngine()
    graph = engine.solve(repo.get("newton_friction"))

    i18n.set_language("vi")
    vi_principles = [t.principle for t in graph.trace]
    vi_hints = graph.equations[-1].hints
    assert any("Newton" in p or "Trọng lực" in p for p in vi_principles)
    assert any("lực" in h.lower() for h in vi_hints)

    i18n.set_language("en")
    en_principles = [t.principle for t in graph.trace]
    en_hints = graph.equations[-1].hints
    assert any("Newton's Second Law" in p for p in en_principles)
    assert any("horizontal" in h.lower() for h in en_hints)
    assert en_principles != vi_principles
    i18n.set_language("vi")


def test_tutor_sibling_hierarchy_and_inspectable_protocol():
    """LSP + ISP: LocalTutorService và ExpertTutorService ngang hàng từ BaseTutorService."""
    assert issubclass(LocalTutorService, BaseTutorService)
    assert issubclass(ExpertTutorService, BaseTutorService)
    assert not issubclass(ExpertTutorService, LocalTutorService)
    assert QuantityKind.normalize("Lực") == "force"
    assert QuantityKind.normalize("Độ dời") == "displacement"

    repo = ProblemRepository()
    expert = ExpertTutorService(repo)
    expert.open_problem("newton_friction")
    assert isinstance(expert, IInspectableTutor)
    assert expert.solution_graph() is not None
    assert len(expert.kb_rule_files()) >= 1
    chk = expert.inspect_equation("a = (F - mu * m * g) / m")
    assert chk.valid is True


def test_python_sources_have_no_undefined_names_or_syntax_warnings():
    """Rào chắn tĩnh: cấm NameError tiềm ẩn (thiếu import) và SyntaxWarning trong toàn mã nguồn."""
    py_dir = Path(__file__).resolve().parent.parent
    vi = json.loads((py_dir / "data" / "i18n" / "vi.json").read_text(encoding="utf-8"))
    en = json.loads((py_dir / "data" / "i18n" / "en.json").read_text(encoding="utf-8"))
    builtins_set = set(dir(builtins)) | {"__name__", "__file__", "__package__", "__doc__", "annotations"}

    class _ScopeChecker(ast.NodeVisitor):
        def __init__(self) -> None:
            self.scopes = [set(builtins_set)]
            self.undefined: list[tuple[int, str]] = []

        def _push(self) -> None:
            self.scopes.append(set())

        def _pop(self) -> None:
            self.scopes.pop()

        def define(self, name: str) -> None:
            self.scopes[-1].add(name)

        def bind(self, node: ast.AST) -> None:
            if isinstance(node, ast.Name):
                self.define(node.id)
            elif isinstance(node, (ast.Tuple, ast.List)):
                for elt in node.elts:
                    self.bind(elt)
            elif isinstance(node, ast.Starred):
                self.bind(node.value)

        def visit_Import(self, node: ast.Import) -> None:
            for a in node.names:
                self.define(a.asname or a.name.split(".")[0])

        def visit_ImportFrom(self, node: ast.ImportFrom) -> None:
            for a in node.names:
                if a.name != "*":
                    self.define(a.asname or a.name)

        def visit_ClassDef(self, node: ast.ClassDef) -> None:
            self.define(node.name)
            for item in node.decorator_list + node.bases:
                self.visit(item)
            self._push()
            for stmt in node.body:
                self.visit(stmt)
            self._pop()

        def _visit_fn(self, node) -> None:
            self.define(node.name)
            for item in node.decorator_list + node.args.defaults + [x for x in node.args.kw_defaults if x is not None]:
                self.visit(item)
            self._push()
            for a in node.args.posonlyargs + node.args.args + node.args.kwonlyargs:
                self.define(a.arg)
            if node.args.vararg:
                self.define(node.args.vararg.arg)
            if node.args.kwarg:
                self.define(node.args.kwarg.arg)
            for stmt in node.body:
                self.visit(stmt)
            self._pop()

        visit_FunctionDef = _visit_fn
        visit_AsyncFunctionDef = _visit_fn

        def visit_Lambda(self, node: ast.Lambda) -> None:
            for item in node.args.defaults + [x for x in node.args.kw_defaults if x is not None]:
                self.visit(item)
            self._push()
            for a in node.args.posonlyargs + node.args.args + node.args.kwonlyargs:
                self.define(a.arg)
            if node.args.vararg:
                self.define(node.args.vararg.arg)
            if node.args.kwarg:
                self.define(node.args.kwarg.arg)
            self.visit(node.body)
            self._pop()

        def _visit_comp(self, node) -> None:
            self._push()
            for g in node.generators:
                self.visit(g.iter)
                self.bind(g.target)
                for cond in g.ifs:
                    self.visit(cond)
            if hasattr(node, "elt"):
                self.visit(node.elt)
            else:
                self.visit(node.key)
                self.visit(node.value)
            self._pop()

        visit_ListComp = _visit_comp
        visit_SetComp = _visit_comp
        visit_GeneratorExp = _visit_comp
        visit_DictComp = _visit_comp

        def visit_For(self, node: ast.For) -> None:
            self.visit(node.iter)
            self.bind(node.target)
            for stmt in node.body + node.orelse:
                self.visit(stmt)

        def visit_With(self, node: ast.With) -> None:
            for item in node.items:
                self.visit(item.context_expr)
                if item.optional_vars:
                    self.bind(item.optional_vars)
            for stmt in node.body:
                self.visit(stmt)

        def visit_ExceptHandler(self, node: ast.ExceptHandler) -> None:
            if node.type:
                self.visit(node.type)
            if node.name:
                self.define(node.name)
            for stmt in node.body:
                self.visit(stmt)

        def visit_Assign(self, node: ast.Assign) -> None:
            self.visit(node.value)
            for t in node.targets:
                self.bind(t)

        def visit_AnnAssign(self, node: ast.AnnAssign) -> None:
            if node.value:
                self.visit(node.value)
            self.bind(node.target)

        def visit_AugAssign(self, node: ast.AugAssign) -> None:
            self.visit(node.value)
            self.visit(node.target)

        def visit_NamedExpr(self, node: ast.NamedExpr) -> None:
            self.visit(node.value)
            self.bind(node.target)

        def visit_Name(self, node: ast.Name) -> None:
            if isinstance(node.ctx, ast.Load) and not any(node.id in s for s in self.scopes):
                self.undefined.append((node.lineno, node.id))

    for py_file in sorted(py_dir.rglob("*.py")):
        src = py_file.read_text(encoding="utf-8")
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always", SyntaxWarning)
            tree = ast.parse(src, filename=str(py_file))
        syntax_warns = [w for w in caught if issubclass(w.category, SyntaxWarning)]
        assert not syntax_warns, f"SyntaxWarning trong {py_file}: {syntax_warns[0].message}"

        checker = _ScopeChecker()
        for n in tree.body:
            if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                checker.define(n.name)
            elif isinstance(n, ast.Assign):
                for t in n.targets:
                    checker.bind(t)
            elif isinstance(n, ast.AnnAssign):
                checker.bind(n.target)
        checker.visit(tree)
        assert not checker.undefined, f"Tên chưa khai báo trong {py_file}: {checker.undefined}"

        for node in ast.walk(tree):
            if (
                isinstance(node, ast.Call)
                and isinstance(node.func, ast.Name)
                and node.func.id == "tr"
                and node.args
                and isinstance(node.args[0], ast.Constant)
                and isinstance(node.args[0].value, str)
            ):
                key = node.args[0].value
                assert key in vi and key in en, f"Thiếu khóa i18n '{key}' tại {py_file}:{node.lineno}"


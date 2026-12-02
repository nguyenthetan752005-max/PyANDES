# -*- coding: utf-8 -*-
"""Kiểm thử rào chắn kiến trúc SOLID (SRP, OCP, LSP, ISP, DIP) và tách ngôn ngữ KB."""
from __future__ import annotations

import re
import shutil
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
    """SRP + i18n: toàn bộ tệp luật `.clp` không chứa chuỗi tiếng Việt gắn cứng."""
    kb_dir = default_kb_dir()
    clp_files = sorted(kb_dir.glob("*.clp"))
    assert len(clp_files) >= 2
    for clp in clp_files:
        text = clp.read_text(encoding="utf-8")
        m = _VI_CHARS.search(text)
        assert m is None, f"Phát hiện ký tự tiếng Việt '{m.group(0)}' trong {clp.name}"


def test_ui_layer_never_imports_engine_directly():
    """DIP: tầng giao diện `pyandes/ui/` chỉ giao tiếp qua `ITutorService`/`IInspectableTutor`."""
    ui_dir = Path(__file__).resolve().parent.parent / "ui"
    bad_import = re.compile(r"^\s*(from\s+\.+engine|import\s+pyandes\.engine|from\s+pyandes\.engine)", re.MULTILINE)
    for py_file in ui_dir.rglob("*.py"):
        content = py_file.read_text(encoding="utf-8")
        assert bad_import.search(content) is None, f"Vi phạm DIP: {py_file} import trực tiếp engine/"


def test_clips_engine_auto_loads_new_clp_and_explicit_facts(tmp_path: Path):
    """OCP: thả thêm tệp luật `work_energy.clp` mới + bài toán khai báo `facts` -> chạy ngay không sửa Python."""
    shutil.copy(default_kb_dir() / "templates.clp", tmp_path / "templates.clp")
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


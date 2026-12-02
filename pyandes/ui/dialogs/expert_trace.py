# -*- coding: utf-8 -*-
"""Trình xem Suy luận Hệ chuyên gia (CLIPSpy + SymPy) giao tiếp thuần qua `IInspectableTutor`."""
from __future__ import annotations

from typing import Optional

from PyQt6.QtWidgets import (
    QAbstractItemView,
    QDialog,
    QDialogButtonBox,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QPlainTextEdit,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from ...core.i18n import i18n, tr
from ...core.protocol import IInspectableTutor
from ...core.schemas import ProblemData
from .. import theme
from .common import _localize_button_box, _qt_lit

class ExpertTraceDialog(QDialog):
    """Hiển thị Facts đầu vào, Vết luật CLIPSpy, Nghiệm SymPy và Thử nghiệm đại số qua `IInspectableTutor` (DIP)."""

    def __init__(
        self,
        problem: ProblemData,
        tutor: Optional[IInspectableTutor] = None,
        parent=None,
    ) -> None:
        super().__init__(parent)
        self.problem = problem
        self.tutor = tutor
        self.graph = tutor.solution_graph() if tutor is not None else None
        graph = self.graph
        kb_rule_files = tutor.kb_rule_files() if tutor is not None else []
        self.setWindowTitle(
            tr("dlg.kb.title", title=problem.get_title(i18n.language()), id=problem.id)
        )
        self.setModal(True)
        self.resize(840, 560)

        root = QVBoxLayout(self)
        tabs = QTabWidget()
        root.addWidget(tabs, 1)

        # ---- Tab 1: Vết suy luận CLIPSpy & SolutionGraph ----
        tab1 = QWidget()
        t1_layout = QVBoxLayout(tab1)

        if graph is None or not graph.has_inferred_solution:
            t1_layout.addWidget(QLabel(tr("dlg.kb.no_match")))
        else:
            info = QLabel(
                tr(
                    "dlg.kb.summary",
                    scenario=graph.scenario_kind,
                    rules=len(graph.trace),
                    eqs=len(graph.equations),
                )
            )
            t1_layout.addWidget(info)

            t1_layout.addWidget(QLabel(tr("dlg.kb.sec1")))
            facts_box = QPlainTextEdit("\n".join(graph.input_facts))
            facts_box.setReadOnly(True)
            facts_box.setFixedHeight(110)
            facts_box.setStyleSheet('font-family: "Consolas", monospace;')
            t1_layout.addWidget(facts_box)

            t1_layout.addWidget(QLabel(tr("dlg.kb.sec2")))
            trace_tbl = QTableWidget(len(graph.trace), 4)
            trace_tbl.setHorizontalHeaderLabels([
                tr("dlg.kb.col.step"),
                tr("dlg.kb.col.rule"),
                tr("dlg.kb.col.principle"),
                tr("dlg.kb.col.detail"),
            ])
            trace_tbl.verticalHeader().setVisible(False)
            trace_tbl.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
            for r, t in enumerate(graph.trace):
                for c, val in enumerate([str(t.step_no), t.rule, t.principle, t.detail]):
                    trace_tbl.setItem(r, c, QTableWidgetItem(val))
            trace_tbl.horizontalHeader().setSectionResizeMode(3, QHeaderView.ResizeMode.Stretch)
            trace_tbl.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
            trace_tbl.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeMode.ResizeToContents)
            t1_layout.addWidget(trace_tbl, 1)

            sym_str = ",  ".join(f"{k} = {v}" for k, v in graph.symbolic_solutions.items())
            ans_str = (
                f"{problem.target} = {graph.derived_answer:.4g} {problem.unit}"
                if graph.derived_answer is not None
                else tr("dlg.kb.no_num")
            )
            sym_lbl = QLabel(
                tr("dlg.kb.sec3", syms=sym_str, color=theme.CORRECT, ans=ans_str)
            )
            sym_lbl.setWordWrap(True)
            t1_layout.addWidget(sym_lbl)

        tabs.addTab(tab1, _qt_lit(tr("dlg.kb.tab.trace")))

        # ---- Tab 2: Mã nguồn tất cả tập luật CLIPSpy đã nạp (*.clp) ----
        tab2 = QWidget()
        t2_layout = QVBoxLayout(tab2)
        t2_layout.addWidget(QLabel(tr("dlg.kb.rules_desc")))
        rules_view = QPlainTextEdit()
        rules_view.setReadOnly(True)
        rules_view.setStyleSheet('font-family: "Consolas", monospace;')
        existing_rules = [p for p in kb_rule_files if p.exists()]
        if existing_rules:
            blocks = [
                f";;; ===== {p.name} =====\n{p.read_text(encoding='utf-8')}"
                for p in existing_rules
            ]
            rules_view.setPlainText("\n\n".join(blocks))
        else:
            rules_view.setPlainText(tr("dlg.kb.rules_missing"))
        t2_layout.addWidget(rules_view, 1)
        tabs.addTab(tab2, _qt_lit(tr("dlg.kb.tab.rules")))

        # ---- Tab 3: Thử nhanh SymPy qua hợp đồng IInspectableTutor ----
        tab3 = QWidget()
        t3_layout = QVBoxLayout(tab3)
        t3_layout.addWidget(QLabel(tr("dlg.kb.alg_desc")))
        row = QHBoxLayout()
        self.test_eq_edit = QLineEdit()
        sample_eq = (
            graph.equations[-1].expr if (graph and graph.equations) else "F = m * a"
        )
        self.test_eq_edit.setPlaceholderText(tr("dlg.kb.alg_ph", sample=sample_eq))
        self.test_eq_edit.returnPressed.connect(self._run_algebra_test)
        test_btn = QPushButton(tr("dlg.kb.alg_btn"))
        test_btn.setObjectName("PrimaryButton")
        test_btn.clicked.connect(self._run_algebra_test)
        row.addWidget(self.test_eq_edit, 1)
        row.addWidget(test_btn)
        t3_layout.addLayout(row)

        self.test_result_lbl = QLabel(tr("dlg.kb.alg_prompt"))
        self.test_result_lbl.setWordWrap(True)
        self.test_result_lbl.setStyleSheet("padding: 8px; background: #F8FAFC; border: 1px solid #CBD5E1;")
        t3_layout.addWidget(self.test_result_lbl)
        t3_layout.addStretch(1)
        tabs.addTab(tab3, _qt_lit(tr("dlg.kb.tab.algebra")))

        buttons = _localize_button_box(
            QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
        )
        buttons.rejected.connect(self.reject)
        root.addWidget(buttons)

    def _run_algebra_test(self) -> None:
        raw = self.test_eq_edit.text().strip()
        if not raw:
            return
        if self.tutor is None or not self.graph or not self.graph.has_inferred_solution:
            self.test_result_lbl.setText(tr("dlg.kb.alg_no_kb"))
            return
        res = self.tutor.inspect_equation(raw)
        if res.valid:
            self.test_result_lbl.setText(tr("dlg.kb.alg_ok", reason=res.reason))
            self.test_result_lbl.setStyleSheet(
                f"padding: 8px; background: #EFFAF3; color: {theme.CORRECT}; border: 1px solid {theme.CORRECT}; font-weight: 600;"
            )
        else:
            tag = f" [{res.error_kind}]" if res.error_kind else ""
            self.test_result_lbl.setText(tr("dlg.kb.alg_fail", tag=tag, reason=res.reason))
            self.test_result_lbl.setStyleSheet(
                f"padding: 8px; background: #FEF2F2; color: {theme.INCORRECT}; border: 1px solid {theme.INCORRECT}; font-weight: 600;"
            )

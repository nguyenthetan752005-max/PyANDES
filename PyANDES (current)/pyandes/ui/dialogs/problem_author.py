# -*- coding: utf-8 -*-
"""Trình Biên soạn & Kiểm tra Bài tập JSON mở cho giảng viên."""
from __future__ import annotations

import json
from typing import List, Optional

from PyQt6.QtWidgets import (
    QComboBox,
    QDialog,
    QDoubleSpinBox,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPlainTextEdit,
    QPushButton,
    QTabWidget,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from ...core.i18n import i18n, tr
from ...core.schemas import GivenData, ProblemData, QuantityKind, StepSpec, VectorSpec
from ...storage.problem_repo import ProblemRepository, validate_problem_dict
from .common import _qt_lit

class ProblemAuthorDialog(QDialog):
    def __init__(
        self,
        repo: ProblemRepository,
        initial: Optional[ProblemData] = None,
        parent=None,
    ) -> None:
        super().__init__(parent)
        self.repo = repo
        self.setWindowTitle(tr("dlg.author.title"))
        self.setModal(True)
        self.resize(780, 600)
        self.saved_problem_id: Optional[str] = None

        root = QVBoxLayout(self)
        form = QFormLayout()
        form.setSpacing(6)

        row1 = QHBoxLayout()
        lang = i18n.language()
        self.id_edit = QLineEdit(initial.id if initial else tr("dlg.author.default_id"))
        self.topic_edit = QLineEdit(
            initial.get_topic(lang) if initial else tr("dlg.author.default_topic")
        )
        self.diff_combo = QComboBox()
        for val, key in (("Cơ bản", "diff.basic"), ("Trung bình", "diff.medium"), ("Nâng cao", "diff.advanced")):
            self.diff_combo.addItem(tr(key), val)
        if initial:
            idx = self.diff_combo.findData(initial.difficulty)
            if idx >= 0:
                self.diff_combo.setCurrentIndex(idx)
        row1.addWidget(QLabel(tr("dlg.author.code")))
        row1.addWidget(self.id_edit)
        row1.addWidget(QLabel(tr("dlg.author.topic")))
        row1.addWidget(self.topic_edit)
        row1.addWidget(QLabel(tr("dlg.author.diff")))
        row1.addWidget(self.diff_combo)
        form.addRow(tr("dlg.author.id_row"), row1)

        self.title_edit = QLineEdit(initial.title if initial else "")
        self.title_edit.setPlaceholderText(tr("dlg.author.title_ph"))
        form.addRow(tr("dlg.author.title_lbl"), self.title_edit)

        self.statement_edit = QTextEdit(initial.statement if initial else "")
        self.statement_edit.setFixedHeight(75)
        form.addRow(tr("dlg.author.statement"), self.statement_edit)

        row_ans = QHBoxLayout()
        self.target_edit = QLineEdit(initial.target if initial else "a")
        self.answer_spin = QDoubleSpinBox()
        self.answer_spin.setRange(-1e9, 1e9)
        self.answer_spin.setDecimals(3)
        self.answer_spin.setValue(initial.answer if initial else 0.0)
        self.unit_edit = QLineEdit(initial.unit if initial else "m/s²")
        self.tol_spin = QDoubleSpinBox()
        self.tol_spin.setRange(0.001, 100.0)
        self.tol_spin.setDecimals(3)
        self.tol_spin.setValue(initial.tolerance if initial else 0.05)
        row_ans.addWidget(QLabel(tr("dlg.author.var")))
        row_ans.addWidget(self.target_edit)
        row_ans.addWidget(QLabel(tr("dlg.author.answer")))
        row_ans.addWidget(self.answer_spin)
        row_ans.addWidget(QLabel(tr("dlg.author.unit")))
        row_ans.addWidget(self.unit_edit)
        row_ans.addWidget(QLabel(tr("dlg.author.tol")))
        row_ans.addWidget(self.tol_spin)
        form.addRow(tr("dlg.author.target_row"), row_ans)

        self.givens_edit = QLineEdit(
            "; ".join(f"{g.name}={g.value:g} {g.unit}".strip() for g in initial.givens)
            if initial
            else "m=2 kg; F=10 N"
        )
        form.addRow(tr("dlg.author.givens"), self.givens_edit)

        self.vec_edit = QLineEdit(
            "; ".join(f"{v.label}:{v.direction}" for v in initial.vector_specs)
            if initial
            else "F:right"
        )
        form.addRow(tr("dlg.author.vectors"), self.vec_edit)

        self.eq_edit = QLineEdit(
            "; ".join(initial.equation_patterns) if initial else "F=m*a; a=F/m"
        )
        form.addRow(tr("dlg.author.equations"), self.eq_edit)
        root.addLayout(form)

        json_bar = QHBoxLayout()
        json_bar.addWidget(QLabel(tr("dlg.author.json_label")))
        sync_btn = QPushButton(tr("dlg.author.sync_btn"))
        sync_btn.clicked.connect(self._sync_form_to_json)
        val_btn = QPushButton(tr("dlg.author.validate_btn"))
        val_btn.clicked.connect(self._validate_json)
        json_bar.addStretch(1)
        json_bar.addWidget(sync_btn)
        json_bar.addWidget(val_btn)
        root.addLayout(json_bar)

        self.json_edit = QPlainTextEdit()
        self.json_edit.setStyleSheet('font-family: "Consolas", monospace;')
        root.addWidget(self.json_edit, 1)

        btn_row = QHBoxLayout()
        save_btn = QPushButton(tr("dlg.author.save_btn"))
        save_btn.setObjectName("PrimaryButton")
        save_btn.clicked.connect(self._save)
        cancel_btn = QPushButton(tr("dlg.author.close_btn"))
        cancel_btn.clicked.connect(self.reject)
        btn_row.addStretch(1)
        btn_row.addWidget(save_btn)
        btn_row.addWidget(cancel_btn)
        root.addLayout(btn_row)

        if initial:
            self.json_edit.setPlainText(
                json.dumps(initial.to_dict(), ensure_ascii=False, indent=2)
            )
        else:
            self._sync_form_to_json()

    def _build_problem_from_form(self) -> ProblemData:
        givens: List[GivenData] = []
        for part in self.givens_edit.text().split(";"):
            part = part.strip()
            if "=" not in part:
                continue
            name, rest = part.split("=", 1)
            tokens = rest.strip().split()
            if not tokens:
                continue
            val = float(tokens[0].replace(",", "."))
            unit = " ".join(tokens[1:]) if len(tokens) > 1 else ""
            givens.append(GivenData(name=name.strip(), value=val, unit=unit))

        vec_specs: List[VectorSpec] = []
        for part in self.vec_edit.text().split(";"):
            part = part.strip()
            if not part:
                continue
            if ":" in part:
                lbl, d = part.split(":", 1)
                vec_specs.append(VectorSpec(label=lbl.strip(), direction=d.strip()))
            else:
                vec_specs.append(VectorSpec(label=part, direction="any"))

        eq_patterns = [p.strip() for p in self.eq_edit.text().split(";") if p.strip()]
        steps = [
            StepSpec("vectors", "Biểu diễn vectơ", ["Xác định và vẽ các vectơ đại lượng tác dụng lên vật."]),
            StepSpec("equation", "Lập phương trình", ["Áp dụng định luật Vật lý phù hợp để lập phương trình."]),
            StepSpec("answer", "Tính đáp số", ["Thay số đã cho vào phương trình và kiểm tra đơn vị."]),
        ]
        return ProblemData(
            id=self.id_edit.text().strip(),
            title=self.title_edit.text().strip() or tr("dlg.author.default_title"),
            topic=self.topic_edit.text().strip() or tr("dlg.author.default_topic"),
            difficulty=str(self.diff_combo.currentData() or "Cơ bản"),
            statement=self.statement_edit.toPlainText().strip() or tr("dlg.author.default_statement"),
            givens=givens,
            target=self.target_edit.text().strip() or "x",
            unit=self.unit_edit.text().strip(),
            answer=float(self.answer_spin.value()),
            tolerance=float(self.tol_spin.value()),
            steps=steps,
            vector_specs=vec_specs,
            equation_patterns=eq_patterns,
        )

    def _sync_form_to_json(self) -> None:
        try:
            prob = self._build_problem_from_form()
            self.json_edit.setPlainText(
                json.dumps(prob.to_dict(), ensure_ascii=False, indent=2)
            )
        except Exception as exc:
            QMessageBox.warning(self, tr("dlg.author.err_form"), str(exc))

    def _validate_json(self) -> Optional[dict]:
        try:
            raw = json.loads(self.json_edit.toPlainText())
        except json.JSONDecodeError as exc:
            QMessageBox.warning(self, tr("dlg.author.err_json"), str(exc))
            return None
        errs = validate_problem_dict(raw)
        if errs:
            QMessageBox.warning(self, tr("dlg.author.err_valid"), "\n• ".join([""] + errs))
            return None
        QMessageBox.information(
            self, tr("dlg.author.valid_title"), tr("dlg.author.valid_msg")
        )
        return raw

    def _save(self) -> None:
        try:
            raw = json.loads(self.json_edit.toPlainText())
        except json.JSONDecodeError as exc:
            QMessageBox.warning(self, tr("dlg.author.err_json"), str(exc))
            return
        errs = validate_problem_dict(raw)
        if errs:
            QMessageBox.warning(self, tr("dlg.author.err_valid"), "\n• ".join([""] + errs))
            return
        prob = ProblemData.from_dict(raw)
        path = self.repo.save(prob)
        self.saved_problem_id = prob.id
        QMessageBox.information(
            self, tr("dlg.author.saved_title"), tr("dlg.author.saved_msg", path=path)
        )
        self.accept()

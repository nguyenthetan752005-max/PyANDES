# -*- coding: utf-8 -*-
"""Phan loai loi (Diagnostic Taxonomy) chuan cho PyANDES.

Thiet ke theo dac ta `Thiet ke lai PyAndes.md` muc 4.4:
- Khong dung mot chuoi loi mo ho; moi chan doan gan voi nhom loi,
  bang chung quan sat, do tin cay va nguon chan doan.
- Khong coi phong doan cua LLM la nguyen nhan goc da xac nhan.
"""
from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import List, Tuple


class DiagnosticCategory(str, Enum):
    """12 nhom loi chuan cua he thong."""

    CONCEPTUAL_ERROR = "conceptual_error"
    MODEL_SELECTION_ERROR = "model_selection_error"
    REPRESENTATION_ERROR = "representation_error"
    DIAGRAM_ERROR = "diagram_error"
    EQUATION_SETUP_ERROR = "equation_setup_error"
    ALGEBRA_ERROR = "algebra_error"
    SIGN_ERROR = "sign_error"
    UNIT_ERROR = "unit_error"
    NUMERIC_ERROR = "numeric_error"
    PROCEDURAL_ERROR = "procedural_error"
    INSUFFICIENT_WORK = "insufficient_work"
    UNKNOWN_ERROR = "unknown_error"


@dataclass(frozen=True)
class DiagnosticRecord:
    """Ban ghi chan doan loi co cau truc va nguon xac thuc."""

    error_code: str
    category: DiagnosticCategory
    observed_evidence: str
    possible_causes: Tuple[str, ...] = ()
    confidence: float = 1.0
    related_principles: Tuple[str, ...] = ()
    recommended_intervention: str = "ask_guiding_question"
    source: str = "symbolic_checker"  # rule | symbolic_checker | llm_assisted | teacher


_ERROR_KIND_MAP = {
    "dim_add": (DiagnosticCategory.UNIT_ERROR, "explain_concept", 1.0),
    "dim_eq": (DiagnosticCategory.UNIT_ERROR, "explain_concept", 1.0),
    "dim_trig": (DiagnosticCategory.UNIT_ERROR, "explain_concept", 1.0),
    "unit_mismatch": (DiagnosticCategory.UNIT_ERROR, "show_hint", 1.0),
    "unit_unknown": (DiagnosticCategory.UNIT_ERROR, "show_hint", 0.9),
    "trig_swap": (DiagnosticCategory.REPRESENTATION_ERROR, "show_hint", 0.95),
    "sign_error": (DiagnosticCategory.SIGN_ERROR, "show_hint", 0.95),
    "trivial": (DiagnosticCategory.INSUFFICIENT_WORK, "ask_guiding_question", 1.0),
    "syntax": (DiagnosticCategory.PROCEDURAL_ERROR, "request_revision", 1.0),
    "missing_vector": (DiagnosticCategory.DIAGRAM_ERROR, "show_hint", 1.0),
    "vector_direction": (DiagnosticCategory.DIAGRAM_ERROR, "show_hint", 1.0),
    "eq_missing": (DiagnosticCategory.INSUFFICIENT_WORK, "ask_guiding_question", 1.0),
    "ans_missing": (DiagnosticCategory.INSUFFICIENT_WORK, "request_student_attempt", 1.0),
    "ans_wrong": (DiagnosticCategory.NUMERIC_ERROR, "show_hint", 0.9),
    "wrong": (DiagnosticCategory.EQUATION_SETUP_ERROR, "ask_guiding_question", 0.7),
}


def classify_error_kind(
    error_kind: str,
    observed_evidence: str,
    related_principles: List[str] | Tuple[str, ...] = (),
    source: str = "symbolic_checker",
) -> DiagnosticRecord:
    """Anh xa `error_kind` tu engine/tutor sang `DiagnosticRecord` chuan."""
    key = (error_kind or "unknown").strip().lower()
    category, intervention, confidence = _ERROR_KIND_MAP.get(
        key,
        (DiagnosticCategory.UNKNOWN_ERROR, "ask_guiding_question", 0.5),
    )
    return DiagnosticRecord(
        error_code=key or "unknown",
        category=category,
        observed_evidence=observed_evidence,
        confidence=confidence,
        related_principles=tuple(related_principles),
        recommended_intervention=intervention,
        source=source,
    )

# -*- coding: utf-8 -*-
"""Gói hộp thoại PyAndes tách mô-đun theo SRP (giữ nguyên API công khai tương thích ngược)."""
from .catalog import CatalogDialog
from .expert_trace import ExpertTraceDialog
from .help_viewer import HelpViewerDialog
from .history import HistoryDialog
from .options import OptionsDialog
from .problem_author import ProblemAuthorDialog
from .problem_browser import ProblemBrowserDialog
from .properties import AxesPropertiesDialog, VectorPropertiesDialog
from .quick_tour import QuickTourDialog

__all__ = [
    "AxesPropertiesDialog",
    "CatalogDialog",
    "ExpertTraceDialog",
    "HelpViewerDialog",
    "HistoryDialog",
    "OptionsDialog",
    "ProblemAuthorDialog",
    "ProblemBrowserDialog",
    "QuickTourDialog",
    "VectorPropertiesDialog",
]

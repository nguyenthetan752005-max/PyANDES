# -*- coding: utf-8 -*-
"""Điểm khởi chạy ứng dụng PyAndes Workbench (dùng hệ chuyên gia CLIPSpy + SymPy).

Chạy từ thư mục gốc `D:/ANDES/PyANDES` (hoặc `py main.py` trong `pyandes/`):
    python -m pyandes.main
hoặc:
    python pyandes/main.py
"""
from __future__ import annotations

import sys
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from PyQt6.QtWidgets import QApplication

from pyandes.core.i18n import i18n
from pyandes.storage.history_repo import HistoryRepository
from pyandes.storage.problem_repo import ProblemRepository
from pyandes.storage.settings_repo import SettingsRepository
from pyandes.storage.student_repo import StudentRepository
from pyandes.tutor.expert_service import ExpertTutorService
from pyandes.tutor.llm import HybridSocraticAdvisor
from pyandes.tutor.socratic import RuleBasedSocraticAdvisor
from pyandes.ui.error_handler import install_global_exception_hook
from pyandes.ui.main_window import MainWindow


def main() -> int:
    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    app.setApplicationName("PyAndes")

    settings_repo = SettingsRepository()
    options = settings_repo.load()
    i18n.set_language(options.language)

    problem_repo = ProblemRepository()
    history_repo = HistoryRepository()
    student_repo = StudentRepository()
    advisor = HybridSocraticAdvisor(fallback=RuleBasedSocraticAdvisor(), provider=None)
    tutor = ExpertTutorService(
        problem_repo,
        student_repo=student_repo,
        advisor=advisor,
    )
    active_win: list[MainWindow] = []
    install_global_exception_hook(
        parent_provider=lambda: active_win[0] if active_win else None
    )

    win = MainWindow(
        tutor=tutor,
        problem_repo=problem_repo,
        history_repo=history_repo,
        options=options,
        settings_repo=settings_repo,
    )
    active_win.append(win)
    win.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())

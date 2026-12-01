# -*- coding: utf-8 -*-
"""Điểm khởi chạy ứng dụng PyAndes Workbench.

Chạy từ thư mục gốc `D:\ANDES`:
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
from pyandes.tutor.service import LocalTutorService
from pyandes.ui.main_window import MainWindow


def main() -> int:
    app = QApplication(sys.argv)
    app.setApplicationName("PyAndes")

    settings_repo = SettingsRepository()
    options = settings_repo.load()
    i18n.set_language(options.language)

    problem_repo = ProblemRepository()
    history_repo = HistoryRepository()
    tutor = LocalTutorService(problem_repo)

    win = MainWindow(
        tutor=tutor,
        problem_repo=problem_repo,
        history_repo=history_repo,
        options=options,
        settings_repo=settings_repo,
    )
    win.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())

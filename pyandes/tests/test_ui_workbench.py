# -*- coding: utf-8 -*-
"""Kiểm thử headless cho giao diện PyAndes Workbench (2 chế độ chấm, bánh răng Settings, i18n Anh-Việt)."""
from __future__ import annotations

import json
from pathlib import Path

import pytest
from PyQt6.QtCore import QPointF
from PyQt6.QtWidgets import QApplication

from pyandes.core.i18n import default_i18n_dir, i18n
from pyandes.core.schemas import CheckMode, EntryStatus
from pyandes.storage.history_repo import HistoryRepository
from pyandes.storage.problem_repo import ProblemRepository
from pyandes.storage.settings_repo import SettingsRepository
from pyandes.tutor.service import LocalTutorService
from pyandes.ui.main_window import MainWindow
from pyandes.ui.options import AppOptions


@pytest.fixture(scope="module")
def qapp():
    app = QApplication.instance() or QApplication([])
    return app


def test_i18n_vi_and_en_key_parity():
    i18n_dir = default_i18n_dir()
    vi = json.loads((i18n_dir / "vi.json").read_text(encoding="utf-8"))
    en = json.loads((i18n_dir / "en.json").read_text(encoding="utf-8"))
    assert set(vi.keys()) == set(en.keys())


def test_settings_repo_save_and_load(tmp_path: Path):
    repo = SettingsRepository(tmp_path / "settings.json")
    opts = AppOptions(language="en", check_mode=CheckMode.INSTANT, font_size=15)
    repo.save(opts)
    loaded = repo.load()
    assert loaded.language == "en"
    assert loaded.check_mode == CheckMode.INSTANT
    assert loaded.font_size == 15


def test_default_mode_is_manual_and_can_switch_instant(qapp, tmp_path: Path):
    repo = ProblemRepository()
    hist = HistoryRepository(tmp_path / "h.db")
    srepo = SettingsRepository(tmp_path / "s.json")
    tutor = LocalTutorService(repo)
    win = MainWindow(
        tutor=tutor,
        problem_repo=repo,
        history_repo=hist,
        options=AppOptions(),
        settings_repo=srepo,
    )

    assert win.options.check_mode == CheckMode.MANUAL
    assert "Kiểm tra" in win.mode_badge.text()
    assert not win.settings_btn.icon().isNull()

    vec_item = win.canvas.add_vector_programmatic(QPointF(0, 0), QPointF(100, 0), "F")
    win._on_entry_committed(vec_item.to_entry())
    assert vec_item._status == EntryStatus.UNKNOWN

    win.eq_panel.set_first_equation("F = m * a")
    win.tutor_panel.answer_edit.setText("5")
    win._check_all()
    assert vec_item._status == EntryStatus.CORRECT
    assert win.tutor_panel.score_label.text() == "Điểm: 100%"
    assert len(hist.list_records()) == 1

    win.options.check_mode = CheckMode.INSTANT
    win._apply_options()
    assert "tức thời" in win.mode_badge.text().lower()
    bad_vec = win.canvas.add_vector_programmatic(QPointF(0, 40), QPointF(-100, 40), "F")
    win._on_entry_committed(bad_vec.to_entry())
    assert bad_vec._status == EntryStatus.INCORRECT

    win.close()


def test_hot_switch_language_vi_to_en_and_back(qapp, tmp_path: Path):
    repo = ProblemRepository()
    hist = HistoryRepository(tmp_path / "h_lang.db")
    srepo = SettingsRepository(tmp_path / "s_lang.json")
    tutor = LocalTutorService(repo)
    win = MainWindow(
        tutor=tutor,
        problem_repo=repo,
        history_repo=hist,
        options=AppOptions(language="vi"),
        settings_repo=srepo,
    )
    assert win.submit_btn.text() == "Kiểm tra"
    assert win.problem_menu.title() == "Bài toán"

    win.options.language = "en"
    win._apply_options()
    assert i18n.language() == "en"
    assert win.submit_btn.text() == "Submit"
    assert win.problem_menu.title() == "Problem"
    assert win.tutor_panel.check_button.text() == "Submit"

    win.options.language = "vi"
    win._apply_options()
    assert win.submit_btn.text() == "Kiểm tra"
    win.close()


def test_switch_problem_updates_variables_and_header(qapp, tmp_path: Path):
    repo = ProblemRepository()
    hist = HistoryRepository(tmp_path / "h2.db")
    srepo = SettingsRepository(tmp_path / "s2.json")
    tutor = LocalTutorService(repo)
    win = MainWindow(
        tutor=tutor,
        problem_repo=repo,
        history_repo=hist,
        options=AppOptions(),
        settings_repo=srepo,
    )

    win._load_problem("vec1ay")
    assert win.code_badge.text() == "vec1ay"
    assert win.var_panel.table.rowCount() == 3
    win.close()

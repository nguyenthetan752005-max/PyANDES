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
    assert "thủ công" in win.mode_badge.text().lower()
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

    # Bấm Kiểm tra lặp lại khi không sửa gì -> không ghi thêm bản ghi trùng vào lịch sử
    win._check_all()
    win._check_all()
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
    assert win.tutor_panel.check_button.text() == "Kiểm tra"
    assert win.problem_menu.title() == "Bài toán"

    win.options.language = "en"
    win._apply_options()
    assert i18n.language() == "en"
    assert win.problem_menu.title() == "Problem"
    assert win.tutor_panel.check_button.text() == "Submit"
    # Cả đề bài, tiêu đề và mô tả biến cũng đổi sang tiếng Anh tức thời!
    assert "Newton's Second Law" in win.title_label.text()
    assert "frictionless" in win.statement_label.text().lower()
    assert "Mass" in win.var_panel.table.item(0, 3).text()

    win.options.language = "vi"
    win._apply_options()
    assert win.tutor_panel.check_button.text() == "Kiểm tra"
    assert "Định luật II Newton" in win.title_label.text()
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
    assert win.code_badge.text() == win._problem.id
    assert "vec1ay" in win.code_badge.toolTip()
    assert win.var_panel.table.rowCount() == 3
    win.close()


def test_canvas_handles_undo_redo_and_qt_translator(qapp, tmp_path: Path):
    from PyQt6.QtCore import QCoreApplication
    from pyandes.ui.canvas import AxesItem
    from pyandes.ui.commands import AddItemCommand, ModifyItemStateCommand
    from pyandes.ui.qt_translator import apply_qt_builtin_language

    # 1) QtBuiltinTranslator Việt hóa chuỗi chuẩn của Qt và gỡ khi chuyển sang EN
    apply_qt_builtin_language("vi")
    assert QCoreApplication.translate("QDialogButtonBox", "&Cancel") == "Hủy"
    apply_qt_builtin_language("en")
    assert QCoreApplication.translate("QDialogButtonBox", "&Cancel") == "&Cancel"

    # 2) Chốt kéo VectorItem + chốt xoay AxesItem + Undo/Redo (QUndoStack)
    repo = ProblemRepository()
    hist = HistoryRepository(tmp_path / "h3.db")
    srepo = SettingsRepository(tmp_path / "s3.json")
    tutor = LocalTutorService(repo)
    win = MainWindow(
        tutor=tutor,
        problem_repo=repo,
        history_repo=hist,
        options=AppOptions(),
        settings_repo=srepo,
    )

    vec = win.canvas.add_vector_programmatic(QPointF(0, 0), QPointF(100, 0), "F")
    vec.setSelected(True)
    assert vec.hit_handle(QPointF(100, 0)) == "tip"
    assert vec.hit_handle(QPointF(0, 0)) == "tail"
    assert len(win.canvas.vectors()) == 1

    # Undo thêm vectơ -> biến mất; Redo -> quay lại
    win.canvas.undo_stack.undo()
    assert len(win.canvas.vectors()) == 0
    win.canvas.undo_stack.redo()
    assert len(win.canvas.vectors()) == 1

    # Chốt xoay hệ trục + ModifyItemStateCommand Undo/Redo
    ax = AxesItem("ax_1", QPointF(0, 0), win.options, angle_deg=0.0)
    win.canvas.undo_stack.push(AddItemCommand(win.scene, ax, "Add axes"))
    ax.setSelected(True)
    assert ax.hit_rotate_handle(ax.rotate_handle_scene_pos())

    old_s = ax.snapshot_state()
    ax.set_properties(30.0, "x", "y")
    new_s = ax.snapshot_state()
    win.canvas.undo_stack.push(ModifyItemStateCommand(ax, old_s, new_s, "Rotate axes"))
    assert ax.angle_deg == 30.0
    win.canvas.undo_stack.undo()
    assert ax.angle_deg == 0.0
    win.canvas.undo_stack.redo()
    assert ax.angle_deg == 30.0

    # Xoá vectơ đang chọn -> Undo khôi phục lại nguyên vẹn
    win.scene.clearSelection()
    vec.setSelected(True)
    win.canvas.delete_selected()
    assert len(win.canvas.vectors()) == 0
    assert win.undo_btn.isEnabled()
    win.undo_btn.click()
    assert len(win.canvas.vectors()) == 1
    assert win.redo_btn.isEnabled()

    # 3) Thanh ZoomControlBar nổi kiểu PyPAKMA đồng bộ 2 chiều với CanvasView
    win.canvas.zoom_bar.slider.setValue(150)
    assert win.canvas.zoom_percent() == 150
    assert win.canvas.zoom_bar.edit.value() == 150
    win.canvas.zoom_bar.btn_reset.click()
    assert win.canvas.zoom_percent() == 100

    # 4) Cụm nút Xoá chọn / Xoá sạch bảng vẽ (Undo được) / Bật-tắt lưới & tự chuyển về Select
    win.grid_btn.click()
    assert win.options.show_grid is False
    win.grid_btn.click()
    assert win.options.show_grid is True

    win.clear_btn.click()
    assert len(win.canvas.vectors()) == 0
    win.undo_btn.click()
    assert len(win.canvas.vectors()) == 1

    from pyandes.ui.canvas import Tool
    win._select_tool(Tool.VECTOR)
    win.canvas._finish_placement(vec)
    assert win.canvas.tool() == Tool.SELECT
    assert win.delete_btn.isEnabled()
    win.close()


def test_help_viewer_lists_project_docs(qapp):
    from pyandes.ui.dialogs import HelpViewerDialog

    dlg = HelpViewerDialog()
    assert dlg.list.count() >= 4  # GLOSSARY, KB_CATALOG, RULE_AUTHORING_GUIDE, KNOWLEDGE_BASE_SPEC...
    dlg.close()


def test_tutor_tooltips_and_docs_menu_present(qapp, tmp_path: Path):
    repo = ProblemRepository()
    tutor = LocalTutorService(repo)
    win = MainWindow(
        tutor=tutor,
        problem_repo=repo,
        history_repo=HistoryRepository(tmp_path / "h_scope.db"),
        options=AppOptions(),
        settings_repo=SettingsRepository(tmp_path / "s_scope.json"),
    )
    assert win.tutor_panel.ask_edit.toolTip() != ""
    assert win.docs_act.text() != ""
    win.close()


def test_subject_menu_and_badge(qapp, tmp_path: Path):
    repo = ProblemRepository()
    tutor = LocalTutorService(repo)
    win = MainWindow(
        tutor=tutor,
        problem_repo=repo,
        history_repo=HistoryRepository(tmp_path / "h_subj.db"),
        options=AppOptions(),
        settings_repo=SettingsRepository(tmp_path / "s_subj.json"),
    )
    assert win.subject_badge.text() != ""
    assert win.subject_menu.title() != ""
    assert len(win.subject_menu.actions()) >= 2  # "Tất cả" + các môn

    win._set_subject_filter("math")
    assert win._subject_filter == "math"
    win._set_subject_filter(None)
    assert win._subject_filter is None
    win.close()


def test_catalog_dialog_search_filters_rows(qapp):
    from pyandes.ui.dialogs import CatalogDialog

    dlg = CatalogDialog("Test", ["A", "B"], [["alpha", "one"], ["beta", "two"], ["gamma", "three"]])
    assert dlg._table.rowCount() == 3
    dlg.search.setText("beta")
    assert [dlg._table.isRowHidden(r) for r in range(3)] == [True, False, True]
    dlg.search.setText("")
    assert [dlg._table.isRowHidden(r) for r in range(3)] == [False, False, False]
    dlg.close()


def test_settings_repo_persists_ui_state(tmp_path: Path):
    repo = SettingsRepository(tmp_path / "s_state.json")
    opts = AppOptions()
    opts.window_geometry = "AAAA"
    opts.last_problem_id = "fma"
    opts.subject_filter = "physics"
    repo.save(opts)
    loaded = repo.load()
    assert loaded.window_geometry == "AAAA"
    assert loaded.last_problem_id == "fma"
    assert loaded.subject_filter == "physics"


def test_main_window_saves_ui_state_on_close(qapp, tmp_path: Path):
    repo = ProblemRepository()
    tutor = LocalTutorService(repo)
    srepo = SettingsRepository(tmp_path / "s_close.json")
    win = MainWindow(
        tutor=tutor,
        problem_repo=repo,
        history_repo=HistoryRepository(tmp_path / "h_close.db"),
        options=AppOptions(),
        settings_repo=srepo,
    )
    win._load_problem("fma")
    win._set_subject_filter("physics")
    win.close()
    loaded = srepo.load()
    assert loaded.last_problem_id == "fma"
    assert loaded.subject_filter == "physics"


def test_z_axis_vector_direction_out_and_in(qapp, tmp_path: Path):
    from pyandes.ui.commands import ModifyItemStateCommand
    from pyandes.ui.dialogs import VectorPropertiesDialog

    repo = ProblemRepository()
    hist = HistoryRepository(tmp_path / "h_z.db")
    srepo = SettingsRepository(tmp_path / "s_z.json")
    tutor = LocalTutorService(repo)
    win = MainWindow(
        tutor=tutor,
        problem_repo=repo,
        history_repo=hist,
        options=AppOptions(),
        settings_repo=srepo,
    )

    vec = win.canvas.add_vector_programmatic(QPointF(0, 0), QPointF(80, 0), "B")
    assert vec.z_axis is False
    assert vec.z_dir == "out"

    # Chuyển sang vectơ trục z hướng vào trong màn hình (⊗) qua Undo/Redo
    old_state = vec.snapshot_state()
    new_state = dict(old_state, z_axis=True, z_dir="in")
    vec.apply_state(new_state)
    win.canvas.undo_stack.push(ModifyItemStateCommand(vec, old_state, new_state, "Set z-in"))

    entry = vec.to_entry()
    assert entry.z_axis is True
    assert entry.z_dir == "in"

    win.canvas.undo_stack.undo()
    assert vec.z_axis is False
    assert vec.z_dir == "out"
    win.canvas.undo_stack.redo()
    assert vec.z_axis is True
    assert vec.z_dir == "in"

    # Nhân đôi vectơ trục z vẫn giữ đúng chiều vào trong (⊗)
    win.canvas._duplicate_vector(vec)
    vecs = win.canvas.vectors()
    assert len(vecs) == 2
    assert all(v.z_axis and v.z_dir == "in" for v in vecs)

    # Kiểm tra hộp thoại VectorPropertiesDialog khóa/mở ô chọn chiều z và trả về đúng z_dir
    dlg = VectorPropertiesDialog("B", vec.quantity_kind, vec.body, 0.0, 80.0, z_axis=False, z_dir="out")
    assert dlg.z_dir_combo.isEnabled() is False
    dlg.z_check.setChecked(True)
    assert dlg.z_dir_combo.isEnabled() is True
    in_idx = dlg.z_dir_combo.findData("in")
    assert in_idx >= 0
    dlg.z_dir_combo.setCurrentIndex(in_idx)
    res = dlg.values()
    assert res["z_axis"] is True
    assert res["z_dir"] == "in"

    dlg.close()
    win.close()


def test_all_canvas_shapes_and_text_are_resizable_with_undo(qapp, tmp_path: Path):
    from PyQt6.QtCore import QRectF
    from pyandes.ui.canvas import (
        CanvasEquationItem,
        DiagramEllipseItem,
        DiagramLineItem,
        DiagramRectItem,
        TextNoteItem,
    )
    from pyandes.ui.commands import AddItemCommand, ModifyItemStateCommand

    repo = ProblemRepository()
    hist = HistoryRepository(tmp_path / "h_resize.db")
    srepo = SettingsRepository(tmp_path / "s_resize.json")
    tutor = LocalTutorService(repo)
    win = MainWindow(
        tutor=tutor,
        problem_repo=repo,
        history_repo=hist,
        options=AppOptions(),
        settings_repo=srepo,
    )

    # 1) Hình chữ nhật: 4 chốt góc + resize + Undo/Redo
    rect = DiagramRectItem(QRectF(0, 0, 80, 50))
    win.canvas.undo_stack.push(AddItemCommand(win.scene, rect, "Add rect"))
    rect.setSelected(True)
    assert rect.hit_handle(QPointF(80, 50)) == "br"
    old_r = rect.snapshot_state()
    rect.drag_handle("br", QPointF(140, 100))
    win.canvas.undo_stack.push(ModifyItemStateCommand(rect, old_r, rect.snapshot_state(), "Resize rect"))
    assert rect.rect().width() == 140
    assert rect.rect().height() == 100
    win.canvas.undo_stack.undo()
    assert rect.rect().width() == 80

    # 2) Elip: 4 chốt góc + resize
    ell = DiagramEllipseItem(QRectF(10, 10, 60, 60))
    win.canvas.undo_stack.push(AddItemCommand(win.scene, ell, "Add ellipse"))
    ell.setSelected(True)
    assert ell.hit_handle(QPointF(10, 10)) == "tl"
    ell.drag_handle("br", QPointF(110, 90))
    assert ell.rect().width() == 100 and ell.rect().height() == 80

    # 3) Đoạn thẳng: 2 chốt đầu/cuối + kéo đổi dài
    line = DiagramLineItem(0, 0, 50, 0)
    win.canvas.undo_stack.push(AddItemCommand(win.scene, line, "Add line"))
    line.setSelected(True)
    assert line.hit_handle(QPointF(50, 0)) == "p2"
    line.drag_handle("p2", QPointF(120, 0))
    assert line.line().x2() == 120

    # 4) Phương trình & Chú thích văn bản: chốt góc phải-dưới đổi cỡ chữ + Undo
    eq = CanvasEquationItem("ceq_1", "F = m * a", QPointF(0, 0), win.options)
    win.canvas.undo_stack.push(AddItemCommand(win.scene, eq, "Add eq"))
    eq.setSelected(True)
    old_eq = eq.snapshot_state()
    new_pt = eq.resize_from_scene_pos(QPointF(100, 40))
    assert new_pt > 12.0
    win.canvas.undo_stack.push(ModifyItemStateCommand(eq, old_eq, eq.snapshot_state(), "Resize eq"))
    win.canvas.undo_stack.undo()
    assert eq.font().pointSizeF() == old_eq["font_size"]

    note = TextNoteItem("Ghi chú", QPointF(0, 50))
    win.canvas.undo_stack.push(AddItemCommand(win.scene, note, "Add note"))
    note.setSelected(True)
    assert note.resize_from_scene_pos(QPointF(80, 90)) > 11.0

    win.close()


def test_quick_tour_dialog_builds(qapp):
    from pyandes.ui.dialogs import QuickTourDialog

    dlg = QuickTourDialog()
    text = dlg.viewer.toPlainText()
    assert ("Thư viện" in text) or ("Library" in text)
    assert ("Kiểm tra" in text) or ("Check" in text)
    dlg.close()

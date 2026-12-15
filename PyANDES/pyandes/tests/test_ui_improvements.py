# -*- coding: utf-8 -*-
"""Kiểm thử các cải tiến giao diện PyAndes: menu Sửa/Sơ đồ/Xem, xuất ảnh,
kiểm tra từng công thức, bảng Vectơ, preset vectơ, icon HiDPI và phím tắt."""
from __future__ import annotations

from pathlib import Path

from PyQt6.QtCore import QPointF, QSize, Qt
from PyQt6.QtWidgets import QApplication, QFileDialog

from pyandes.core.schemas import EntryStatus, QuantityKind
from pyandes.storage.history_repo import HistoryRepository
from pyandes.storage.problem_repo import ProblemRepository
from pyandes.storage.settings_repo import SettingsRepository
from pyandes.tutor.service import LocalTutorService
from pyandes.ui.canvas import Tool
from pyandes.ui.icons import make_tool_icon
from pyandes.ui.main_window import MainWindow
from pyandes.ui.options import AppOptions


def _make_window(tmp_path: Path) -> MainWindow:
    repo = ProblemRepository()
    tutor = LocalTutorService(repo)
    return MainWindow(
        tutor=tutor,
        problem_repo=repo,
        history_repo=HistoryRepository(tmp_path / "h.db"),
        options=AppOptions(),
        settings_repo=SettingsRepository(tmp_path / "s.json"),
    )


def test_extra_menus_present_and_titled(qapp, tmp_path: Path):
    win = _make_window(tmp_path)
    assert win.edit_menu.title() in ("Sửa", "Edit")
    assert win.diagram_menu.title() in ("Sơ đồ", "Diagram")
    assert win.view_menu.title() in ("Xem", "View")
    # Menu "Sơ đồ" có submenu Vectơ + Preset đại lượng
    assert win.vector_menu is not None
    assert len(win.vector_menu.actions()) >= 5
    win.close()


def test_edit_menu_select_all_and_states(qapp, tmp_path: Path):
    win = _make_window(tmp_path)
    win.canvas.add_vector_programmatic(QPointF(0, 0), QPointF(100, 0), "F")
    win.canvas.select_all()
    assert len(win.scene.selectedItems()) == 1
    assert win.delete_act.isEnabled()
    win.close()


def test_export_diagram_writes_png(qapp, tmp_path: Path, monkeypatch):
    win = _make_window(tmp_path)
    win.canvas.add_vector_programmatic(QPointF(0, 0), QPointF(120, 40), "F")
    out = tmp_path / "diagram.png"
    monkeypatch.setattr(
        QFileDialog,
        "getSaveFileName",
        staticmethod(lambda *a, **k: (str(out), "PNG (*.png)")),
    )
    win._export_diagram()
    assert out.exists()
    assert out.stat().st_size > 0
    win.close()


def test_per_equation_validate_marks_status(qapp, tmp_path: Path):
    win = _make_window(tmp_path)
    win._load_problem("fma")
    row = win.eq_panel._rows[0]
    row.edit.setText("F = m * a")
    row.status_btn.click()
    assert row.status_btn.text() == "✓"
    assert "border-radius" in row.status_btn.styleSheet()
    win.close()


def test_vector_table_lists_vectors_without_touching_scalar_table(qapp, tmp_path: Path):
    win = _make_window(tmp_path)
    win._load_problem("vec1ay")
    scalar_rows = win.var_panel.table.rowCount()
    win.canvas.add_vector_programmatic(
        QPointF(0, 0), QPointF(100, 0), "N", QuantityKind.FORCE.value
    )
    win._refresh_vector_table()
    vt = win.var_panel.vector_table
    assert vt.rowCount() == 1
    assert vt.item(0, 0).text() == "N"
    assert vt.item(0, 2).text().endswith("°")  # Hướng (độ)
    # Bảng biến vô hướng không bị thay đổi số dòng
    assert win.var_panel.table.rowCount() == scalar_rows
    assert not win.var_panel.vector_table.isHidden()
    win.close()


def test_vector_preset_sets_label_kind_and_tool(qapp, tmp_path: Path):
    win = _make_window(tmp_path)
    win._select_vector_preset("a", QuantityKind.ACCELERATION.value)
    assert win.canvas.vector_preset() == ("a", QuantityKind.ACCELERATION.value)
    assert win.canvas.tool() == Tool.VECTOR
    assert "Gia tốc" in win.status_hint.text() or "acceleration" in win.status_hint.text().lower()
    win.close()


def test_hint_icon_and_hidpi_icons_non_null(qapp):
    assert not make_tool_icon("hint").isNull()
    assert not make_tool_icon("line").isNull()
    pix = make_tool_icon("settings").pixmap(24, 24)
    assert not pix.isNull()


def test_view_toggles_hide_panels(qapp, tmp_path: Path):
    win = _make_window(tmp_path)
    win.right_pane_act.setChecked(False)
    assert win.right_splitter.isHidden()
    win.right_pane_act.setChecked(True)
    assert not win.right_splitter.isHidden()

    win.toolstrip_act.setChecked(False)
    assert win.toolstrip.isHidden()
    win.toolstrip_act.setChecked(True)

    win.zoombar_act.setChecked(False)
    assert win.canvas.zoom_bar.isHidden()
    win.close()


def test_tool_shortcut_does_not_fire_while_typing_in_equation(qapp, tmp_path: Path):
    from PyQt6.QtTest import QTest

    win = _make_window(tmp_path)
    win._load_problem("fma")
    win._select_tool(Tool.SELECT)
    edit = win.eq_panel._rows[0].edit
    edit.setFocus()
    QTest.keyClick(edit, Qt.Key.Key_A)
    QTest.keyClick(edit, Qt.Key.Key_L)
    # Gõ chữ trong ô nhập KHÔNG được đổi công cụ vẽ
    assert win.canvas.tool() == Tool.SELECT
    assert "a" in edit.text() or "l" in edit.text()
    win.close()


def test_tool_icons_have_edge_margin(qapp):
    from pyandes.ui.icons import make_tool_icon

    for name in ("line", "rect", "ellipse", "text", "equation", "vector", "axes", "select"):
        img = make_tool_icon(name).pixmap(QSize(20, 20)).toImage()
        xs, ys = [], []
        for y in range(img.height()):
            for x in range(img.width()):
                if img.pixelColor(x, y).alpha() > 0:
                    xs.append(x)
                    ys.append(y)
        assert xs, f"icon {name} rỗng"
        # Không chạm mép ⇒ không bị cắt cạnh.
        assert min(xs) > 0 and min(ys) > 0, name
        assert max(xs) < img.width() - 1 and max(ys) < img.height() - 1, name


def test_left_toolstrip_icon_size_set_and_icons_non_null(qapp, tmp_path: Path):
    win = _make_window(tmp_path)
    size = win.toolstrip.iconSize()
    # Icon-size phải được đặt rõ ràng để icon vẽ ở 24px không bị cắt cạnh trong nút nhỏ.
    assert (size.width(), size.height()) == (20, 20)
    for _tool, act in win._tool_actions.items():
        assert not act.icon().isNull()
    win.close()


def test_zoom_reset_label_is_not_duplicate_100(qapp, tmp_path: Path):
    win = _make_window(tmp_path)
    # Ô nhập % vẫn là "100%"; nút reset dùng nhãn "1:1" để không lặp.
    assert win.canvas.zoom_bar.btn_reset.text() != "100%"
    assert win.canvas.zoom_bar.btn_reset.text() == "1:1"
    win.close()


def test_equation_delete_line_renumbers(qapp, tmp_path: Path):
    win = _make_window(tmp_path)
    win._load_problem("fma")
    assert len(win.eq_panel._rows) == 4
    win.eq_panel._rows[0].delete_btn.click()
    assert len(win.eq_panel._rows) == 3
    assert win.eq_panel._rows[0].number.text() == "1."
    win.close()


def test_symbol_bar_adapts_to_problem_variables(qapp, tmp_path: Path):
    win = _make_window(tmp_path)
    win._load_problem("math_pythagoras")
    labels = [b.text() for b in win.eq_panel._sym_buttons]
    assert "a" in labels and "b" in labels and "c" in labels
    assert "x" not in labels and "y" not in labels
    win.close()


def test_workspace_persists_between_sessions(qapp, tmp_path: Path):
    srepo = SettingsRepository(tmp_path / "s.json")
    repo = ProblemRepository()
    win = MainWindow(
        tutor=LocalTutorService(repo),
        problem_repo=repo,
        history_repo=HistoryRepository(tmp_path / "h.db"),
        options=AppOptions(),
        settings_repo=srepo,
    )
    win._load_problem("fma")
    win.canvas.add_vector_programmatic(QPointF(0, 0), QPointF(100, 0), "N")
    win.canvas.add_vector_programmatic(QPointF(0, 0), QPointF(0, 60), "P")
    win.close()

    win2 = MainWindow(
        tutor=LocalTutorService(repo),
        problem_repo=repo,
        history_repo=HistoryRepository(tmp_path / "h2.db"),
        options=srepo.load(),
        settings_repo=srepo,
    )
    assert win2._problem.id == "fma"
    labels = sorted(v.label for v in win2.canvas.vectors())
    assert labels == ["N", "P"]
    win2.close()


def test_reset_clears_saved_workspace(qapp, tmp_path: Path):
    win = _make_window(tmp_path)
    win._load_problem("fma")
    win.canvas.add_vector_programmatic(QPointF(0, 0), QPointF(100, 0), "N")
    win._reset_current()
    assert len(win.canvas.vectors()) == 0
    win.close()


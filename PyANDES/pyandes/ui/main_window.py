# -*- coding: utf-8 -*-
"""Cửa sổ chính PyAndes Workbench — chuẩn Andes gốc + nút bánh răng Cài đặt + i18n Anh/Việt."""
from __future__ import annotations

import re
from pathlib import Path
from typing import Dict

from PyQt6.QtCore import QByteArray, QRectF, QSize, Qt, QTimer
from PyQt6.QtGui import QAction, QActionGroup, QColor, QImage, QKeySequence, QPainter
from PyQt6.QtWidgets import (
    QApplication,
    QDialog,
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QSplitter,
    QStatusBar,
    QTabWidget,
    QToolBar,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

from ..core.catalog import rows_for
from ..core.i18n import i18n, tr
from ..core.protocol import (
    FeedbackMessage,
    IConversationalTutor,
    IInspectableTutor,
    ITutorService,
    TutorResponse,
)
from ..core.schemas import (
    CheckMode,
    ProblemData,
    QuantityKind,
    TaskStatus,
    WorkspaceSnapshot,
    WorkspaceState,
)
from ..core.subject_profile import SubjectProfile, available_subjects, get_subject_profile
from ..storage.history_repo import HistoryRepository
from ..storage.problem_repo import ProblemRepository
from ..storage.settings_repo import SettingsRepository
from ..storage.workspace_repo import WorkspaceRepository
from . import theme
from .canvas import AxesItem, CanvasScene, CanvasView, Tool, VectorItem
from .commands import ModifyItemStateCommand
from .dialogs import (
    AxesPropertiesDialog,
    CatalogDialog,
    ExpertTraceDialog,
    HelpViewerDialog,
    HistoryDialog,
    OptionsDialog,
    ProblemAuthorDialog,
    ProblemBrowserDialog,
    QuickTourDialog,
    VectorPropertiesDialog,
)
from .icons import make_tool_icon
from .options import AppOptions
from .panels import EquationPanel, SkillPanel, TutorPanel, VariablePanel
from .qt_translator import apply_qt_builtin_language

# Preset vectơ nhanh (nhãn ASCII, loại đại lượng canonical) — nhãn hiển thị lấy từ khóa `qty.*`.
_VECTOR_PRESETS = (
    ("F", QuantityKind.FORCE.value),
    ("v", QuantityKind.VELOCITY.value),
    ("a", QuantityKind.ACCELERATION.value),
    ("d", QuantityKind.DISPLACEMENT.value),
    ("p", QuantityKind.MOMENTUM.value),
)


class MainWindow(QMainWindow):
    def __init__(
        self,
        tutor: ITutorService,
        problem_repo: ProblemRepository,
        history_repo: HistoryRepository,
        options: AppOptions | None = None,
        settings_repo: SettingsRepository | None = None,
    ) -> None:
        super().__init__()
        self.tutor = tutor
        self.problem_repo = problem_repo
        self.history_repo = history_repo
        # Chỉ lưu/khôi phục trạng thái UI khi caller truyền settings_repo (tránh ghi nhầm
        # vào settings thật khi dựng cửa sổ tạm trong test).
        self._persist_state = settings_repo is not None
        self.settings_repo = settings_repo or SettingsRepository()
        # Bản vẽ lưu theo bài nằm cạnh settings (tự cô lập khi test dùng settings tạm).
        self.workspace_repo = (
            WorkspaceRepository(self.settings_repo.path.parent / "workspaces")
            if self._persist_state
            else None
        )
        self.options = options or self.settings_repo.load()
        i18n.set_language(self.options.language)

        self._problem: ProblemData = self.tutor.current_problem()
        self._elapsed = 0
        self._tool_actions: Dict[Tool, QAction] = {}

        self.resize(1340, 840)

        self._build_ui()
        self._build_menus()
        self._build_left_toolstrip()
        self._build_status()
        self._connect_signals()

        self._timer = QTimer(self)
        self._timer.setInterval(1000)
        self._timer.timeout.connect(self._tick)

        # Tự động cập nhật bảng màu Light/Dark khi hệ điều hành đổi giao diện
        try:
            hints = QApplication.styleHints()
            if hints is not None and hasattr(hints, "colorSchemeChanged"):
                hints.colorSchemeChanged.connect(lambda _scheme: self._apply_options())
        except Exception:
            pass

        if self._persist_state:
            self._restore_window_state()
        self._apply_options()
        start_id = self._problem.id
        valid_ids = {s.id for s in self.tutor.list_problems()}
        if (
            self._persist_state
            and self.options.last_problem_id
            and self.options.last_problem_id in valid_ids
        ):
            start_id = self.options.last_problem_id
        self._load_problem(start_id)

    # ------------------------------------------------------------------
    # Dựng giao diện chuẩn Andes gốc + nút bánh răng Cài đặt
    # ------------------------------------------------------------------

    def _build_ui(self) -> None:
        self.setStyleSheet(theme.build_qss(self.options.font_size))

        top_bar = QFrame()
        top_bar.setObjectName("AndesTopBar")
        top_layout = QHBoxLayout(top_bar)
        top_layout.setContentsMargins(10, 5, 10, 5)
        top_layout.setSpacing(8)

        self.code_badge = QLabel("")
        self.code_badge.setObjectName("ProblemCodeBadge")
        self.code_badge.setMaximumWidth(300)
        top_layout.addWidget(self.code_badge)

        self.mode_badge = QLabel("")
        top_layout.addWidget(self.mode_badge)

        # Nút mũi tên Undo / Redo trực quan trên thanh trên
        self.undo_btn = QToolButton()
        self.undo_btn.setObjectName("TopIconBtn")
        self.undo_btn.setIcon(make_tool_icon("undo"))
        self.undo_btn.setIconSize(QSize(17, 17))
        self.undo_btn.setFixedSize(30, 28)
        self.undo_btn.setShortcut(QKeySequence.StandardKey.Undo)
        self.undo_btn.setEnabled(False)

        self.redo_btn = QToolButton()
        self.redo_btn.setObjectName("TopIconBtn")
        self.redo_btn.setIcon(make_tool_icon("redo"))
        self.redo_btn.setIconSize(QSize(17, 17))
        self.redo_btn.setFixedSize(30, 28)
        self.redo_btn.setShortcut(QKeySequence.StandardKey.Redo)
        self.redo_btn.setEnabled(False)

        # Cụm nút thao tác Canvas nhanh từ PyPAKMA_2: Xoá chọn, Xoá bảng vẽ, Bật/tắt lưới
        self.delete_btn = QToolButton()
        self.delete_btn.setObjectName("TopIconBtn")
        self.delete_btn.setIcon(make_tool_icon("delete"))
        self.delete_btn.setIconSize(QSize(17, 17))
        self.delete_btn.setFixedSize(30, 28)
        self.delete_btn.setShortcut(QKeySequence.StandardKey.Delete)
        self.delete_btn.setEnabled(False)

        self.clear_btn = QToolButton()
        self.clear_btn.setObjectName("TopIconBtn")
        self.clear_btn.setIcon(make_tool_icon("clear"))
        self.clear_btn.setIconSize(QSize(17, 17))
        self.clear_btn.setFixedSize(30, 28)

        self.grid_btn = QToolButton()
        self.grid_btn.setObjectName("TopIconBtn")
        self.grid_btn.setIcon(make_tool_icon("grid"))
        self.grid_btn.setIconSize(QSize(17, 17))
        self.grid_btn.setFixedSize(30, 28)
        self.grid_btn.setCheckable(True)
        self.grid_btn.setChecked(self.options.show_grid)

        top_layout.addWidget(self.undo_btn)
        top_layout.addWidget(self.redo_btn)
        top_layout.addWidget(self.delete_btn)
        top_layout.addWidget(self.clear_btn)
        top_layout.addWidget(self.grid_btn)

        top_layout.addStretch(1)

        self.progress_label = QLabel("")
        self.progress_label.setObjectName("Muted")
        top_layout.addWidget(self.progress_label)

        self.timer_caption = QLabel("")
        self.timer_caption.setObjectName("Muted")
        top_layout.addWidget(self.timer_caption)

        self.timer_label = QLabel("00:00")
        self.timer_label.setObjectName("Muted")
        top_layout.addWidget(self.timer_label)

        # Nhãn môn học hiện tại (General Workbench + Subject Profile)
        self.subject_badge = QLabel("")
        self.subject_badge.setObjectName("Muted")
        top_layout.addWidget(self.subject_badge)

        self.browse_btn = QPushButton()
        self.browse_btn.clicked.connect(self._open_problem_browser)
        self.kb_trace_btn = QPushButton()
        self.kb_trace_btn.clicked.connect(self._open_kb_trace)

        # Nút Cài đặt hệ thống có logo bánh răng nổi bật ở góc phải
        self.settings_btn = QToolButton()
        self.settings_btn.setObjectName("TopIconBtn")
        self.settings_btn.setIcon(make_tool_icon("settings"))
        self.settings_btn.setIconSize(QSize(18, 18))
        self.settings_btn.setFixedSize(32, 30)
        self.settings_btn.setShortcut("Ctrl+,")
        self.settings_btn.clicked.connect(self._open_options)

        top_layout.addWidget(self.browse_btn)
        top_layout.addWidget(self.kb_trace_btn)
        top_layout.addWidget(self.settings_btn)

        # Khung trái: Đề bài + Canvas FBD
        left_pane = QFrame()
        left_pane.setObjectName("PaneFrame")
        left_layout = QVBoxLayout(left_pane)
        left_layout.setContentsMargins(0, 0, 0, 0)
        left_layout.setSpacing(0)

        stmt_box = QFrame()
        stmt_box.setObjectName("StatementBox")
        stmt_layout = QVBoxLayout(stmt_box)
        stmt_layout.setContentsMargins(12, 8, 12, 8)
        stmt_layout.setSpacing(4)
        self.title_label = QLabel()
        self.title_label.setObjectName("ProblemTitle")
        self.statement_label = QLabel()
        self.statement_label.setWordWrap(True)
        self.givens_label = QLabel()
        self.givens_label.setObjectName("Muted")
        self.givens_label.setWordWrap(True)
        stmt_layout.addWidget(self.title_label)
        stmt_layout.addWidget(self.statement_label)
        stmt_layout.addWidget(self.givens_label)
        left_layout.addWidget(stmt_box)

        # Thanh dieu huong giai doan hoc tap (Learning Mode stage progress navigator)
        self.stage_bar = QFrame()
        self.stage_bar.setObjectName("TabSubBar")
        self._stage_layout = QHBoxLayout(self.stage_bar)
        self._stage_layout.setContentsMargins(12, 4, 12, 4)
        self._stage_layout.setSpacing(6)
        self._stage_caption = QLabel("")
        self._stage_caption.setObjectName("Muted")
        self._stage_layout.addWidget(self._stage_caption)
        self._stage_layout.addStretch(1)
        self._stage_labels: list[QLabel] = []
        self._current_stage_id: str = ""
        self._task_states: Dict[str, str] = {}
        left_layout.addWidget(self.stage_bar)

        self.scene = CanvasScene(self.options)
        self.canvas = CanvasView(self.scene, self.options)
        left_layout.addWidget(self.canvas, 1)

        # Khung phải: 2 phần thoáng — trên là Tab (Phương trình | Biến số | Kỹ năng), dưới là Gia sư
        self.eq_panel = EquationPanel(self.options, embedded=True)
        self.var_panel = VariablePanel(self.options, embedded=True)
        self.skill_panel = SkillPanel()
        self.tutor_panel = TutorPanel(self.options, skill_panel=self.skill_panel)

        self.work_tabs = QTabWidget()
        self.work_tabs.setObjectName("WorkTabs")
        self.work_tabs.setDocumentMode(False)
        self.work_tabs.addTab(self.eq_panel, "")
        self.work_tabs.addTab(self.var_panel, "")
        self.work_tabs.addTab(self.skill_panel, "")

        right_splitter = QSplitter(Qt.Orientation.Vertical)
        right_splitter.setHandleWidth(7)
        right_splitter.addWidget(self.work_tabs)
        right_splitter.addWidget(self.tutor_panel)
        right_splitter.setSizes([290, 430])
        right_splitter.setChildrenCollapsible(False)
        self.right_splitter = right_splitter

        main_splitter = QSplitter(Qt.Orientation.Horizontal)
        main_splitter.setHandleWidth(7)
        main_splitter.addWidget(left_pane)
        main_splitter.addWidget(right_splitter)
        main_splitter.setStretchFactor(0, 3)
        main_splitter.setStretchFactor(1, 2)
        main_splitter.setSizes([820, 440])
        main_splitter.setChildrenCollapsible(False)

        central = QWidget()
        central.setObjectName("Central")
        root = QVBoxLayout(central)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)
        root.addWidget(top_bar)

        body_wrap = QWidget()
        body_layout = QVBoxLayout(body_wrap)
        body_layout.setContentsMargins(6, 6, 6, 6)
        body_layout.addWidget(main_splitter, 1)
        root.addWidget(body_wrap, 1)

        self.setCentralWidget(central)

    def _build_menus(self) -> None:
        bar = self.menuBar()
        self._subject_filter: str | None = (
            (getattr(self.options, "subject_filter", "") or None)
            if self._persist_state
            else None
        )
        self.problem_menu = bar.addMenu("")
        self.subject_menu = bar.addMenu("")
        self.edit_menu = bar.addMenu("")
        self.diagram_menu = bar.addMenu("")
        self.physics_menu = bar.addMenu("")
        self.view_menu = bar.addMenu("")
        self.help_menu = bar.addMenu("")

        self._physics_actions: Dict[str, QAction] = {}
        self._diagram_tool_actions: Dict[Tool, QAction] = {}

        self._rebuild_subject_menu()
        self._build_edit_menu()
        self._build_diagram_menu()
        self._build_view_menu()

        self.tour_act = QAction("", self)
        self.tour_act.triggered.connect(self._show_quick_tour)
        self.help_menu.addAction(self.tour_act)

        self.docs_act = QAction("", self)
        self.docs_act.setShortcut("Ctrl+Shift+D")
        self.docs_act.triggered.connect(self._show_docs)
        self.help_menu.addAction(self.docs_act)
        self.help_menu.addSeparator()

        self.about_act = QAction("", self)
        self.about_act.triggered.connect(self._show_about)
        self.help_menu.addAction(self.about_act)

        self._rebuild_problem_menu()

    def _rebuild_problem_menu(self) -> None:
        # Danh sách từng bài được lược bỏ để tránh trùng với Thư viện bài tập (Problem Browser).
        self.problem_menu.clear()
        browse_act = QAction(tr("menu.open_library"), self)
        browse_act.setShortcut("Ctrl+O")
        browse_act.triggered.connect(self._open_problem_browser)
        self.problem_menu.addAction(browse_act)

        author_act = QAction(tr("menu.author_json"), self)
        author_act.triggered.connect(self._open_author_dialog)
        self.problem_menu.addAction(author_act)

        hist_act = QAction(tr("menu.history").replace("&", "&&"), self)
        hist_act.triggered.connect(self._open_history_dialog)
        self.problem_menu.addAction(hist_act)

        self.problem_menu.addSeparator()
        reset_act = QAction(tr("menu.reset_problem"), self)
        reset_act.setShortcut("Ctrl+N")
        reset_act.triggered.connect(self._reset_current)
        self.problem_menu.addAction(reset_act)

        quit_act = QAction(tr("menu.quit"), self)
        quit_act.setShortcut("Ctrl+Q")
        quit_act.triggered.connect(self.close)
        self.problem_menu.addAction(quit_act)

    # ------------------------------------------------------------------
    # Menu mở rộng chuẩn Andes gốc: Sửa / Sơ đồ / Xem (khám phá chức năng)
    # ------------------------------------------------------------------

    def _build_edit_menu(self) -> None:
        self.edit_menu.clear()
        # Lưu ý: KHÔNG đặt lại phím tắt Undo/Redo/Delete cho QAction vì các nút
        # trên thanh trên (self.undo_btn...) đã sở hữu phím tắt đó — tránh xung đột
        # "ambigous shortcut" khiến cả hai ngừng hoạt động.
        self.undo_act = QAction(tr("menu.edit.undo"), self)
        self.undo_act.triggered.connect(self.canvas.undo_stack.undo)
        self.redo_act = QAction(tr("menu.edit.redo"), self)
        self.redo_act.triggered.connect(self.canvas.undo_stack.redo)
        self.delete_act = QAction(tr("menu.edit.delete"), self)
        self.delete_act.triggered.connect(self.canvas.delete_selected)
        self.duplicate_act = QAction(tr("menu.edit.duplicate"), self)
        self.duplicate_act.setShortcut("Ctrl+D")
        self.duplicate_act.triggered.connect(self.canvas.duplicate_selected)
        self.clear_canvas_act = QAction(tr("menu.edit.clear"), self)
        self.clear_canvas_act.triggered.connect(self.canvas.clear_via_undo)
        self.select_all_act = QAction(tr("menu.edit.select_all"), self)
        self.select_all_act.setShortcut(QKeySequence.StandardKey.SelectAll)
        self.select_all_act.triggered.connect(self.canvas.select_all)

        self.edit_menu.addAction(self.undo_act)
        self.edit_menu.addAction(self.redo_act)
        self.edit_menu.addSeparator()
        self.edit_menu.addAction(self.delete_act)
        self.edit_menu.addAction(self.duplicate_act)
        self.edit_menu.addAction(self.clear_canvas_act)
        self.edit_menu.addSeparator()
        self.edit_menu.addAction(self.select_all_act)

        self.undo_act.setEnabled(False)
        self.redo_act.setEnabled(False)
        self.delete_act.setEnabled(False)
        self.duplicate_act.setEnabled(False)

    def _build_diagram_menu(self) -> None:
        self.diagram_menu.clear()
        tool_items = (
            (Tool.LINE, "menu.diagram.line"),
            (Tool.RECT, "menu.diagram.rect"),
            (Tool.ELLIPSE, "menu.diagram.ellipse"),
            (Tool.TEXT, "menu.diagram.text"),
            (Tool.EQUATION, "menu.diagram.equation"),
            (Tool.AXES, "menu.diagram.axes"),
        )
        for tool, key in tool_items:
            act = QAction(tr(key), self)
            act.triggered.connect(lambda _c=False, t=tool: self._select_tool(t))
            self.diagram_menu.addAction(act)
            self._diagram_tool_actions[tool] = act

        self.vector_menu = self.diagram_menu.addMenu(
            tr("menu.diagram.vector").replace("&", "&&")
        )
        for label, kind in _VECTOR_PRESETS:
            act = QAction(tr(f"qty.{kind}"), self)
            act.triggered.connect(
                lambda _c=False, lbl=label, k=kind: self._select_vector_preset(lbl, k)
            )
            self.vector_menu.addAction(act)

        self.diagram_menu.addSeparator()
        self.export_act = QAction(tr("menu.diagram.export"), self)
        self.export_act.triggered.connect(self._export_diagram)
        self.print_act = QAction(tr("menu.diagram.print"), self)
        self.print_act.triggered.connect(self._print_diagram)
        self.diagram_menu.addAction(self.export_act)
        self.diagram_menu.addAction(self.print_act)
        self.diagram_menu.addSeparator()
        self.select_tool_act = QAction(tr("menu.diagram.select"), self)
        self.select_tool_act.triggered.connect(lambda: self._select_tool(Tool.SELECT))
        self.diagram_menu.addAction(self.select_tool_act)

    def _build_view_menu(self) -> None:
        self.view_menu.clear()
        self.right_pane_act = QAction(tr("menu.view.toggle_right"), self)
        self.right_pane_act.setCheckable(True)
        self.right_pane_act.setChecked(True)
        self.right_pane_act.toggled.connect(self._toggle_right_pane)

        self.toolstrip_act = QAction(tr("menu.view.toggle_toolstrip"), self)
        self.toolstrip_act.setCheckable(True)
        self.toolstrip_act.setChecked(True)
        self.toolstrip_act.toggled.connect(self._toggle_toolstrip)

        self.zoombar_act = QAction(tr("menu.view.toggle_zoom"), self)
        self.zoombar_act.setCheckable(True)
        self.zoombar_act.setChecked(True)
        self.zoombar_act.toggled.connect(self._toggle_zoom_bar)

        self.grid_act = QAction(tr("menu.view.grid"), self)
        self.grid_act.setCheckable(True)
        self.grid_act.setChecked(self.options.show_grid)
        self.grid_act.toggled.connect(self._on_grid_act_toggled)

        self.zoom_in_act = QAction(tr("menu.view.zoom_in"), self)
        self.zoom_in_act.triggered.connect(self.canvas.zoom_in)
        self.zoom_out_act = QAction(tr("menu.view.zoom_out"), self)
        self.zoom_out_act.triggered.connect(self.canvas.zoom_out)
        self.zoom_fit_act = QAction(tr("menu.view.zoom_fit"), self)
        self.zoom_fit_act.triggered.connect(self.canvas.fit_view)
        self.zoom_reset_act = QAction(tr("menu.view.zoom_reset"), self)
        self.zoom_reset_act.triggered.connect(self.canvas.zoom_reset)

        self.view_menu.addAction(self.right_pane_act)
        self.view_menu.addAction(self.toolstrip_act)
        self.view_menu.addAction(self.zoombar_act)
        self.view_menu.addSeparator()
        self.view_menu.addAction(self.grid_act)
        self.view_menu.addSeparator()
        self.view_menu.addAction(self.zoom_in_act)
        self.view_menu.addAction(self.zoom_out_act)
        self.view_menu.addAction(self.zoom_fit_act)
        self.view_menu.addAction(self.zoom_reset_act)

    def _toggle_right_pane(self, checked: bool) -> None:
        self.right_splitter.setVisible(checked)

    def _toggle_toolstrip(self, checked: bool) -> None:
        if hasattr(self, "toolstrip") and self.toolstrip is not None:
            self.toolstrip.setVisible(checked)

    def _toggle_zoom_bar(self, checked: bool) -> None:
        self.canvas.zoom_bar.setVisible(checked)

    def _on_grid_act_toggled(self, checked: bool) -> None:
        self.options.show_grid = checked
        self.scene.update()
        self._sync_grid_button(checked)

    def _restore_window_state(self) -> None:
        geom = getattr(self.options, "window_geometry", "") or ""
        if geom:
            try:
                self.restoreGeometry(QByteArray.fromBase64(geom.encode("ascii")))
            except Exception:
                pass
        splitter_state = getattr(self.options, "right_splitter_state", "") or ""
        if splitter_state:
            try:
                self.right_splitter.restoreState(
                    QByteArray.fromBase64(splitter_state.encode("ascii"))
                )
            except Exception:
                pass

    def _rebuild_subject_menu(self) -> None:
        self.subject_menu.clear()
        self.subject_menu.setTitle(tr("menu.subject").replace("&", "&&"))
        all_act = QAction(tr("menu.subject.all"), self)
        all_act.setCheckable(True)
        all_act.setChecked(self._subject_filter is None)
        all_act.triggered.connect(lambda: self._set_subject_filter(None))
        self.subject_menu.addAction(all_act)
        self.subject_menu.addSeparator()
        for sid in available_subjects():
            act = QAction(tr(f"subject.{sid}"), self)
            act.setCheckable(True)
            act.setChecked(self._subject_filter == sid)
            act.triggered.connect(lambda _c=False, s=sid: self._set_subject_filter(s))
            self.subject_menu.addAction(act)

    def _set_subject_filter(self, subject: str | None) -> None:
        self._subject_filter = subject
        self._rebuild_subject_menu()
        self._rebuild_problem_menu()
        # Đổi CẢ workbench (công cụ vẽ, ký hiệu nhanh, menu tra cứu, nhãn môn) sang môn đã chọn,
        # không chỉ lọc danh sách bài — tránh hiển thị dữ liệu của môn khác.
        self._apply_subject_profile(get_subject_profile(subject or "general"))
        if subject:
            self.status_hint.setText(tr("status.subject_filter", subject=tr(f"subject.{subject}")))
        else:
            self.status_hint.setText(tr("status.ready"))

    def _build_left_toolstrip(self) -> None:
        strip = QToolBar("Tools")
        strip.setObjectName("AndesToolStrip")
        strip.setMovable(False)
        strip.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonIconOnly)
        # Icon vẽ ở 24px nhưng vùng chứa của nút nhỏ hơn (padding+border) khiến icon
        # bị cắt cạnh. Đặt icon-size rõ ràng (20px) để icon luôn nằm lọt trong nút.
        strip.setIconSize(QSize(20, 20))
        self.addToolBar(Qt.ToolBarArea.LeftToolBarArea, strip)
        self.toolstrip = strip

        group = QActionGroup(self)
        group.setExclusive(True)

        draw_tools = (
            (Tool.LINE, "line", "L"),
            (Tool.RECT, "rect", "R"),
            (Tool.ELLIPSE, "ellipse", "O"),
            (Tool.TEXT, "text", "T"),
            (Tool.EQUATION, "equation", "E"),
            (Tool.VECTOR, "vector", "V"),
            (Tool.AXES, "axes", "A"),
        )
        for tool, icon_name, shortcut in draw_tools:
            act = QAction(make_tool_icon(icon_name), "", self)
            act.setCheckable(True)
            act.setShortcut(shortcut)
            act.triggered.connect(lambda _c=False, t=tool: self._select_tool(t))
            group.addAction(act)
            strip.addAction(act)
            self._tool_actions[tool] = act

        strip.addSeparator()

        sel_act = QAction(make_tool_icon("select"), "", self)
        sel_act.setCheckable(True)
        sel_act.setChecked(True)
        sel_act.setShortcut("S")
        sel_act.triggered.connect(lambda: self._select_tool(Tool.SELECT))
        group.addAction(sel_act)
        strip.addAction(sel_act)
        self._tool_actions[Tool.SELECT] = sel_act

    def _build_status(self) -> None:
        bar = QStatusBar()
        self.status_hint = QLabel("")
        self.coord_label = QLabel("")
        self.coord_label.setObjectName("Muted")
        self.coord_label.setToolTip(tr("status.coord_tip"))
        bar.addWidget(self.status_hint, 1)
        bar.addPermanentWidget(self.coord_label)
        self.setStatusBar(bar)

    def _connect_signals(self) -> None:
        self.undo_btn.clicked.connect(self.canvas.undo_stack.undo)
        self.redo_btn.clicked.connect(self.canvas.undo_stack.redo)
        self.canvas.undo_stack.canUndoChanged.connect(self.undo_btn.setEnabled)
        self.canvas.undo_stack.canRedoChanged.connect(self.redo_btn.setEnabled)
        # Đồng bộ trạng thái bật/tắt cho các mục menu "Sửa"
        self.canvas.undo_stack.canUndoChanged.connect(self.undo_act.setEnabled)
        self.canvas.undo_stack.canRedoChanged.connect(self.redo_act.setEnabled)

        self.delete_btn.clicked.connect(self.canvas.delete_selected)
        self.clear_btn.clicked.connect(self.canvas.clear_via_undo)
        self.grid_btn.toggled.connect(self._on_grid_btn_toggled)
        self.canvas.grid_toggled.connect(self._sync_grid_button)
        self.scene.selectionChanged.connect(self._update_delete_btn_state)
        self.scene.selectionChanged.connect(self._update_edit_actions_state)
        self.canvas.tool_auto_reset.connect(lambda: self._select_tool(Tool.SELECT))

        self.canvas.entry_committed.connect(self._on_entry_committed)
        self.canvas.entry_deleted.connect(lambda _eid: self._refresh_vector_table())
        self.canvas.cursor_moved.connect(self._on_cursor_moved)
        self.canvas.vector_edit_requested.connect(self._edit_vector)
        self.canvas.axes_edit_requested.connect(self._edit_axes)

        self.var_panel.variable_committed.connect(self._on_entry_committed)
        self.eq_panel.equation_committed.connect(self._on_entry_committed)
        self.eq_panel.validate_requested.connect(self._check_equation)

        self.tutor_panel.check_requested.connect(self._check_all)
        self.tutor_panel.hint_requested.connect(self._request_hint)
        self.tutor_panel.question_asked.connect(self._on_question_asked)
        self.tutor_panel.hint_button.setShortcut("F1")

    # ------------------------------------------------------------------
    # Hot-switch Đa ngôn ngữ toàn hệ thống (`retranslate_ui`)
    # ------------------------------------------------------------------

    def retranslate_ui(self) -> None:
        self.setWindowTitle(tr("app.title"))

        # Menus
        self.problem_menu.setTitle(tr("menu.problem"))
        self._rebuild_subject_menu()
        self.edit_menu.setTitle(tr("menu.edit").replace("&", "&&"))
        self.diagram_menu.setTitle(tr("menu.diagram").replace("&", "&&"))
        self.view_menu.setTitle(tr("menu.view").replace("&", "&&"))
        self.help_menu.setTitle(tr("menu.help"))
        self.tour_act.setText(tr("menu.help.tour"))
        self.docs_act.setText(tr("menu.help.docs"))
        self.about_act.setText(tr("menu.help.about"))
        self._apply_subject_profile(get_subject_profile(self._problem.subject))
        self._rebuild_problem_menu()
        self._retranslate_extra_menus()

        # Top bar
        self.undo_btn.setToolTip(tr("topbar.undo_tip"))
        self.redo_btn.setToolTip(tr("topbar.redo_tip"))
        self.delete_btn.setToolTip(tr("topbar.delete_tip"))
        self.clear_btn.setToolTip(tr("topbar.clear_tip"))
        self.grid_btn.setToolTip(tr("topbar.grid_tip"))
        self.browse_btn.setText(tr("topbar.library"))
        self.kb_trace_btn.setText(tr("topbar.kb_trace"))
        self.kb_trace_btn.setToolTip(tr("topbar.kb_trace_tip"))
        self.browse_btn.setToolTip(tr("topbar.library_tip"))
        self.settings_btn.setToolTip(tr("topbar.settings_tip"))
        self.timer_caption.setText("⏱")
        self.timer_caption.setToolTip(tr("topbar.timer_tip"))
        self.timer_label.setToolTip(tr("topbar.timer_tip"))
        self._update_progress()
        self.coord_label.setToolTip(tr("status.coord_tip"))

        # Toolstrip tooltips
        tool_keys = {
            Tool.LINE: "tool.line",
            Tool.RECT: "tool.rect",
            Tool.ELLIPSE: "tool.ellipse",
            Tool.TEXT: "tool.text",
            Tool.EQUATION: "tool.equation",
            Tool.VECTOR: "tool.vector",
            Tool.AXES: "tool.axes",
            Tool.SELECT: "tool.select",
        }
        for t, key in tool_keys.items():
            if t in self._tool_actions:
                txt = tr(key)
                self._tool_actions[t].setText(txt)
                self._tool_actions[t].setToolTip(txt)

        # Thanh Zoom nổi góc dưới-phải Canvas
        self.canvas.zoom_bar.retranslate_ui()
        self.canvas._position_zoom_bar()

        # Mode badge + Statement + Givens + Variable descriptions
        self._update_mode_badge()
        self._refresh_problem_header()

        # Right panels & Tabs
        self.work_tabs.setTabText(0, tr("panel.tab.equations").replace("&", "&&"))
        self.work_tabs.setTabText(1, tr("panel.tab.variables").replace("&", "&&"))
        self.work_tabs.setTabText(2, tr("panel.tab.skills").replace("&", "&&"))
        self.var_panel.retranslate_ui()
        self.var_panel.update_given_descriptions(
            self._problem.get_givens(i18n.language()), self._problem.target
        )
        self.eq_panel.retranslate_ui()
        self.tutor_panel.retranslate_ui()
        self._refresh_stage_bar()
        self.status_hint.setText(tr("status.ready"))

    def _retranslate_extra_menus(self) -> None:
        """Cập nhật nhãn cho các menu Sửa / Sơ đồ / Xem khi hot-switch ngôn ngữ."""
        self.undo_act.setText(tr("menu.edit.undo"))
        self.redo_act.setText(tr("menu.edit.redo"))
        self.delete_act.setText(tr("menu.edit.delete"))
        self.duplicate_act.setText(tr("menu.edit.duplicate"))
        self.clear_canvas_act.setText(tr("menu.edit.clear"))
        self.select_all_act.setText(tr("menu.edit.select_all"))

        diag_keys = {
            Tool.LINE: "menu.diagram.line",
            Tool.RECT: "menu.diagram.rect",
            Tool.ELLIPSE: "menu.diagram.ellipse",
            Tool.TEXT: "menu.diagram.text",
            Tool.EQUATION: "menu.diagram.equation",
            Tool.AXES: "menu.diagram.axes",
        }
        for tool, key in diag_keys.items():
            if tool in self._diagram_tool_actions:
                self._diagram_tool_actions[tool].setText(tr(key).replace("&", "&&"))
        self.vector_menu.setTitle(tr("menu.diagram.vector").replace("&", "&&"))
        self.export_act.setText(tr("menu.diagram.export"))
        self.print_act.setText(tr("menu.diagram.print"))
        self.select_tool_act.setText(tr("menu.diagram.select"))

        self.right_pane_act.setText(tr("menu.view.toggle_right"))
        self.toolstrip_act.setText(tr("menu.view.toggle_toolstrip"))
        self.zoombar_act.setText(tr("menu.view.toggle_zoom"))
        self.grid_act.setText(tr("menu.view.grid"))
        self.zoom_in_act.setText(tr("menu.view.zoom_in"))
        self.zoom_out_act.setText(tr("menu.view.zoom_out"))
        self.zoom_fit_act.setText(tr("menu.view.zoom_fit"))
        self.zoom_reset_act.setText(tr("menu.view.zoom_reset"))

    def _refresh_problem_header(self) -> None:
        lang = i18n.language()
        # Badge hiển thị tiêu đề thân thiện (đã bản địa hóa); mã bài chỉ ở tooltip.
        self.code_badge.setText(self._problem.id)
        self.code_badge.setToolTip(
            f"{self._problem.get_title(lang)}  ({self._problem.id})"
        )
        self.title_label.setText(
            f"{self._problem.get_title(lang)}  "
            f"[{self._problem.get_topic(lang)} • {self._problem.get_difficulty(lang)}]"
        )
        self.statement_label.setText(self._problem.get_statement(lang))
        givens_str = "   |   ".join(g.as_text() for g in self._problem.get_givens(lang))
        self.givens_label.setText(
            tr(
                "statement.givens",
                givens=givens_str,
                target=self._problem.target,
                unit=self._problem.unit,
            )
        )

    def _update_mode_badge(self) -> None:
        if self.options.check_mode == CheckMode.INSTANT:
            self.mode_badge.setText(tr("topbar.mode.instant"))
            self.mode_badge.setObjectName("ModeBadgeInstant")
        else:
            self.mode_badge.setText(tr("topbar.mode.manual"))
            self.mode_badge.setObjectName("ModeBadgeManual")
        self.mode_badge.style().unpolish(self.mode_badge)
        self.mode_badge.style().polish(self.mode_badge)

    # ------------------------------------------------------------------
    # Luồng làm bài & 2 chế độ chấm
    # ------------------------------------------------------------------

    def _apply_subject_profile(self, profile: SubjectProfile) -> None:
        """Thích ứng UI tổng quát theo môn học (công cụ vẽ, ký hiệu nhanh, menu tra cứu)."""
        self._active_profile = profile
        # 1) Bật/ẩn công cụ vẽ theo môn trên thanh dọc bên trái
        for tool, act in self._tool_actions.items():
            act.setVisible(tool.value in profile.enabled_tools)
        # 1b) Đồng bộ ẩn/hiện công cụ trong menu "Sơ đồ" và submenu "Vectơ" theo môn
        for tool, act in getattr(self, "_diagram_tool_actions", {}).items():
            act.setVisible(tool.value in profile.enabled_tools)
        if hasattr(self, "vector_menu"):
            self.vector_menu.menuAction().setVisible("vector" in profile.enabled_tools)
        # 2) Cập nhật thanh ký hiệu nhanh & placeholder của khung Phương trình
        self.eq_panel.set_symbol_buttons(
            profile.symbol_buttons,
            placeholder_key=profile.equation_placeholder_key,
            variable_symbols=self._problem_variable_symbols(),
        )
        # 3) Cập nhật menu tra cứu chuyên ngành
        self.physics_menu.setTitle(tr(profile.menu_title_key).replace("&", "&&"))
        self.physics_menu.clear()
        self._physics_actions.clear()
        for sec_id, key in profile.catalog_sections:
            act = QAction(tr(key).replace("&", "&&"), self)
            act.triggered.connect(lambda _c=False, k=sec_id: self._show_catalog(k))
            self.physics_menu.addAction(act)
            self._physics_actions[sec_id] = act
        # 4) Nhãn môn học hiện tại trên thanh trên
        if hasattr(self, "subject_badge"):
            self.subject_badge.setText(tr(f"subject.{profile.subject_id}"))

    def _problem_variable_symbols(self) -> tuple[str, ...]:
        """Biến hợp lệ của bài hiện tại (givens + target) để ưu tiên trên thanh ký hiệu."""
        names = [g.name.strip() for g in self._problem.givens]
        names.append(self._problem.target.strip())
        result: list[str] = []
        for name in names:
            if (
                name
                and name not in result
                and re.match(r"^[A-Za-z][A-Za-z0-9_]*$", name)
            ):
                result.append(name)
        return tuple(result[:6])

    def _load_problem(self, problem_id: str, save_current: bool = True) -> None:
        # Lưu bản vẽ của bài đang mở trước khi chuyển bài (bỏ qua nếu cùng bài).
        if (
            save_current
            and self.workspace_repo is not None
            and self._problem.id != problem_id
        ):
            self._save_workspace(self._problem.id)
        self._problem = self.tutor.open_problem(problem_id)
        # Chỉ đồng bộ bộ lọc khi đang lọc theo một môn cụ thể; giữ nguyên nếu đang chọn "Tất cả môn".
        if self._subject_filter:
            self._subject_filter = self._problem.subject
        self._rebuild_subject_menu()
        self._rebuild_problem_menu()
        lang = i18n.language()
        self._elapsed = 0
        self._last_exhausted_hint_key: str | None = None
        self.timer_label.setText("00:00")

        self._apply_subject_profile(get_subject_profile(self._problem.subject))
        self._refresh_problem_header()

        restored_state = (
            self.workspace_repo.load_state(self._problem.id)
            if self.workspace_repo is not None
            else None
        )
        if restored_state and restored_state.items:
            self.canvas.restore_state(restored_state.items)
        else:
            self.canvas.clear_all()
        self.var_panel.load_givens(
            self._problem.get_givens(lang), self._problem.target, self._problem.unit
        )
        if restored_state and restored_state.variables:
            self.var_panel.restore_user_variables(restored_state.variables)
        if restored_state and restored_state.hint_levels:
            restore_hints_fn = getattr(self.tutor, "restore_hint_levels", None)
            if callable(restore_hints_fn):
                restore_hints_fn(restored_state.hint_levels)
        self._refresh_vector_table()
        has_vectors = self._problem.needs_vectors()
        self.canvas.set_empty_hint_key(
            "canvas.empty_hint" if has_vectors else "canvas.empty_hint_generic"
        )
        if restored_state and restored_state.equations:
            self.eq_panel.set_equations(restored_state.equations, min_lines=2)
        else:
            self.eq_panel.reset_lines(2)
        self.tutor_panel.reset(
            self._problem.target, self._problem.unit, self._problem.get_intro(lang)
        )
        if restored_state and restored_state.answer_text:
            self.tutor_panel.set_answer_text(restored_state.answer_text)
        self._task_states = (
            dict(restored_state.task_states) if restored_state else {}
        )
        stages = self._problem.effective_stages(lang)
        if restored_state and restored_state.stage_id:
            self._current_stage_id = restored_state.stage_id
        else:
            self._current_stage_id = stages[0].stage_id if stages else ""
        self._refresh_stage_bar()
        # Hỏi mức độ hiểu đề ban đầu (Socratic Onboarding) qua IConversationalTutor
        if isinstance(self.tutor, IConversationalTutor):
            onboard = self.tutor.onboarding_prompt()
            self.tutor_panel.set_quick_prompts(onboard.quick_prompts)

        self._select_tool(Tool.SELECT)

    def _on_question_asked(self, question: str) -> None:
        if not isinstance(self.tutor, IConversationalTutor):
            return
        self.tutor_panel.say_student(question)
        resp = self.tutor.ask_question(question, self._snapshot())
        kind = "warning" if resp.spoiler_blocked else "hint"
        self.tutor_panel.say(FeedbackMessage(resp.text, kind))
        self.tutor_panel.set_quick_prompts(resp.quick_prompts)

    def _reset_current(self) -> None:
        if self.workspace_repo is not None:
            try:
                self.workspace_repo.delete(self._problem.id)
            except Exception:
                pass
        self._load_problem(self._problem.id, save_current=False)

    def _save_workspace(self, problem_id: str) -> None:
        """Lưu đầy đủ trạng thái workspace v2.0 (xóa tệp nếu hoàn toàn trống)."""
        if self.workspace_repo is None:
            return
        try:
            hint_levels_fn = getattr(self.tutor, "hint_levels", None)
            saved_hints = hint_levels_fn() if callable(hint_levels_fn) else {}
            state = WorkspaceState(
                items=self.canvas.serialize_state(),
                equations=[e.raw_text for e in self.eq_panel.equations()],
                variables=self.var_panel.user_variables_state(),
                answer_text=self.tutor_panel.answer_text(),
                stage_id=self._current_stage_id,
                task_states=dict(self._task_states),
                hint_levels=dict(saved_hints),
            )
            if state.has_content():
                self.workspace_repo.save_state(problem_id, state)
            else:
                self.workspace_repo.delete(problem_id)
        except Exception:
            pass

    def _refresh_stage_bar(self) -> None:
        """Cập nhật thanh tiến trình các stage của bài hiện tại (text + ký hiệu)."""
        if not hasattr(self, "stage_bar"):
            return
        for lbl in self._stage_labels:
            self._stage_layout.removeWidget(lbl)
            lbl.setParent(None)
            lbl.deleteLater()
        self._stage_labels.clear()

        lang = i18n.language()
        stages = self._problem.effective_stages(lang)
        self.stage_bar.setVisible(bool(stages))
        if not stages:
            return
        self._stage_caption.setText(tr("stage.label"))
        for idx, stage in enumerate(stages):
            state = self._task_states.get(stage.stage_id, TaskStatus.NOT_STARTED.value)
            if state == TaskStatus.COMPLETED.value:
                marker = "[x]"
                style = f"color: {theme.CORRECT}; font-weight: 600;"
            elif stage.stage_id == self._current_stage_id or state == TaskStatus.IN_PROGRESS.value:
                marker = "[>]"
                style = f"color: {theme.ACCENT}; font-weight: 600;"
            else:
                marker = "[ ]"
                style = f"color: {theme.MUTED};"
            prefix = " -> " if idx > 0 else ""
            lbl = QLabel(f"{prefix}{marker} {stage.title}")
            lbl.setStyleSheet(style)
            status_key = f"stage.status.{state}" if state in (
                TaskStatus.COMPLETED.value,
                TaskStatus.IN_PROGRESS.value,
                TaskStatus.NOT_STARTED.value,
            ) else "stage.status.not_started"
            lbl.setToolTip(tr(status_key))
            self._stage_layout.insertWidget(self._stage_layout.count() - 1, lbl)
            self._stage_labels.append(lbl)

    def _update_stage_states_from_response(self, resp: TutorResponse) -> None:
        stages = self._problem.effective_stages(i18n.language())
        if not stages:
            return
        if resp.solved:
            for st in stages:
                self._task_states[st.stage_id] = TaskStatus.COMPLETED.value
            self._current_stage_id = stages[-1].stage_id
        elif resp.failed_step:
            stage_map = {"vectors": "represent", "equation": "solve", "answer": "verify"}
            failed_stage = stage_map.get(resp.failed_step, resp.failed_step)
            reached_failed = False
            for st in stages:
                if st.stage_id == failed_stage:
                    self._task_states[st.stage_id] = TaskStatus.IN_PROGRESS.value
                    self._current_stage_id = st.stage_id
                    reached_failed = True
                elif not reached_failed:
                    self._task_states[st.stage_id] = TaskStatus.COMPLETED.value
                else:
                    self._task_states.setdefault(st.stage_id, TaskStatus.NOT_STARTED.value)
        self._refresh_stage_bar()

    def _snapshot(self) -> WorkspaceSnapshot:
        all_eqs = self.eq_panel.equations() + self.canvas.canvas_equations()
        return WorkspaceSnapshot(
            vectors=self.canvas.vectors(),
            axes=self.canvas.axes_entries(),
            variables=self.var_panel.variables(),
            equations=all_eqs,
            answer_text=self.tutor_panel.answer_text(),
            answer_unit=self._problem.unit,
        )

    def _on_entry_committed(self, entry) -> None:
        if self.options.check_mode == CheckMode.INSTANT:
            resp = self.tutor.evaluate_entry(entry, self._snapshot())
            self._apply_response(resp)
        else:
            self.status_hint.setText(tr("status.recorded_manual"))
        self._refresh_vector_table()

    def _refresh_vector_table(self) -> None:
        """Cập nhật bảng Vectơ (Hướng/X-Comp/Y-Comp) theo các vectơ đang vẽ trên Canvas."""
        self.var_panel.set_vectors(self.canvas.vectors())
        self._update_progress()

    def _update_progress(self) -> None:
        """Cập nhật thanh tiến độ: phương trình đã kiểm tra · vectơ đã vẽ."""
        try:
            rows = getattr(self.eq_panel, "_rows", [])
            total_eq = len(rows)
            graph_fn = getattr(self.tutor, "solution_graph", None)
            if callable(graph_fn):
                graph = graph_fn()
                if graph is not None:
                    total_eq = len(getattr(graph, "equations", []) or []) or total_eq
            checked = sum(
                1
                for row in rows
                if row.status_btn.property("state") in ("correct", "incorrect")
            )
            drawn = len(self.canvas.vectors())
            specs = getattr(self._problem, "vector_specs", []) or []
            total_vec = sum(1 for s in specs if not getattr(s, "optional", False))
            if total_vec > 0:
                text = tr(
                    "status.progress",
                    eq=checked,
                    eq_total=total_eq,
                    vec=drawn,
                    vec_total=total_vec,
                )
            else:
                text = tr("status.progress_eq", eq=checked, eq_total=total_eq)
            self.progress_label.setText(text)
            self.progress_label.setVisible(bool(total_eq or total_vec))
        except Exception:
            self.progress_label.setVisible(False)

    def _check_equation(self, entry) -> None:
        """Chấm riêng một công thức (nút ✓ trên từng dòng) — parity với nút 'x=?' của Andes gốc."""
        if entry is None or not str(getattr(entry, "raw_text", "")).strip():
            return
        self._set_busy(True)
        try:
            resp = self.tutor.evaluate_entry(entry, self._snapshot())
            self._apply_response(resp)
        finally:
            self._set_busy(False)

    def _set_busy(self, busy: bool) -> None:
        """Khóa tạm nút + đổi con trỏ khi xử lý để tránh thao tác lặp/lỗi."""
        self.setCursor(Qt.CursorShape.WaitCursor if busy else Qt.CursorShape.ArrowCursor)
        for widget in (
            getattr(self.tutor_panel, "check_button", None),
            getattr(self.tutor_panel, "hint_button", None),
        ):
            if widget is not None:
                widget.setEnabled(not busy)

    def _check_all(self) -> None:
        self._last_exhausted_hint_key = None
        self._set_busy(True)
        try:
            resp = self.tutor.check_workspace(self._snapshot())
            self._apply_response(resp)
            if resp.duplicate_submission:
                notice_key = (
                    "tutor.check_unchanged_solved"
                    if resp.solved
                    else "tutor.check_unchanged"
                )
                self.status_hint.setText(tr(notice_key))
                return
            lang = i18n.language()
            self.history_repo.add_record(
                problem_id=self._problem.id,
                problem_title=self._problem.get_title(lang),
                topic=self._problem.get_topic(lang),
                elapsed_sec=self._elapsed,
                score_percent=resp.score_percent,
                solved=resp.solved,
                hints_used=self.tutor.hints_used(),
                attempts=self.tutor.attempts_count(),
            )
        finally:
            self._set_busy(False)

    def _apply_response(self, resp: TutorResponse) -> None:
        self.canvas.apply_updates(resp.entry_updates)
        self.eq_panel.apply_updates(resp.entry_updates)
        self.tutor_panel.set_score(resp.score_percent)
        if resp.solved:
            self.tutor_panel.set_check_state("correct")
        elif resp.failed_step or resp.buggy_key:
            self.tutor_panel.set_check_state("incorrect")
        else:
            self.tutor_panel.set_check_state("")
        self.tutor_panel.set_skills(resp.skills)
        principle_fn = getattr(self.tutor, "principle_mastery", None)
        if callable(principle_fn):
            principle_mastery = principle_fn()
            if principle_mastery:
                self.tutor_panel.set_principle_skills(principle_mastery)
        for msg in resp.messages:
            self.tutor_panel.say(msg)
        if resp.solved:
            self.status_hint.setText(tr("status.solved"))
        self._update_stage_states_from_response(resp)
        self._refresh_vector_table()

    def _request_hint(self) -> None:
        self._set_busy(True)
        try:
            hint = self.tutor.request_hint(self._snapshot())
            if hint.exhausted:
                self.status_hint.setText(hint.text)
                exhaust_token = hint.step_key or "__done__"
                if self._last_exhausted_hint_key != exhaust_token:
                    self._last_exhausted_hint_key = exhaust_token
                    self.tutor_panel.say(FeedbackMessage(hint.text, "info"))
                return
            self._last_exhausted_hint_key = None
            self.tutor_panel.say(FeedbackMessage(hint.text, "hint"))
            self.tutor_panel.set_skills(self.tutor.current_skills())
            principle_fn = getattr(self.tutor, "principle_mastery", None)
            if callable(principle_fn):
                principle_mastery = principle_fn()
                if principle_mastery:
                    self.tutor_panel.set_principle_skills(principle_mastery)
        finally:
            self._set_busy(False)

    # ------------------------------------------------------------------
    # Chỉnh sửa thuộc tính đối tượng (Vector / Axes)
    # ------------------------------------------------------------------

    def _edit_vector(self, item: VectorItem) -> None:
        old_state = item.snapshot_state()
        dlg = VectorPropertiesDialog(
            label=item.label(),
            quantity_kind=item.quantity_kind,
            body=item.body,
            angle_deg=item.math_angle_deg(),
            length=item.length(),
            z_axis=item.z_axis,
            z_dir=item.z_dir,
            parent=self,
        )
        if dlg.exec() == QDialog.DialogCode.Accepted:
            vals = dlg.values()
            item.quantity_kind = vals["quantity_kind"]
            item.body = vals["body"]
            item.z_axis = vals["z_axis"]
            item.z_dir = vals["z_dir"]
            item.set_label(vals["label"])
            item.set_angle_and_length(vals["angle_deg"], vals["length"])
            new_state = item.snapshot_state()
            if new_state != old_state:
                self.canvas.undo_stack.push(
                    ModifyItemStateCommand(
                        item,
                        old_state,
                        new_state,
                        description="Edit vector",
                        on_applied=lambda it=item: self._on_entry_committed(it.to_entry()),
                    )
                )
                return
        self._on_entry_committed(item.to_entry())

    def _edit_axes(self, item: AxesItem) -> None:
        old_state = item.snapshot_state()
        dlg = AxesPropertiesDialog(
            item.angle_deg, item.x_label, item.y_label, parent=self
        )
        if dlg.exec() == QDialog.DialogCode.Accepted:
            ang, xl, yl = dlg.values()
            item.set_properties(ang, xl, yl)
            new_state = item.snapshot_state()
            if new_state != old_state:
                self.canvas.undo_stack.push(
                    ModifyItemStateCommand(
                        item,
                        old_state,
                        new_state,
                        description="Edit axes",
                        on_applied=lambda it=item: self._on_entry_committed(it.to_entry()),
                    )
                )

    # ------------------------------------------------------------------
    # Cài đặt hệ thống & Hộp thoại
    # ------------------------------------------------------------------

    def _select_tool(self, tool: Tool) -> None:
        self.canvas.set_tool(tool)
        if tool in self._tool_actions:
            self._tool_actions[tool].setChecked(True)
        self.status_hint.setText(
            tr("status.tool_selected", tool=tr(f"tool.name.{tool.value}"))
        )

    def _select_vector_preset(self, lbl: str, kind: str) -> None:
        """Chọn nhanh loại vectơ (Lực/Vận tốc/...) rồi kích hoạt công cụ vẽ vectơ."""
        self.canvas.set_vector_preset(lbl, kind)
        self._select_tool(Tool.VECTOR)
        self.status_hint.setText(tr("status.vector_preset", qty=tr(f"qty.{kind}")))

    def _on_grid_btn_toggled(self, checked: bool) -> None:
        self.options.show_grid = checked
        self.scene.update()
        if hasattr(self, "grid_act"):
            self.grid_act.blockSignals(True)
            self.grid_act.setChecked(checked)
            self.grid_act.blockSignals(False)

    def _sync_grid_button(self, checked: bool) -> None:
        self.grid_btn.blockSignals(True)
        self.grid_btn.setChecked(checked)
        self.grid_btn.blockSignals(False)
        if hasattr(self, "grid_act"):
            self.grid_act.blockSignals(True)
            self.grid_act.setChecked(checked)
            self.grid_act.blockSignals(False)

    def _update_delete_btn_state(self) -> None:
        self.delete_btn.setEnabled(bool(self.scene.selectedItems()))

    def _update_edit_actions_state(self) -> None:
        selected = self.scene.selectedItems()
        has_items = bool(self.scene.items())
        self.delete_act.setEnabled(bool(selected))
        self.duplicate_act.setEnabled(
            any(isinstance(it, VectorItem) for it in selected)
        )
        self.select_all_act.setEnabled(has_items)
        self.clear_canvas_act.setEnabled(has_items)

    def _on_cursor_moved(self, x: float, y: float, extra: str) -> None:
        relevant = getattr(self.canvas, "coords_relevant", None)
        if callable(relevant) and not relevant():
            self.coord_label.setText("")
            return
        coord = tr("status.coord", x=f"{x:.0f}", y=f"{-y:.0f}")
        txt = f"{extra}   |   {coord}" if extra else coord
        self.coord_label.setText(txt)

    def _open_options(self) -> None:
        dlg = OptionsDialog(self.options, parent=self)
        if dlg.exec() != QDialog.DialogCode.Accepted:
            return
        new_opt = dlg.result_options()
        self.options.language = new_opt.language
        self.options.check_mode = new_opt.check_mode
        self.options.auto_open_vector_dialog = new_opt.auto_open_vector_dialog
        self.options.angle_snap = new_opt.angle_snap
        self.options.show_grid = new_opt.show_grid
        self.options.show_timer = new_opt.show_timer
        self.options.font_size = new_opt.font_size
        self.options.color_correct = new_opt.color_correct
        self.options.color_incorrect = new_opt.color_incorrect

        i18n.set_language(self.options.language)
        self.settings_repo.save(self.options)
        self._apply_options()

    def _apply_options(self) -> None:
        i18n.set_language(self.options.language)
        apply_qt_builtin_language(self.options.language)
        qss = theme.build_qss(self.options.font_size)
        app = QApplication.instance()
        if app is not None:
            app.setStyleSheet(qss)
        self.setStyleSheet(qss)
        self._sync_grid_button(self.options.show_grid)
        self.scene.update()
        self.timer_label.setVisible(self.options.show_timer)
        self.timer_caption.setVisible(self.options.show_timer)
        if self.options.show_timer:
            if not self._timer.isActive():
                self._timer.start()
        else:
            self._timer.stop()
        self.retranslate_ui()

    def _open_problem_browser(self) -> None:
        summaries = self.tutor.list_problems()
        if self._subject_filter:
            summaries = [s for s in summaries if getattr(s, "subject", "") == self._subject_filter]
        dlg = ProblemBrowserDialog(
            summaries=summaries,
            solved_ids=self.history_repo.solved_problem_ids(),
            current_id=self._problem.id,
            parent=self,
        )
        if dlg.exec() == QDialog.DialogCode.Accepted:
            pid = dlg.selected_problem_id()
            if pid:
                self._load_problem(pid)

    def _open_author_dialog(self) -> None:
        dlg = ProblemAuthorDialog(self.problem_repo, parent=self)
        if dlg.exec() == QDialog.DialogCode.Accepted and dlg.saved_problem_id:
            self.tutor.reload_problems()
            self._rebuild_problem_menu()
            self._load_problem(dlg.saved_problem_id)

    def _open_history_dialog(self) -> None:
        dlg = HistoryDialog(
            records=self.history_repo.list_records(),
            topic_avgs=self.history_repo.topic_averages(),
            problem_repo=self.problem_repo,
            parent=self,
        )
        dlg.exec()

    def _open_kb_trace(self) -> None:
        inspectable = (
            self.tutor if isinstance(self.tutor, IInspectableTutor) else None
        )
        ExpertTraceDialog(
            problem=self._problem,
            tutor=inspectable,
            parent=self,
        ).exec()

    def _show_catalog(self, section: str) -> None:
        title, headers, rows = rows_for(section, lang=self.options.language)
        CatalogDialog(title, headers, rows, parent=self).exec()

    def _show_docs(self) -> None:
        HelpViewerDialog(parent=self).exec()

    def _show_about(self) -> None:
        QMessageBox.about(self, tr("dlg.about.title"), tr("dlg.about.body"))

    def _show_quick_tour(self) -> None:
        QuickTourDialog(parent=self).exec()

    def _diagram_render_rect(self) -> QRectF:
        """Vùng bao của sơ đồ (có đệm) hoặc toàn scene nếu trống — dùng cho xuất ảnh/in."""
        rect = self.scene.itemsBoundingRect()
        if rect.isEmpty():
            rect = self.scene.sceneRect()
        return rect.adjusted(-30, -30, 30, 30)

    def _export_diagram(self) -> None:
        """Xuất bảng vẽ FBD ra ảnh PNG (nền trắng, ẩn chốt chọn khi kết xuất)."""
        path, _selected_filter = QFileDialog.getSaveFileName(
            self,
            tr("dlg.export.title"),
            "diagram.png",
            tr("dlg.export.filter"),
        )
        if not path:
            return
        rect = self._diagram_render_rect()
        width = max(1, int(round(rect.width())))
        height = max(1, int(round(rect.height())))
        image = QImage(width, height, QImage.Format.Format_ARGB32)
        image.fill(QColor("#FFFFFF"))
        selected = list(self.scene.selectedItems())
        self.scene.clearSelection()
        try:
            painter = QPainter(image)
            painter.setRenderHint(QPainter.RenderHint.Antialiasing)
            self.scene.render(painter, QRectF(0, 0, width, height), rect)
            painter.end()
        finally:
            for item in selected:
                item.setSelected(True)
        if image.save(path):
            self.status_hint.setText(tr("dlg.export.saved", path=Path(path).name))
        else:
            QMessageBox.warning(self, tr("dlg.export.title"), tr("dlg.export.error"))

    def _print_diagram(self) -> None:
        """In bảng vẽ FBD qua QtPrintSupport (bỏ qua an toàn nếu môi trường không hỗ trợ)."""
        try:
            from PyQt6.QtPrintSupport import QPrintDialog, QPrinter
        except Exception:
            QMessageBox.warning(self, tr("dlg.print.title"), tr("dlg.print.error"))
            return
        rect = self._diagram_render_rect()
        printer = QPrinter(QPrinter.PrinterMode.HighResolution)
        dialog = QPrintDialog(printer, self)
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return
        painter = QPainter(printer)
        try:
            painter.setRenderHint(QPainter.RenderHint.Antialiasing)
            target = QRectF(painter.viewport())
            self.scene.render(painter, target, rect, Qt.AspectRatioMode.KeepAspectRatio)
        finally:
            painter.end()

    def _tick(self) -> None:
        self._elapsed += 1
        m, s = divmod(self._elapsed, 60)
        self.timer_label.setText(f"{m:02d}:{s:02d}")

    def closeEvent(self, event) -> None:
        """Lưu trạng thái UI (kích thước cửa sổ, bài đang mở, môn đang lọc) khi thoát."""
        if self._persist_state:
            try:
                self._save_workspace(self._problem.id)
            except Exception:
                pass
            try:
                self.options.window_geometry = bytes(self.saveGeometry().toBase64()).decode("ascii")
                self.options.right_splitter_state = bytes(
                    self.right_splitter.saveState().toBase64()
                ).decode("ascii")
                self.options.last_problem_id = self._problem.id
                self.options.subject_filter = self._subject_filter or ""
                self.settings_repo.save(self.options)
            except Exception:
                pass
        super().closeEvent(event)

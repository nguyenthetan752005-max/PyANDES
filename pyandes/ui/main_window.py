# -*- coding: utf-8 -*-
"""Cửa sổ chính PyAndes Workbench — chuẩn Andes gốc + nút bánh răng Cài đặt + i18n Anh/Việt."""
from __future__ import annotations

from typing import Dict

from PyQt6.QtCore import QSize, Qt, QTimer
from PyQt6.QtGui import QAction, QActionGroup, QKeySequence
from PyQt6.QtWidgets import (
    QCheckBox,
    QDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QSplitter,
    QStatusBar,
    QToolBar,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

from ..core.catalog import rows_for
from ..core.i18n import i18n, tr
from ..core.protocol import FeedbackMessage, ITutorService, TutorResponse
from ..core.schemas import CheckMode, ProblemData, WorkspaceSnapshot
from ..storage.history_repo import HistoryRepository
from ..storage.problem_repo import ProblemRepository
from ..storage.settings_repo import SettingsRepository
from . import theme
from .canvas import AxesItem, CanvasScene, CanvasView, Tool, VectorItem
from .dialogs import (
    AxesPropertiesDialog,
    CatalogDialog,
    HistoryDialog,
    OptionsDialog,
    ProblemAuthorDialog,
    ProblemBrowserDialog,
    VectorPropertiesDialog,
)
from .icons import make_tool_icon
from .options import AppOptions
from .panels import EquationPanel, TutorPanel, VariablePanel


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
        self.settings_repo = settings_repo or SettingsRepository()
        self.options = options or self.settings_repo.load()
        i18n.set_language(self.options.language)

        self._problem: ProblemData = self.tutor.current_problem()
        self._elapsed = 0
        self._tool_actions: Dict[Tool, QAction] = {}
        self._problem_menu_actions: Dict[str, QAction] = {}
        self._zoom_actions: Dict[str, QAction] = {}

        self.resize(1340, 840)

        self._build_ui()
        self._build_menus()
        self._build_left_toolstrip()
        self._build_status()
        self._connect_signals()

        self._timer = QTimer(self)
        self._timer.setInterval(1000)
        self._timer.timeout.connect(self._tick)

        self._apply_options()
        self._load_problem(self._problem.id)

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

        self.code_badge = QLabel("fma")
        self.code_badge.setObjectName("ProblemCodeBadge")
        top_layout.addWidget(self.code_badge)

        self.z_axis_check = QCheckBox()
        self.z_axis_check.setChecked(self.options.z_axis_vector)
        self.z_axis_check.toggled.connect(self._on_z_axis_toggled)
        top_layout.addWidget(self.z_axis_check)

        self.mode_badge = QLabel("")
        top_layout.addWidget(self.mode_badge)

        top_layout.addStretch(1)

        self.timer_label = QLabel("00:00")
        self.timer_label.setObjectName("Muted")
        top_layout.addWidget(self.timer_label)

        self.browse_btn = QPushButton()
        self.browse_btn.clicked.connect(self._open_problem_browser)
        self.author_btn = QPushButton()
        self.author_btn.clicked.connect(self._open_author_dialog)
        self.history_btn = QPushButton()
        self.history_btn.clicked.connect(self._open_history_dialog)
        self.submit_btn = QPushButton()
        self.submit_btn.setObjectName("SubmitButton")
        self.submit_btn.clicked.connect(self._check_all)

        # Nút Cài đặt hệ thống có logo bánh răng nổi bật ở góc phải
        self.settings_btn = QToolButton()
        self.settings_btn.setObjectName("SettingsGearButton")
        self.settings_btn.setIcon(make_tool_icon("settings"))
        self.settings_btn.setIconSize(QSize(18, 18))
        self.settings_btn.setFixedSize(32, 30)
        self.settings_btn.setStyleSheet(
            "QToolButton#SettingsGearButton {"
            "  background: qlineargradient(x1:0,y1:0,x2:0,y2:1, stop:0 #FFFFFF, stop:1 #E3E7EE);"
            "  border: 1px solid #8FA2B8; border-radius: 4px; padding: 3px;"
            "}"
            "QToolButton#SettingsGearButton:hover {"
            "  background: #DCE8F7; border-color: #1D5FB8;"
            "}"
        )
        self.settings_btn.clicked.connect(self._open_options)

        top_layout.addWidget(self.browse_btn)
        top_layout.addWidget(self.author_btn)
        top_layout.addWidget(self.history_btn)
        top_layout.addWidget(self.submit_btn)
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

        self.scene = CanvasScene(self.options)
        self.canvas = CanvasView(self.scene, self.options)
        left_layout.addWidget(self.canvas, 1)

        # Khung phải: Biến + Phương trình + Gia sư
        self.var_panel = VariablePanel(self.options)
        self.eq_panel = EquationPanel(self.options)
        self.tutor_panel = TutorPanel(self.options)

        right_splitter = QSplitter(Qt.Orientation.Vertical)
        right_splitter.addWidget(self.var_panel)
        right_splitter.addWidget(self.eq_panel)
        right_splitter.addWidget(self.tutor_panel)
        right_splitter.setSizes([170, 210, 360])
        right_splitter.setChildrenCollapsible(False)

        main_splitter = QSplitter(Qt.Orientation.Horizontal)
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
        self.problem_menu = bar.addMenu("")
        self.edit_menu = bar.addMenu("")
        self.physics_menu = bar.addMenu("")
        self.help_menu = bar.addMenu("")

        self.del_act = QAction("", self)
        self.del_act.setShortcut(QKeySequence.StandardKey.Delete)
        self.del_act.triggered.connect(self.canvas.delete_selected)
        self.edit_menu.addAction(self.del_act)
        self.edit_menu.addSeparator()

        self.settings_act = QAction(make_tool_icon("settings"), "", self)
        self.settings_act.setShortcut("Ctrl+,")
        self.settings_act.triggered.connect(self._open_options)
        self.edit_menu.addAction(self.settings_act)

        self._physics_actions: Dict[str, QAction] = {}
        for key in ("Principles", "Quantities", "Units", "Constants"):
            act = QAction("", self)
            act.triggered.connect(lambda _c=False, k=key: self._show_catalog(k))
            self.physics_menu.addAction(act)
            self._physics_actions[key] = act

        self.hint_act = QAction("", self)
        self.hint_act.setShortcut("F1")
        self.hint_act.triggered.connect(self._request_hint)
        self.help_menu.addAction(self.hint_act)

        self.about_act = QAction("", self)
        self.about_act.triggered.connect(self._show_about)
        self.help_menu.addAction(self.about_act)

        self._rebuild_problem_menu()

    def _rebuild_problem_menu(self) -> None:
        self.problem_menu.clear()
        self._problem_menu_actions.clear()
        group = QActionGroup(self)
        group.setExclusive(True)

        for summary in self.tutor.list_problems():
            act = QAction(f"{summary.title} ({summary.id})", self)
            act.setCheckable(True)
            act.triggered.connect(
                lambda _c=False, pid=summary.id: self._load_problem(pid)
            )
            group.addAction(act)
            self.problem_menu.addAction(act)
            self._problem_menu_actions[summary.id] = act

        if self._problem.id in self._problem_menu_actions:
            self._problem_menu_actions[self._problem.id].setChecked(True)

        self.problem_menu.addSeparator()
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

    def _build_left_toolstrip(self) -> None:
        strip = QToolBar("Tools")
        strip.setObjectName("AndesToolStrip")
        strip.setMovable(False)
        strip.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonIconOnly)
        self.addToolBar(Qt.ToolBarArea.LeftToolBarArea, strip)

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

        z_in = QAction(make_tool_icon("zoom_in"), "", self)
        z_in.triggered.connect(self.canvas.zoom_in)
        strip.addAction(z_in)
        self._zoom_actions["in"] = z_in

        z_100 = QAction(make_tool_icon("zoom_reset"), "", self)
        z_100.triggered.connect(self.canvas.zoom_reset)
        strip.addAction(z_100)
        self._zoom_actions["reset"] = z_100

        z_out = QAction(make_tool_icon("zoom_out"), "", self)
        z_out.triggered.connect(self.canvas.zoom_out)
        strip.addAction(z_out)
        self._zoom_actions["out"] = z_out

    def _build_status(self) -> None:
        bar = QStatusBar()
        self.status_hint = QLabel("")
        self.coord_label = QLabel("x=0, y=0")
        self.coord_label.setObjectName("Muted")
        bar.addWidget(self.status_hint, 1)
        bar.addPermanentWidget(self.coord_label)
        self.setStatusBar(bar)

    def _connect_signals(self) -> None:
        self.canvas.entry_committed.connect(self._on_entry_committed)
        self.canvas.cursor_moved.connect(self._on_cursor_moved)
        self.canvas.vector_edit_requested.connect(self._edit_vector)
        self.canvas.axes_edit_requested.connect(self._edit_axes)

        self.var_panel.variable_committed.connect(self._on_entry_committed)
        self.eq_panel.equation_committed.connect(self._on_entry_committed)

        self.tutor_panel.check_requested.connect(self._check_all)
        self.tutor_panel.hint_requested.connect(self._request_hint)

    # ------------------------------------------------------------------
    # Hot-switch Đa ngôn ngữ toàn hệ thống (`retranslate_ui`)
    # ------------------------------------------------------------------

    def retranslate_ui(self) -> None:
        self.setWindowTitle(tr("app.title"))

        # Menus
        self.problem_menu.setTitle(tr("menu.problem"))
        self.edit_menu.setTitle(tr("menu.edit"))
        self.physics_menu.setTitle(tr("menu.physics"))
        self.help_menu.setTitle(tr("menu.help"))
        self.del_act.setText(tr("menu.delete_selected"))
        self.settings_act.setText(tr("menu.settings"))
        self._physics_actions["Principles"].setText(tr("menu.physics.principles"))
        self._physics_actions["Quantities"].setText(tr("menu.physics.quantities"))
        self._physics_actions["Units"].setText(tr("menu.physics.units"))
        self._physics_actions["Constants"].setText(tr("menu.physics.constants"))
        self.hint_act.setText(tr("menu.help.hint"))
        self.about_act.setText(tr("menu.help.about"))
        self._rebuild_problem_menu()

        # Top bar
        self.z_axis_check.setText(tr("topbar.z_axis"))
        self.browse_btn.setText(tr("topbar.library"))
        self.author_btn.setText(tr("topbar.author"))
        self.history_btn.setText(tr("topbar.history"))
        self.submit_btn.setText(tr("topbar.check"))
        self.settings_btn.setToolTip(tr("topbar.settings_tip"))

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
        self._zoom_actions["in"].setToolTip(tr("tool.zoom_in"))
        self._zoom_actions["reset"].setToolTip(tr("tool.zoom_reset"))
        self._zoom_actions["out"].setToolTip(tr("tool.zoom_out"))

        # Mode badge + Statement givens line
        self._update_mode_badge()
        self._refresh_statement_givens()

        # Right panels
        self.var_panel.retranslate_ui()
        self.eq_panel.retranslate_ui()
        self.tutor_panel.retranslate_ui()
        self.status_hint.setText(tr("status.ready"))

    def _refresh_statement_givens(self) -> None:
        givens_str = "   |   ".join(g.as_text() for g in self._problem.givens)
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

    def _load_problem(self, problem_id: str) -> None:
        self._problem = self.tutor.open_problem(problem_id)
        self._elapsed = 0
        self.timer_label.setText("00:00")

        self.code_badge.setText(self._problem.id)
        self.title_label.setText(
            f"{self._problem.title}  [{self._problem.topic} • {self._problem.difficulty}]"
        )
        self.statement_label.setText(self._problem.statement)
        self._refresh_statement_givens()

        self.canvas.clear_all()
        self.var_panel.load_givens(
            self._problem.givens, self._problem.target, self._problem.unit
        )
        self.eq_panel.reset_lines(4)
        self.tutor_panel.reset(
            self._problem.target, self._problem.unit, self._problem.intro
        )

        if self._problem.id in self._problem_menu_actions:
            self._problem_menu_actions[self._problem.id].setChecked(True)
        self._select_tool(Tool.SELECT)

    def _reset_current(self) -> None:
        self._load_problem(self._problem.id)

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

    def _check_all(self) -> None:
        resp = self.tutor.check_workspace(self._snapshot())
        self._apply_response(resp)
        self.history_repo.add_record(
            problem_id=self._problem.id,
            problem_title=self._problem.title,
            topic=self._problem.topic,
            elapsed_sec=self._elapsed,
            score_percent=resp.score_percent,
            solved=resp.solved,
            hints_used=self.tutor.hints_used(),
            attempts=self.tutor.attempts_count(),
        )

    def _apply_response(self, resp: TutorResponse) -> None:
        self.canvas.apply_updates(resp.entry_updates)
        self.eq_panel.apply_updates(resp.entry_updates)
        self.tutor_panel.set_score(resp.score_percent)
        self.tutor_panel.set_skills(resp.skills)
        for msg in resp.messages:
            self.tutor_panel.say(msg)
        if resp.solved:
            self.status_hint.setText(tr("status.solved"))

    def _request_hint(self) -> None:
        hint = self.tutor.request_hint(self._snapshot())
        self.tutor_panel.say(FeedbackMessage(hint.text, "hint"))
        self.tutor_panel.set_skills(self.tutor.current_skills())

    # ------------------------------------------------------------------
    # Chỉnh sửa thuộc tính đối tượng (Vector / Axes)
    # ------------------------------------------------------------------

    def _edit_vector(self, item: VectorItem) -> None:
        dlg = VectorPropertiesDialog(
            label=item.label(),
            quantity_kind=item.quantity_kind,
            body=item.body,
            angle_deg=item.math_angle_deg(),
            length=item.length(),
            z_axis=item.z_axis,
            parent=self,
        )
        if dlg.exec() == QDialog.DialogCode.Accepted:
            vals = dlg.values()
            item.quantity_kind = vals["quantity_kind"]
            item.body = vals["body"]
            item.z_axis = vals["z_axis"]
            item.set_label(vals["label"])
            item.set_angle_and_length(vals["angle_deg"], vals["length"])
        self._on_entry_committed(item.to_entry())

    def _edit_axes(self, item: AxesItem) -> None:
        dlg = AxesPropertiesDialog(
            item.angle_deg, item.x_label, item.y_label, parent=self
        )
        if dlg.exec() == QDialog.DialogCode.Accepted:
            ang, xl, yl = dlg.values()
            item.set_properties(ang, xl, yl)
            self._on_entry_committed(item.to_entry())

    # ------------------------------------------------------------------
    # Cài đặt hệ thống & Hộp thoại
    # ------------------------------------------------------------------

    def _select_tool(self, tool: Tool) -> None:
        self.canvas.set_tool(tool)
        if tool in self._tool_actions:
            self._tool_actions[tool].setChecked(True)
        self.status_hint.setText(tr("status.tool_selected", tool=tool.value))

    def _on_z_axis_toggled(self, checked: bool) -> None:
        self.options.z_axis_vector = checked

    def _on_cursor_moved(self, x: float, y: float, extra: str) -> None:
        txt = f"x={x:.0f}, y={-y:.0f}"
        if extra:
            txt = f"{extra}   |   {txt}"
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
        self.setStyleSheet(theme.build_qss(self.options.font_size))
        self.scene.update()
        self.timer_label.setVisible(self.options.show_timer)
        if self.options.show_timer:
            if not self._timer.isActive():
                self._timer.start()
        else:
            self._timer.stop()
        self.retranslate_ui()

    def _open_problem_browser(self) -> None:
        dlg = ProblemBrowserDialog(
            summaries=self.tutor.list_problems(),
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
            parent=self,
        )
        dlg.exec()

    def _show_catalog(self, section: str) -> None:
        title, headers, rows = rows_for(section, lang=self.options.language)
        CatalogDialog(title, headers, rows, parent=self).exec()

    def _show_about(self) -> None:
        QMessageBox.about(self, tr("dlg.about.title"), tr("dlg.about.body"))

    def _tick(self) -> None:
        self._elapsed += 1
        m, s = divmod(self._elapsed, 60)
        self.timer_label.setText(f"{m:02d}:{s:02d}")

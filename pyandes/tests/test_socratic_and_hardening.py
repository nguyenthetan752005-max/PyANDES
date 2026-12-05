# -*- coding: utf-8 -*-
"""Kiểm thử nâng cấp toàn diện: KB đa môn, UI general theo SubjectProfile, Gia sư Socratic chống lộ đáp án & hardening."""
from __future__ import annotations

import pytest
from PyQt6.QtCore import Qt

from pyandes.core.i18n import i18n
from pyandes.core.protocol import IConversationalTutor
from pyandes.core.schemas import (
    CheckMode,
    EquationEntry,
    GivenData,
    ProblemData,
    WorkspaceSnapshot,
)
from pyandes.core.units import parse_quantity_answer
from pyandes.engine.algebra import check_student_equation
from pyandes.engine.inference import ClipsInferenceEngine
from pyandes.storage.history_repo import HistoryRepository
from pyandes.storage.problem_repo import ProblemRepository
from pyandes.storage.settings_repo import SettingsRepository
from pyandes.tutor.expert_service import ExpertTutorService
from pyandes.tutor.socratic import AntiSpoilerGuard, DialogueContext
from pyandes.ui.canvas import Tool
from pyandes.ui.main_window import MainWindow
from pyandes.ui.options import AppOptions


def test_multi_subject_kb_isolation_and_inference():
    """KB tách thư mục theo môn học: nạp đúng luật từng môn, không xung đột ký hiệu."""
    engine = ClipsInferenceEngine()
    repo = ProblemRepository()

    phys_files = {p.name for p in engine.rule_files("physics")}
    math_files = {p.name for p in engine.rule_files("math")}
    chem_files = {p.name for p in engine.rule_files("chemistry")}

    assert "mechanics.clp" in phys_files and "stoichiometry.clp" not in phys_files
    assert "geometry_algebra.clp" in math_files and "mechanics.clp" not in math_files
    assert "stoichiometry.clp" in chem_files and "mechanics.clp" not in chem_files
    assert "general_rules.clp" in phys_files
    assert "general_rules.clp" in math_files
    assert "general_rules.clp" in chem_files

    # Toán: Pythagoras (chọn nhánh dương c = +5 cm)
    math_prob = repo.get("math_pythagoras")
    math_graph = engine.solve(math_prob)
    assert math_graph.has_inferred_solution
    assert math_graph.derived_answer == pytest.approx(5.0, abs=1e-4)

    # Hóa: Nồng độ mol C = n / V với n = m / M (C = 0.4 mol/L)
    chem_prob = repo.get("chem_molarity")
    chem_graph = engine.solve(chem_prob)
    assert chem_graph.has_inferred_solution
    assert chem_graph.derived_answer == pytest.approx(0.4, abs=1e-4)


def test_multi_subject_end_to_end_grading_math_and_chemistry():
    """ExpertTutorService chấm chuẩn cả Toán (Pythagoras) và Hóa (nồng độ mol, đa bước & gộp)."""
    repo = ProblemRepository()
    tutor = ExpertTutorService(repo)

    # 1) Toán học: c^2 = a^2 + b^2 hoặc c = sqrt(a^2 + b^2), đáp án 5 cm
    tutor.open_problem("math_pythagoras")
    assert tutor.inspect_equation("c^2 = a^2 + b^2").valid is True
    assert tutor.inspect_equation("c = sqrt(a^2 + b^2)").valid is True
    snap_math = WorkspaceSnapshot(
        equations=[EquationEntry("e1", 1, "c = sqrt(a^2 + b^2)")],
        answer_text="5 cm",
    )
    res_math = tutor.check_workspace(snap_math)
    assert res_math.solved is True
    assert res_math.score_percent == 100

    # 2) Hóa học: chấp nhận công thức gộp C = m / (M * V) và đơn vị '0.4 mol/L'
    tutor.open_problem("chem_molarity")
    assert tutor.inspect_equation("n = m / M").valid is True
    assert tutor.inspect_equation("C = n / V").valid is True
    assert tutor.inspect_equation("C = m / (M * V)").valid is True
    snap_chem = WorkspaceSnapshot(
        equations=[EquationEntry("e1", 1, "C = m / (M * V)")],
        answer_text="0.4 mol/L",
    )
    res_chem = tutor.check_workspace(snap_chem)
    assert res_chem.solved is True
    assert res_chem.score_percent == 100


def test_socratic_dialogue_scoped_and_anti_spoiler():
    """Gia sư Socratic: hỏi mở đầu, bám sát bài hiện tại, xóa lịch sử khi đổi bài, chặn tuyệt đối lộ đáp án."""
    i18n.set_language("vi")
    repo = ProblemRepository()
    tutor = ExpertTutorService(repo)
    assert isinstance(tutor, IConversationalTutor)

    tutor.open_problem("fma")
    snap = WorkspaceSnapshot()

    # 1) Câu chào hỏi mở đầu kiểm tra hiểu đề & hướng làm
    ob = tutor.onboarding_prompt()
    assert "a" in ob.text
    assert len(ob.quick_prompts) >= 3

    # 2) Hỏi trực tiếp đáp án -> bị chặn tuyệt đối (không lộ số 5)
    r_spoiler = tutor.ask_question("Cho mình đáp án cuối cùng bằng bao nhiêu?", snap)
    assert r_spoiler.spoiler_blocked is True
    assert "5" not in r_spoiler.text

    # 3) Hỏi cụ thể 1 ký hiệu biến trong bài + hỏi tiếp nối
    r_var = tutor.ask_question("Ký hiệu F nghĩa là gì?", snap)
    assert "F" in r_var.text
    r_follow = tutor.ask_question("Giải thích rõ hơn được không?", snap)
    assert r_follow.text and "5" not in r_follow.text
    assert len(tutor.dialogue_history()) >= 6

    # 4) Hỏi ngoài phạm vi bài học -> lịch sự kéo về bài hiện tại
    r_oos = tutor.ask_question("Thời tiết hôm nay ở Hà Nội thế nào?", snap)
    assert tutor.current_problem().target in r_oos.text

    # 5) Đổi sang bài Hóa -> xóa sạch lịch sử đối thoại cũ
    tutor.open_problem("chem_molarity")
    assert tutor.dialogue_history() == []

    # 6) Gói JSON cho LLM tương lai tuyệt đối không chứa trường answer / derived_answer
    ctx = DialogueContext(
        problem=tutor.current_problem(),
        snapshot=WorkspaceSnapshot(),
        graph=tutor.solution_graph(),
        history=tutor.dialogue_history(),
        solved=False,
    )
    payload = ctx.to_safe_ai_payload()
    assert "answer" not in payload
    assert "derived_answer" not in payload
    assert payload["policy"] == "socratic_no_final_answer"
    assert payload["subject"] == "chemistry"

    # 7) Bộ lọc hậu kiểm AntiSpoilerGuard tự che số đáp án nếu LLM lỡ phun ra
    fma_prob = repo.get("fma")
    cleaned, blocked = AntiSpoilerGuard.sanitize_response(
        "Với F = 10 N và m = 2 kg thì gia tốc ra kết quả là 5 m/s^2.",
        fma_prob,
        derived_answer=5.0,
        solved=False,
    )
    assert blocked is True
    assert "[?]" in cleaned
    assert "10" in cleaned and "2" in cleaned  # giữ nguyên dữ kiện đề bài
    assert " 5 " not in cleaned  # đã che đáp số cuối


def test_hardening_sympy_dos_clips_malformed_facts_and_nan_units():
    """Bảo mật & độ bền: chặn biểu thức SymPy độc hại/lũy thừa khổng lồ, fact lỗi cú pháp và NaN/Inf."""
    # 1) SymPy parser hardening
    for bad in [
        "a = " + "1+" * 150 + "1",
        "__import__('os').system('echo x') = 1",
        "a = eval('2+2')",
        "a = (lambda x: x)(5)",
        "a = m ** 999999",
    ]:
        res = check_student_equation(bad, ["F = m * a"], {"F": 20.0, "m": 5.0}, "a")
        assert res.valid is False
        assert res.error_kind == "syntax"

    # 2) CLIPS fact validator không crash khi JSON chứa fact hỏng cú pháp
    broken_prob = ProblemData(
        id="broken_fact_demo",
        subject="physics",
        title="Broken Fact Test",
        topic="Dynamics",
        difficulty="Basic",
        statement="Test resilience against malformed facts.",
        givens=[GivenData("F", 20.0, "N"), GivenData("m", 5.0, "kg")],
        target="a",
        unit="m/s^2",
        answer=4.0,
        scenario="horizontal-pull",
        facts=[
            '(body (name "block") (mass-var "m"))',
            '(nonexistent-template (bad-slot "oops"))',
            '(surface (kind horizontal) (has-friction no))',
            '(applied-force (symbol "F") (direction right))',
        ],
    )
    graph = ClipsInferenceEngine().solve(broken_prob)
    assert graph.has_inferred_solution
    assert graph.derived_answer == pytest.approx(4.0, abs=1e-4)
    assert any(t.rule == "fact-validator" for t in graph.trace)

    # 3) Unit parser từ chối NaN / Inf an toàn
    for weird in ["nan", "inf", "-inf", "NaN m/s^2"]:
        chk = parse_quantity_answer(weird, "m/s^2")
        assert chk.ok is False


def test_ui_general_adapts_to_subject_profile_and_locks_given_delete(qtbot, tmp_path):
    """UI tổng quát tự thích nghi theo SubjectProfile (Vật lý / Toán / Hóa) và khóa nút xóa dữ kiện đề."""
    i18n.set_language("vi")
    repo = ProblemRepository()
    tutor = ExpertTutorService(repo)
    history = HistoryRepository(tmp_path / "hist.db")
    srepo = SettingsRepository(tmp_path / "settings.json")
    srepo.save(AppOptions(language="vi", check_mode=CheckMode.MANUAL))

    win = MainWindow(tutor, history, srepo)
    qtbot.addWidget(win)
    win.show()

    # Mặc định là bài Vật lý (fma): công cụ Vectơ hiện, menu là Vật lý
    assert win._tool_actions[Tool.VECTOR].isVisible() is True
    assert "Vật lý" in win.physics_menu.title()

    # Khóa nút '-' của VariablePanel khi chọn dòng dữ kiện đề bài (row 0)
    win.var_panel.table.selectRow(0)
    assert win.var_panel.del_btn.isEnabled() is False

    # Thêm biến do sinh viên khai báo -> chọn dòng đó -> nút '-' được bật
    win.var_panel.add_user_variable("N", "Phản lực", "N")
    win.var_panel.table.selectRow(win.var_panel.table.rowCount() - 1)
    assert win.var_panel.del_btn.isEnabled() is True

    # Chuyển sang bài Toán (math_pythagoras): ẩn công cụ Vectơ, đổi menu thành Toán học, có nút √ và π
    win._load_problem("math_pythagoras")
    assert win._tool_actions[Tool.VECTOR].isVisible() is False
    assert win._tool_actions[Tool.AXES].isVisible() is True
    assert "Toán học" in win.physics_menu.title()
    btn_texts = {b.text() for b in win.eq_panel._sym_buttons}
    assert "√" in btn_texts and "π" in btn_texts and "^2" in btn_texts

    # Chuyển sang bài Hóa (chem_molarity): ẩn cả Vectơ & Hệ trục, đổi menu thành Hóa học
    win._load_problem("chem_molarity")
    assert win._tool_actions[Tool.VECTOR].isVisible() is False
    assert win._tool_actions[Tool.AXES].isVisible() is False
    assert "Hóa học" in win.physics_menu.title()

    # Thử tương tác hộp chat Gia sư Socratic trực tiếp trên UI
    win.tutor_panel.ask_edit.setText("Cho tôi đáp án luôn")
    qtbot.mouseClick(win.tutor_panel.ask_button, Qt.MouseButton.LeftButton)
    log_text = win.tutor_panel.history.toPlainText()
    assert "0.4" not in log_text
    assert "không nói thẳng đáp số" in log_text.lower()


def test_all_dialogs_and_catalog_sections_open_cleanly(qtbot, tmp_path):
    """Kiểm thử smoke mọi hộp thoại & menu tra cứu (Catalog, Author, Browser, History, Trace, Options, Properties)."""
    from pyandes.core.catalog import rows_for
    from pyandes.core.errors import record_exception
    from pyandes.core.subject_profile import available_subjects, get_subject_profile
    from pyandes.ui.dialogs import (
        AxesPropertiesDialog,
        CatalogDialog,
        ExpertTraceDialog,
        HistoryDialog,
        OptionsDialog,
        ProblemAuthorDialog,
        ProblemBrowserDialog,
        VectorPropertiesDialog,
    )

    i18n.set_language("vi")
    repo = ProblemRepository()
    tutor = ExpertTutorService(repo)
    history = HistoryRepository(tmp_path / "hist.db")
    srepo = SettingsRepository(tmp_path / "settings.json")
    opts = AppOptions(language="vi", check_mode=CheckMode.MANUAL)
    srepo.save(opts)

    # 1) Mọi CatalogDialog theo từng môn (Vật lý / Toán / Hóa / General) ở cả VI & EN
    for lang in ("vi", "en"):
        i18n.set_language(lang)
        for subj in available_subjects():
            profile = get_subject_profile(subj)
            for sec_id, _key in profile.catalog_sections:
                title, headers, rows = rows_for(sec_id, lang=lang)
                dlg = CatalogDialog(title, headers, rows)
                qtbot.addWidget(dlg)
                dlg.close()

    # 2) Soạn bài JSON (ProblemAuthorDialog) ở cả VI & EN
    i18n.set_language("vi")
    author_dlg = ProblemAuthorDialog(repo, initial=repo.get("fma"))
    qtbot.addWidget(author_dlg)
    author_dlg._sync_form_to_json()
    author_dlg.close()

    # 3) Thư viện bài tập, Lịch sử, Cài đặt, Suy luận, Vectơ, Hệ trục
    browser_dlg = ProblemBrowserDialog(tutor.list_problems(), set(), "fma")
    qtbot.addWidget(browser_dlg)
    browser_dlg.close()

    hist_dlg = HistoryDialog(history.list_records(), history.topic_averages(), repo)
    qtbot.addWidget(hist_dlg)
    hist_dlg.close()

    opt_dlg = OptionsDialog(opts)
    qtbot.addWidget(opt_dlg)
    assert opt_dlg.result_options().language == "vi"
    opt_dlg.close()

    trace_dlg = ExpertTraceDialog(repo.get("fma"), tutor=tutor)
    qtbot.addWidget(trace_dlg)
    trace_dlg.test_eq_edit.setText("F = m * a")
    trace_dlg._run_algebra_test()
    assert "✅" in trace_dlg.test_result_lbl.text()
    trace_dlg.close()

    vec_dlg = VectorPropertiesDialog("F", "force", "block", 0.0, 80.0)
    qtbot.addWidget(vec_dlg)
    assert vec_dlg.values()["label"] == "F"
    vec_dlg.close()

    ax_dlg = AxesPropertiesDialog(30.0, "x", "y")
    qtbot.addWidget(ax_dlg)
    assert ax_dlg.values() == (30.0, "x", "y")
    ax_dlg.close()

    # 4) Lớp ghi nhật ký lỗi tập trung (core/errors.py) hoạt động an toàn
    log_file = tmp_path / "errors.log"
    try:
        raise RuntimeError("Simulated dialog failure")
    except RuntimeError as exc:
        short, full = record_exception(
            type(exc), exc, exc.__traceback__, log_path=log_file, context="test-smoke"
        )
    assert "RuntimeError: Simulated dialog failure" in short
    assert "[test-smoke]" in full
    assert log_file.exists() and "Simulated dialog failure" in log_file.read_text(encoding="utf-8")



def test_all_dialogs_and_catalog_sections_open_cleanly(qtbot, tmp_path):
    """Kiểm thử smoke mọi hộp thoại & menu tra cứu (Catalog, Author, Browser, History, Trace, Options, Properties)."""
    from pyandes.core.catalog import rows_for
    from pyandes.core.errors import record_exception
    from pyandes.core.subject_profile import available_subjects, get_subject_profile
    from pyandes.ui.dialogs import (
        AxesPropertiesDialog,
        CatalogDialog,
        ExpertTraceDialog,
        HistoryDialog,
        OptionsDialog,
        ProblemAuthorDialog,
        ProblemBrowserDialog,
        VectorPropertiesDialog,
    )

    i18n.set_language("vi")
    repo = ProblemRepository()
    tutor = ExpertTutorService(repo)
    history = HistoryRepository(tmp_path / "hist.db")
    srepo = SettingsRepository(tmp_path / "settings.json")
    opts = AppOptions(language="vi", check_mode=CheckMode.MANUAL)
    srepo.save(opts)

    # 1) Mọi CatalogDialog theo từng môn (Vật lý / Toán / Hóa / General) ở cả VI & EN
    for lang in ("vi", "en"):
        i18n.set_language(lang)
        for subj in available_subjects():
            profile = get_subject_profile(subj)
            for sec_id, _key in profile.catalog_sections:
                title, headers, rows = rows_for(sec_id, lang=lang)
                dlg = CatalogDialog(title, headers, rows)
                qtbot.addWidget(dlg)
                dlg.close()

    # 2) Soạn bài JSON (ProblemAuthorDialog) ở cả VI & EN
    i18n.set_language("vi")
    author_dlg = ProblemAuthorDialog(repo, initial=repo.get("fma"))
    qtbot.addWidget(author_dlg)
    author_dlg._sync_form_to_json()
    author_dlg.close()

    # 3) Thư viện bài tập, Lịch sử, Cài đặt, Suy luận, Vectơ, Hệ trục
    browser_dlg = ProblemBrowserDialog(tutor.list_problems(), set(), "fma")
    qtbot.addWidget(browser_dlg)
    browser_dlg.close()

    hist_dlg = HistoryDialog(history.list_records(), history.topic_averages(), repo)
    qtbot.addWidget(hist_dlg)
    hist_dlg.close()

    opt_dlg = OptionsDialog(opts)
    qtbot.addWidget(opt_dlg)
    assert opt_dlg.result_options().language == "vi"
    opt_dlg.close()

    trace_dlg = ExpertTraceDialog(repo.get("fma"), tutor=tutor)
    qtbot.addWidget(trace_dlg)
    trace_dlg.test_eq_edit.setText("F = m * a")
    trace_dlg._run_algebra_test()
    assert "✅" in trace_dlg.test_result_lbl.text()
    trace_dlg.close()

    vec_dlg = VectorPropertiesDialog("F", "force", "block", 0.0, 80.0)
    qtbot.addWidget(vec_dlg)
    assert vec_dlg.values()["label"] == "F"
    vec_dlg.close()

    ax_dlg = AxesPropertiesDialog(30.0, "x", "y")
    qtbot.addWidget(ax_dlg)
    assert ax_dlg.values() == (30.0, "x", "y")
    ax_dlg.close()

    # 4) Lớp ghi nhật ký lỗi tập trung (core/errors.py) hoạt động an toàn
    log_file = tmp_path / "errors.log"
    try:
        raise RuntimeError("Simulated dialog failure")
    except RuntimeError as exc:
        short, full = record_exception(
            type(exc), exc, exc.__traceback__, log_path=log_file, context="test-smoke"
        )
    assert "RuntimeError: Simulated dialog failure" in short
    assert "[test-smoke]" in full
    assert log_file.exists() and "Simulated dialog failure" in log_file.read_text(encoding="utf-8")
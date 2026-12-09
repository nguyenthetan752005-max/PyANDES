# -*- coding: utf-8 -*-
"""Kiểm tra tính cô lập giữa các môn học (không lẫn luật/nhãn/fact của môn này sang môn khác)."""
from __future__ import annotations

import json

from pyandes.core.subject_profile import available_subjects, get_subject_profile
from pyandes.engine.inference import ClipsInferenceEngine, default_scenarios_path


def _subject_files(engine: ClipsInferenceEngine, subject: str) -> set:
    return {
        p.relative_to(engine.kb_dir).as_posix()
        for p in engine.rule_files(subject)
        if p.relative_to(engine.kb_dir).as_posix().startswith(f"{subject}/")
    }


def test_rule_files_are_subject_isolated():
    engine = ClipsInferenceEngine()
    phys = _subject_files(engine, "physics")
    math = _subject_files(engine, "math")
    chem = _subject_files(engine, "chemistry")

    assert phys and math and chem, "Mỗi môn phải có ít nhất một tệp luật"
    assert not (phys & math), f"Lẫn physics↔math: {phys & math}"
    assert not (phys & chem), f"Lẫn physics↔chemistry: {phys & chem}"
    assert not (math & chem), f"Lẫn math↔chemistry: {math & chem}"


def test_subject_profiles_do_not_cross_label_catalog():
    prefixes = {
        "physics": ("menu.physics.",),
        "math": ("menu.math.",),
        "chemistry": ("menu.chem.",),
    }
    for sid in ("physics", "math", "chemistry"):
        profile = get_subject_profile(sid)
        for section_id, key in profile.catalog_sections:
            ok = key == "menu.constants" or key.startswith(prefixes[sid])
            assert ok, f"{sid}: mục '{section_id}' dùng nhãn của môn khác: {key}"


def test_scenario_registry_is_subject_scoped():
    data = json.loads(default_scenarios_path().read_text(encoding="utf-8"))
    scenarios = data.get("scenarios", {})
    assert "horizontal-pull" in scenarios.get("physics", {})
    for other in ("math", "chemistry", "general"):
        assert "horizontal-pull" not in scenarios.get(other, {})


def test_subject_catalog_sections_are_subject_specific():
    allowed = {
        "physics": {"Principles", "Quantities", "Units", "Constants"},
        "math": {"MathTheorems", "MathFormulas", "MathConstants"},
        "chemistry": {"ChemLaws", "ChemMolarMasses", "ChemConstants"},
    }
    for sid, ids in allowed.items():
        got = {sec for sec, _key in get_subject_profile(sid).catalog_sections}
        assert got <= ids, f"{sid} chứa mục của môn khác: {got - ids}"


def test_available_subjects_are_distinct():
    subs = available_subjects()
    assert len(subs) == len(set(subs))
    assert {"physics", "math", "chemistry"} <= set(subs)
    # `general` là hồ sơ dự phòng nội bộ, không hiện trong menu chọn môn.
    assert "general" not in subs
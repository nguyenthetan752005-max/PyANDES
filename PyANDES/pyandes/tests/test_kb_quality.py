# -*- coding: utf-8 -*-
"""Kiểm thử chất lượng cơ sở tri thức (KB quality gates).

Các "lưới an toàn" trước khi mở rộng tập luật:
1. Mọi khóa i18n được tham chiếu trong `.clp` phải tồn tại ở cả `vi.json` và `en.json`
   (với hint dùng quy ước `<key>.1`, `<key>.2`, `<key>.3`).
2. Tên `defrule` và id phương trình (`assert (equation-derived (id ...))`) là duy nhất.
3. Toàn bộ tệp KB của từng môn nạp được vào CLIPSpy (bắt lỗi cú pháp / thiếu template).
4. Registry `data/scenarios.json` hợp lệ về cấu trúc.
"""
from __future__ import annotations

import json
import re
from collections import Counter

import clips

from pyandes.core.i18n import default_i18n_dir
from pyandes.engine.inference import (
    ClipsInferenceEngine,
    default_kb_dir,
    default_scenarios_path,
)

_I18N_KEY_RE = re.compile(r'"(kb\.[A-Za-z0-9_.]+)"')
_RULE_RE = re.compile(r"\(defrule\s+([^\s()]+)")
_RULE_BLOCK_RE = re.compile(r"\(defrule\b.*?(?=\(defrule\b|\Z)", re.DOTALL)
_EQN_ID_RE = re.compile(r'\(equation-derived\s*\(id\s+"([^"]+)"')


def _load_lang(name: str) -> dict:
    path = default_i18n_dir() / f"{name}.json"
    return json.loads(path.read_text(encoding="utf-8"))


def test_clp_i18n_keys_present_in_vi_and_en():
    """Mọi khóa `kb.*` trong `.clp` phải có bản dịch VI + EN (hint: kiểm tra hậu tố .1)."""
    vi = _load_lang("vi")
    en = _load_lang("en")
    missing = []
    for clp in default_kb_dir().rglob("*.clp"):
        text = clp.read_text(encoding="utf-8")
        for key in sorted(set(_I18N_KEY_RE.findall(text))):
            probe = f"{key}.1" if key.startswith("kb.hint.") else key
            if probe not in vi or probe not in en:
                missing.append(f"{clp.name}:{key}->{probe}")
    assert not missing, "Thiếu khóa i18n: " + ", ".join(missing)


def test_defrule_names_and_equation_ids_are_unique():
    """Tên luật và id phương trình được assert không được trùng trong toàn KB."""
    rules = []
    ids = []
    for clp in default_kb_dir().rglob("*.clp"):
        text = clp.read_text(encoding="utf-8")
        rules.extend(_RULE_RE.findall(text))
        # Chỉ quét RHS (sau `=>`) để lấy id được assert, tránh nhầm điều kiện `(equation-derived (id ...))`.
        for block in _RULE_BLOCK_RE.findall(text):
            rhs = block.split("=>", 1)[1] if "=>" in block else ""
            ids.extend(_EQN_ID_RE.findall(rhs))
    assert rules, "Không tìm thấy defrule nào"
    assert ids, "Không tìm thấy id phương trình nào"
    dup_rules = [k for k, n in Counter(rules).items() if n > 1]
    dup_ids = [k for k, n in Counter(ids).items() if n > 1]
    assert not dup_rules, f"Trùng tên luật: {dup_rules}"
    assert not dup_ids, f"Trùng id phương trình: {dup_ids}"


def test_all_subject_kb_files_load_in_clips():
    """Tự kiểm tra: nạp toàn bộ KB từng môn — bắt lỗi cú pháp và template chưa khai báo."""
    engine = ClipsInferenceEngine()
    for subject in ("physics", "math", "chemistry"):
        env = clips.Environment()
        files = engine.loaded_files_for(subject)
        assert files, f"Không có tệp KB cho môn {subject}"
        for path in files:
            env.load(str(path))
        env.reset()  # noqa: F841 - chỉ cần nạp thành công


def _check_scenario_entries(path_label: str, entries) -> None:
    assert isinstance(entries, list), f"{path_label} phải là list"
    for entry in entries:
        assert isinstance(entry, dict), f"{path_label} entry phải là object"
        fact = entry.get("fact")
        assert isinstance(fact, str) and fact.strip(), f"{path_label} thiếu 'fact'"


def test_scenario_registry_is_valid():
    """Registry scenario -> facts phải tồn tại, được scope theo môn và đúng cấu trúc tối thiểu."""
    path = default_scenarios_path()
    assert path.exists(), f"Thiếu registry: {path}"
    data = json.loads(path.read_text(encoding="utf-8"))
    assert isinstance(data, dict)

    # defaults: {subject: [entries]}
    defaults = data.get("defaults", {})
    assert isinstance(defaults, dict)
    for subject, entries in defaults.items():
        _check_scenario_entries(f"defaults/{subject}", entries)

    # scenarios: {subject: {scenario: [entries]}} — scope theo môn, không lẫn giữa các môn.
    scenarios = data.get("scenarios", {})
    assert isinstance(scenarios, dict)
    for subject, by_scenario in scenarios.items():
        assert isinstance(by_scenario, dict), f"scenarios/{subject} phải là object"
        for scenario, entries in by_scenario.items():
            _check_scenario_entries(f"scenarios/{subject}/{scenario}", entries)
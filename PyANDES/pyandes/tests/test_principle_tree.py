# -*- coding: utf-8 -*-
"""Kiểm thử cây nguyên lý 2 cấp và ghi nhận BKT theo nguyên lý."""
from __future__ import annotations

import json
import re
from pathlib import Path

from pyandes.core.i18n import default_i18n_dir
from pyandes.core.principle_tree import (
    PRINCIPLE_TREE,
    aggregate_group,
    all_principle_keys,
    group_of,
)
from pyandes.storage.problem_repo import ProblemRepository
from pyandes.tutor.expert_service import ExpertTutorService

_KB_DIR = Path(__file__).resolve().parents[1] / "kb"


def _principles_in_kb():
    found = set()
    for clp in _KB_DIR.rglob("*.clp"):
        text = clp.read_text(encoding="utf-8")
        found |= set(re.findall(r'\(principle-key\s+"([^"]+)"', text))
    return found


def test_tree_covers_every_principle_key():
    found = _principles_in_kb()
    tree = set(all_principle_keys())
    assert found == tree, (sorted(found - tree), sorted(tree - found))


def test_tree_has_no_duplicate_children():
    keys = all_principle_keys()
    assert len(keys) == len(set(keys))


def test_group_lookup_and_aggregate():
    assert group_of("kb.p.newton2") == "dynamics"
    value, count = aggregate_group("dynamics", {"kb.p.newton2": 0.8})
    assert count == 1 and abs(value - 0.8) < 1e-9
    value2, count2 = aggregate_group("dynamics", {})
    assert count2 == 0


def test_tree_i18n_labels_present():
    vi = json.loads((default_i18n_dir() / "vi.json").read_text(encoding="utf-8"))
    en = json.loads((default_i18n_dir() / "en.json").read_text(encoding="utf-8"))
    for group in PRINCIPLE_TREE:
        assert group.label_key in vi
        assert group.label_key in en


def test_expert_records_principle_on_correct_equation():
    tutor = ExpertTutorService(ProblemRepository())
    tutor.open_problem("fma")
    key = tutor._principle_for_equation("F = m * a")
    assert key is not None and key.startswith("kb.p.")
    assert tutor._principle_for_equation("x = 999999") is None
    tutor._record_principle(key, True)
    assert tutor.principle_mastery()[key] > 0.3
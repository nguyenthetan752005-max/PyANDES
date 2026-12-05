# -*- coding: utf-8 -*-
"""Đọc, ghi và kiểm tra tính hợp lệ của bộ bài tập định dạng JSON mở."""
from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Dict, List, Tuple

from ..core.i18n import i18n
from ..core.protocol import ProblemSummary
from ..core.schemas import ProblemData

_ID_RE = re.compile(r"^[a-zA-Z0-9_-]{2,40}$")


def default_problems_dir() -> Path:
    return Path(__file__).resolve().parent.parent / "data" / "problems"


def validate_problem_dict(data: dict) -> List[str]:
    """Kiểm tra tính hợp lệ của cấu trúc JSON bài tập, trả về danh sách lỗi."""
    errors: List[str] = []
    if not isinstance(data, dict):
        return ["Dữ liệu gốc phải là đối tượng JSON (object)."]

    pid = str(data.get("id", "")).strip()
    if not pid or not _ID_RE.match(pid):
        errors.append("Mã bài (id) phải dài 2–40 ký tự, chỉ gồm chữ, số, '_' hoặc '-'.")

    if not str(data.get("title", "")).strip():
        errors.append("Thiếu tiêu đề bài tập (title).")

    if not str(data.get("statement", "")).strip():
        errors.append("Thiếu nội dung đề bài (statement).")

    if not str(data.get("target", "")).strip():
        errors.append("Thiếu đại lượng mục tiêu cần tìm (target).")

    try:
        float(data["answer"])
    except (KeyError, TypeError, ValueError):
        errors.append("Đáp án số (answer) phải là một số hợp lệ.")

    givens = data.get("givens", [])
    if not isinstance(givens, list):
        errors.append("Trường 'givens' phải là danh sách.")
    else:
        for i, g in enumerate(givens, 1):
            if not isinstance(g, dict) or not str(g.get("name", "")).strip():
                errors.append(f"Dữ kiện #{i} thiếu tên biến.")
            try:
                float(g.get("value"))
            except (TypeError, ValueError):
                errors.append(f"Dữ kiện #{i} có giá trị không phải số.")

    steps = data.get("steps", [])
    if not isinstance(steps, list):
        errors.append("Trường 'steps' phải là danh sách.")

    facts = data.get("facts", [])
    if facts is not None and (
        not isinstance(facts, list) or not all(isinstance(f, str) for f in facts)
    ):
        errors.append("Trường 'facts' phải là danh sách chuỗi CLIPS hợp lệ.")

    return errors


class ProblemRepository:
    """Kho quản lý các tệp bài tập JSON cục bộ."""

    def __init__(self, directory: Path | None = None) -> None:
        self.directory = Path(directory) if directory else default_problems_dir()
        self.directory.mkdir(parents=True, exist_ok=True)
        self._cache: Dict[str, ProblemData] = {}
        self.reload()

    def reload(self) -> List[Tuple[str, str]]:
        """Nạp lại toàn bộ bài tập JSON từ đĩa. Trả về danh sách (file, lỗi) nếu có."""
        self._cache.clear()
        load_errors: List[Tuple[str, str]] = []
        for path in sorted(self.directory.glob("*.json")):
            try:
                raw = json.loads(path.read_text(encoding="utf-8"))
                errs = validate_problem_dict(raw)
                if errs:
                    load_errors.append((path.name, "; ".join(errs)))
                    continue
                prob = ProblemData.from_dict(raw)
                self._cache[prob.id] = prob
            except Exception as exc:
                load_errors.append((path.name, str(exc)))
        return load_errors

    def list_summaries(self) -> List[ProblemSummary]:
        lang = i18n.language()
        return [
            ProblemSummary(
                id=p.id,
                title=p.get_title(lang),
                topic=p.get_topic(lang),
                difficulty=p.get_difficulty(lang),
                statement=p.get_statement(lang),
                subject=p.subject,
            )
            for p in self._cache.values()
        ]

    def get(self, problem_id: str) -> ProblemData:
        if problem_id in self._cache:
            return self._cache[problem_id]
        if self._cache:
            return next(iter(self._cache.values()))
        raise KeyError(f"Không tìm thấy bài tập '{problem_id}' trong {self.directory}")

    def all_problems(self) -> List[ProblemData]:
        return list(self._cache.values())

    def save(self, problem: ProblemData) -> Path:
        data = problem.to_dict()
        errs = validate_problem_dict(data)
        if errs:
            raise ValueError("\n".join(errs))
        target = self.directory / f"{problem.id}.json"
        target.write_text(
            json.dumps(data, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
        self._cache[problem.id] = problem
        return target


# -*- coding: utf-8 -*-
"""Lưu trữ bản vẽ (Canvas) theo từng bài tập vào tệp JSON cục bộ.

Mỗi bài có một tệp `<problem_id>.json` chứa danh sách đối tượng đồ họa đã vẽ
(vectơ, hệ trục, hình, phương trình, chú thích) để khôi phục khi mở lại bài.
Thiết kế thuần UI/storage (không đụng engine), dễ cô lập trong kiểm thử bằng cách
trỏ thư mục gốc vào thư mục tạm.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Dict, List, Optional

# Kiểu bản ghi mỗi đối tượng: {"type": str, "entry_id": str|None, "state": dict}
ItemRecord = Dict[str, object]


class WorkspaceRepository:
    """Đọc/ghi trạng thái Canvas theo từng bài tập dưới dạng JSON."""

    def __init__(self, root: Optional[Path] = None) -> None:
        self.root = Path(root) if root else default_workspaces_dir()

    def _path(self, problem_id: str) -> Path:
        safe = "".join(c for c in str(problem_id) if c.isalnum() or c in ("-", "_"))
        if not safe:
            safe = "problem"
        return self.root / f"{safe}.json"

    def has(self, problem_id: str) -> bool:
        return self._path(problem_id).exists()

    def load(self, problem_id: str) -> Optional[List[ItemRecord]]:
        path = self._path(problem_id)
        if not path.exists():
            return None
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except Exception:
            return None
        items = data.get("items") if isinstance(data, dict) else None
        return items if isinstance(items, list) else None

    def save(self, problem_id: str, items: List[ItemRecord]) -> Path:
        self.root.mkdir(parents=True, exist_ok=True)
        path = self._path(problem_id)
        payload = {"schema_version": "1.0", "problem_id": str(problem_id), "items": list(items)}
        path.write_text(
            json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
        return path

    def delete(self, problem_id: str) -> None:
        path = self._path(problem_id)
        try:
            path.unlink()
        except FileNotFoundError:
            pass


def default_workspaces_dir() -> Path:
    """Thư mục mặc định `pyandes/data/workspaces` cho bản vẽ theo bài."""
    return Path(__file__).resolve().parent.parent / "data" / "workspaces"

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
from typing import Any, Dict, List, Optional

from ..core.schemas import WorkspaceState

# Kiểu bản ghi mỗi đối tượng: {"type": str, "entry_id": str|None, "state": dict}
ItemRecord = Dict[str, object]


class WorkspaceRepository:
    """Đọc/ghi trạng thái Canvas và workspace (schema v2.0) theo từng bài dưới dạng JSON."""

    def __init__(self, root: Optional[Path] = None) -> None:
        self.root = Path(root) if root else default_workspaces_dir()

    def _path(self, problem_id: str) -> Path:
        safe = "".join(c for c in str(problem_id) if c.isalnum() or c in ("-", "_"))
        if not safe:
            safe = "problem"
        return self.root / f"{safe}.json"

    def has(self, problem_id: str) -> bool:
        return self._path(problem_id).exists()

    def _read_raw(self, problem_id: str) -> Optional[Dict[str, Any]]:
        path = self._path(problem_id)
        if not path.exists():
            return None
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except Exception:
            return None
        return data if isinstance(data, dict) else None

    def load(self, problem_id: str) -> Optional[List[ItemRecord]]:
        """Tương thích ngược: trả danh sách đối tượng Canvas (`items`)."""
        data = self._read_raw(problem_id)
        items = data.get("items") if data is not None else None
        return items if isinstance(items, list) else None

    def load_state(self, problem_id: str) -> Optional[WorkspaceState]:
        """Nạp đầy đủ workspace (hỗ trợ cả tệp v1.0 cũ chỉ có `items` và v2.0 đầy đủ)."""
        data = self._read_raw(problem_id)
        if data is None:
            return None
        raw_items = data.get("items")
        raw_eqs = data.get("equations")
        raw_vars = data.get("variables")
        raw_tasks = data.get("task_states")
        raw_hints = data.get("hint_levels")
        return WorkspaceState(
            schema_version=str(data.get("schema_version", "1.0")),
            items=list(raw_items) if isinstance(raw_items, list) else [],
            equations=[str(x) for x in raw_eqs] if isinstance(raw_eqs, list) else [],
            variables=list(raw_vars) if isinstance(raw_vars, list) else [],
            answer_text=str(data.get("answer_text", "")),
            stage_id=str(data.get("stage_id", "")),
            task_states=(
                {str(k): str(v) for k, v in raw_tasks.items()}
                if isinstance(raw_tasks, dict)
                else {}
            ),
            hint_levels=(
                {str(k): int(v) for k, v in raw_hints.items()}
                if isinstance(raw_hints, dict)
                else {}
            ),
        )

    def save(self, problem_id: str, items: List[ItemRecord]) -> Path:
        """Tương thích ngược: chỉ lưu `items` (bản vẽ Canvas)."""
        self.root.mkdir(parents=True, exist_ok=True)
        path = self._path(problem_id)
        payload = {"schema_version": "1.0", "problem_id": str(problem_id), "items": list(items)}
        path.write_text(
            json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
        return path

    def save_state(self, problem_id: str, state: WorkspaceState) -> Path:
        """Lưu đầy đủ trạng thái workspace theo schema v2.0 (vẫn giữ khóa `items`)."""
        self.root.mkdir(parents=True, exist_ok=True)
        path = self._path(problem_id)
        payload: Dict[str, Any] = {
            "schema_version": "2.0",
            "problem_id": str(problem_id),
            "items": list(state.items),
            "equations": list(state.equations),
            "variables": list(state.variables),
            "answer_text": state.answer_text,
            "stage_id": state.stage_id,
            "task_states": dict(state.task_states),
            "hint_levels": dict(state.hint_levels),
        }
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

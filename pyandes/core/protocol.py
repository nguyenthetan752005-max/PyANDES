# -*- coding: utf-8 -*-
"""Hợp đồng giao tiếp chuẩn hóa giữa UI Workbench và Tutor Engine.

Lấy cảm hứng từ `web-UI/andes/andes3.smd` của Andes gốc:
UI chỉ gọi qua `ITutorService`, nhận về danh sách `EntryUpdate`,
`FeedbackMessage` và `score_percent`. Nhờ đó có thể thay `LocalTutorService`
bằng `ExpertTutorService` (CLIPSpy + SymPy) mà không sửa tầng giao diện.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Protocol, Union

from .schemas import (
    AxesEntry,
    EntryStatus,
    EquationEntry,
    ProblemData,
    VariableEntry,
    VectorEntry,
    WorkspaceSnapshot,
)

AnyEntry = Union[VectorEntry, AxesEntry, VariableEntry, EquationEntry]


@dataclass
class ProblemSummary:
    id: str
    title: str
    topic: str
    difficulty: str
    statement: str


@dataclass
class EntryUpdate:
    entry_id: str
    status: EntryStatus
    tooltip: str = ""


@dataclass
class FeedbackMessage:
    text: str
    kind: str = "info"  # info | correct | error | hint | warning


@dataclass
class TutorResponse:
    solved: bool = False
    score_percent: int = 0
    failed_step: Optional[str] = None
    buggy_key: Optional[str] = None
    entry_updates: List[EntryUpdate] = field(default_factory=list)
    messages: List[FeedbackMessage] = field(default_factory=list)
    skills: Dict[str, float] = field(default_factory=dict)
    duplicate_submission: bool = False


@dataclass
class HintResponse:
    step_key: Optional[str]
    level: int
    max_level: int
    text: str
    exhausted: bool = False


@dataclass
class HistoryRecord:
    record_id: Optional[int]
    problem_id: str
    problem_title: str
    topic: str
    timestamp: str
    elapsed_sec: int
    score_percent: int
    solved: bool
    hints_used: int
    attempts: int


class ITutorService(Protocol):
    """Giao diện chuẩn để Workbench giao tiếp với bộ máy gia sư."""

    def list_problems(self) -> List[ProblemSummary]: ...
    def reload_problems(self) -> None: ...
    def open_problem(self, problem_id: str) -> ProblemData: ...
    def current_problem(self) -> ProblemData: ...
    def evaluate_entry(self, entry: AnyEntry, snapshot: WorkspaceSnapshot) -> TutorResponse: ...
    def check_workspace(self, snapshot: WorkspaceSnapshot) -> TutorResponse: ...
    def request_hint(self, snapshot: WorkspaceSnapshot) -> HintResponse: ...
    def reset_session(self) -> None: ...
    def current_skills(self) -> Dict[str, float]: ...
    def hints_used(self) -> int: ...
    def attempts_count(self) -> int: ...


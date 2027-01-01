# -*- coding: utf-8 -*-
"""Hợp đồng giao tiếp chuẩn hóa giữa UI Workbench và Tutor Engine (DIP + ISP).

Lấy cảm hứng từ `Help/API.cl` và `web-UI/andes/andes3.smd` của Andes gốc:
- `ITutorService`: giao thức lõi cho làm bài, chấm điểm và xin gợi ý.
- `IInspectableTutor`: giao thức tách riêng (ISP) cho công cụ soi vết suy diễn KB
  và thử nghiệm phương trình (`ExpertTraceDialog`), giúp UI không bao giờ phải
  `getattr` xuyên lớp hay import trực tiếp `pyandes.engine`.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional, Protocol, Union, runtime_checkable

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
    subject: str = "physics"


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
    principle_skills: Dict[str, float] = field(default_factory=dict)
    duplicate_submission: bool = False
    diagnostic: Optional[Any] = None
    recommended_action: Optional[str] = None


@dataclass
class HintResponse:
    step_key: Optional[str]
    level: int
    max_level: int
    text: str
    exhausted: bool = False


@dataclass
class EquationCheckSummary:
    """Kết quả tóm tắt kiểm thử 1 biểu thức phương trình qua tầng Tutor (DIP)."""

    valid: bool
    reason: str
    error_kind: str = ""


@dataclass
class DialogueTurn:
    """Một lượt hội thoại (student | tutor) giới hạn trong phiên của bài tập hiện tại."""

    role: str  # "student" | "tutor"
    text: str


@dataclass
class DialogueResponse:
    """Phản hồi đối thoại Socratic có kèm gợi ý câu hỏi tiếp theo và cờ chống lộ đáp án."""

    text: str
    spoiler_blocked: bool = False
    quick_prompts: List[str] = field(default_factory=list)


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


@runtime_checkable
class IInspectableTutor(Protocol):
    """Giao thức phụ (ISP) cung cấp thông tin soi vết KB và kiểm thử biểu thức cho UI."""

    def solution_graph(self) -> Optional[Any]: ...
    def kb_rule_files(self) -> List[Path]: ...
    def inspect_equation(self, raw_expr: str) -> EquationCheckSummary: ...


@runtime_checkable
class IConversationalTutor(Protocol):
    """Giao thức phụ (ISP) cho đối thoại Socratic theo ngữ cảnh bài tập hiện tại."""

    def onboarding_prompt(self) -> DialogueResponse: ...
    def ask_question(self, question: str, snapshot: WorkspaceSnapshot) -> DialogueResponse: ...
    def dialogue_history(self) -> List[DialogueTurn]: ...

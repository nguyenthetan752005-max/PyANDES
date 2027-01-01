# -*- coding: utf-8 -*-
"""Mô hình dữ liệu (Schemas) chuẩn cho bài tập JSON và các thao tác trên Workbench.

Hoàn toàn độc lập với PyQt6 và engine suy luận để tái sử dụng cho UI,
Authoring Tool, Storage (JSON/SQLite) và sau này là CLIPSpy/SymPy.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, List, Optional


class EntryStatus(str, Enum):
    """Trạng thái chấm của một đối tượng trên Workbench (giống Andes3 mode)."""

    UNKNOWN = "unknown"      # Đen — chưa chấm
    CORRECT = "correct"      # Xanh lá — đúng
    INCORRECT = "incorrect"  # Đỏ — sai
    LOCKED = "locked"        # Xám đậm — phần đề cho sẵn, không sửa


class CheckMode(str, Enum):
    """Chế độ chấm bài."""

    MANUAL = "manual"    # Mặc định: chỉ chấm khi bấm nút Kiểm tra
    INSTANT = "instant"  # Tức thời: chấm ngay mỗi khi thêm/sửa đối tượng


class TaskStatus(str, Enum):
    """Trạng thái tiến trình của một task trong luồng học tập."""

    NOT_STARTED = "not_started"
    IN_PROGRESS = "in_progress"
    NEEDS_SUPPORT = "needs_support"
    COMPLETED = "completed"
    SKIPPED = "skipped"
    REVIEW_REQUIRED = "review_required"


class VerificationStatus(str, Enum):
    """Trạng thái kiểm chứng kỹ thuật của một bước/đối tượng."""

    NOT_CHECKED = "not_checked"
    PENDING = "pending"
    CORRECT = "correct"
    PARTIALLY_CORRECT = "partially_correct"
    INCORRECT = "incorrect"
    NOT_APPLICABLE = "not_applicable"
    VERIFICATION_ERROR = "verification_error"


class EvidenceType(str, Enum):
    """Phan loai bang chung hoc tap de cap nhat BKT co ngu canh."""

    INDEPENDENT_CORRECT = "independent_correct"
    INDEPENDENT_INCORRECT = "independent_incorrect"
    CORRECT_AFTER_HINT = "correct_after_hint"
    CORRECT_AFTER_EXAMPLE = "correct_after_example"
    TEACHER_CONFIRMED = "teacher_confirmed"
    SKIPPED = "skipped"
    SYSTEM_ASSISTED = "system_assisted"


@dataclass(frozen=True)
class KnowledgeEvidence:
    """Ban ghi bang chung hoc tap co nguon de cap nhat BKT khong trung lap."""

    evidence_id: str
    student_id: str
    session_id: str
    problem_id: str
    principle_key: str
    evidence_type: EvidenceType
    hint_level: int = 0
    attempt_count: int = 1
    timestamp: str = ""
    source: str = "symbolic_verifier"


class QuantityKind(str, Enum):
    """Canonical physical vector quantity kind (language-agnostic)."""

    FORCE = "force"
    VELOCITY = "velocity"
    ACCELERATION = "acceleration"
    DISPLACEMENT = "displacement"
    MOMENTUM = "momentum"
    OTHER = "other"

    @classmethod
    def normalize(cls, raw: str) -> str:
        key = (raw or "").strip().lower()
        legacy_map = {
            "lực": cls.FORCE.value,
            "force": cls.FORCE.value,
            "vận tốc": cls.VELOCITY.value,
            "velocity": cls.VELOCITY.value,
            "gia tốc": cls.ACCELERATION.value,
            "acceleration": cls.ACCELERATION.value,
            "độ dời": cls.DISPLACEMENT.value,
            "displacement": cls.DISPLACEMENT.value,
            "động lượng": cls.MOMENTUM.value,
            "momentum": cls.MOMENTUM.value,
            "khác": cls.OTHER.value,
            "other": cls.OTHER.value,
        }
        return legacy_map.get(key, raw or cls.FORCE.value)


# --------------------------------------------------------------------------
# Định nghĩa bài tập mở (map trực tiếp với file .json)
# --------------------------------------------------------------------------

@dataclass
class GivenData:
    name: str
    value: float
    unit: str = ""
    description: str = ""

    def as_text(self) -> str:
        unit = f" {self.unit}" if self.unit else ""
        return f"{self.name} = {self.value:g}{unit}".strip()

    def to_dict(self) -> Dict[str, Any]:
        return {
            "name": self.name,
            "value": self.value,
            "unit": self.unit,
            "description": self.description,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "GivenData":
        return cls(
            name=str(data["name"]),
            value=float(data["value"]),
            unit=str(data.get("unit", "")),
            description=str(data.get("description", "")),
        )


@dataclass
class VectorSpec:
    """Đặc tả vectơ cần vẽ trong bài tập."""

    label: str
    direction: str = "any"          # any | right | left | up | down | angle
    angle_deg: Optional[float] = None
    angle_tolerance: float = 18.0
    quantity_kind: str = QuantityKind.FORCE.value
    min_mag: float = 25.0
    optional: bool = False

    def to_dict(self) -> Dict[str, Any]:
        d: Dict[str, Any] = {
            "label": self.label,
            "direction": self.direction,
            "quantity_kind": self.quantity_kind,
            "min_mag": self.min_mag,
            "optional": self.optional,
        }
        if self.angle_deg is not None:
            d["angle_deg"] = self.angle_deg
            d["angle_tolerance"] = self.angle_tolerance
        return d

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "VectorSpec":
        return cls(
            label=str(data["label"]),
            direction=str(data.get("direction", "any")),
            angle_deg=(
                float(data["angle_deg"])
                if data.get("angle_deg") is not None
                else None
            ),
            angle_tolerance=float(data.get("angle_tolerance", 18.0)),
            quantity_kind=QuantityKind.normalize(
                str(data.get("quantity_kind", QuantityKind.FORCE.value))
            ),
            min_mag=float(data.get("min_mag", 25.0)),
            optional=bool(data.get("optional", False)),
        )


@dataclass
class StepSpec:
    """Một bước giải kèm thang gợi ý 3 mức."""

    key: str
    title: str
    hints: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return {"key": self.key, "title": self.title, "hints": list(self.hints)}

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "StepSpec":
        return cls(
            key=str(data["key"]),
            title=str(data["title"]),
            hints=[str(h) for h in data.get("hints", [])],
        )


@dataclass
class TaskSpec:
    """Mô tả một nhiệm vụ kiểm chứng được trong một stage học tập."""

    task_id: str
    task_type: str
    title: str
    hints: List[str] = field(default_factory=list)
    required: bool = True

    def to_dict(self) -> Dict[str, Any]:
        return {
            "task_id": self.task_id,
            "task_type": self.task_type,
            "title": self.title,
            "hints": list(self.hints),
            "required": self.required,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "TaskSpec":
        return cls(
            task_id=str(data["task_id"]),
            task_type=str(data.get("task_type", "general")),
            title=str(data.get("title", data["task_id"])),
            hints=[str(h) for h in data.get("hints", [])],
            required=bool(data.get("required", True)),
        )


@dataclass
class StageSpec:
    """Một giai đoạn trong luồng giải bài (understand/represent/plan/solve/verify/reflect)."""

    stage_id: str
    title: str
    required: bool = True
    tasks: List[TaskSpec] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "stage_id": self.stage_id,
            "title": self.title,
            "required": self.required,
            "tasks": [t.to_dict() for t in self.tasks],
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "StageSpec":
        return cls(
            stage_id=str(data["stage_id"]),
            title=str(data.get("title", data["stage_id"])),
            required=bool(data.get("required", True)),
            tasks=[TaskSpec.from_dict(t) for t in data.get("tasks", [])],
        )


@dataclass
class BuggyRuleSpec:
    """Luật nhận diện lỗi sai phổ biến (khai báo được trong JSON)."""

    key: str
    step_key: str
    kind: str  # answer_near | eq_contains | vector_direction
    message: str
    params: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "key": self.key,
            "step_key": self.step_key,
            "kind": self.kind,
            "message": self.message,
            "params": dict(self.params),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "BuggyRuleSpec":
        return cls(
            key=str(data["key"]),
            step_key=str(data["step_key"]),
            kind=str(data["kind"]),
            message=str(data["message"]),
            params=dict(data.get("params", {})),
        )


@dataclass
class ProblemData:
    """Cấu trúc đầy đủ của 1 bài tập Vật lý lưu ở định dạng JSON mở (hỗ trợ đa ngôn ngữ tùy chọn)."""

    id: str
    title: str
    topic: str
    difficulty: str
    statement: str
    givens: List[GivenData]
    target: str
    unit: str
    answer: float
    tolerance: float = 0.05
    intro: str = ""
    subject: str = "physics"
    steps: List[StepSpec] = field(default_factory=list)
    vector_specs: List[VectorSpec] = field(default_factory=list)
    equation_patterns: List[str] = field(default_factory=list)
    equation_required_tokens: List[str] = field(default_factory=list)
    buggy_rules: List[BuggyRuleSpec] = field(default_factory=list)
    scenario: Optional[str] = None
    facts: List[str] = field(default_factory=list)
    # Ánh xạ ký hiệu canonical (luật dùng) -> ký hiệu hiển thị của đề (tùy chọn).
    # Vd {"F": "F_net", "a": "a_net"}: luật vẫn khớp "F"/"a" còn UI/hiển thị dùng "F_net"/"a_net".
    symbol_map: Dict[str, str] = field(default_factory=dict)
    stages: List[StageSpec] = field(default_factory=list)
    required_tools: List[str] = field(default_factory=list)
    i18n: Dict[str, Dict[str, Any]] = field(default_factory=dict)

    def _tr_block(self, lang: Optional[str]) -> Dict[str, Any]:
        if not lang:
            return {}
        return self.i18n.get(lang.lower(), {})

    def get_title(self, lang: Optional[str] = None) -> str:
        return str(self._tr_block(lang).get("title") or self.title)

    def get_topic(self, lang: Optional[str] = None) -> str:
        return str(self._tr_block(lang).get("topic") or self.topic)

    def get_difficulty(self, lang: Optional[str] = None) -> str:
        return str(self._tr_block(lang).get("difficulty") or self.difficulty)

    def get_statement(self, lang: Optional[str] = None) -> str:
        return str(self._tr_block(lang).get("statement") or self.statement)

    def get_intro(self, lang: Optional[str] = None) -> str:
        return str(self._tr_block(lang).get("intro") or self.intro)

    def get_givens(self, lang: Optional[str] = None) -> List[GivenData]:
        desc_map = self._tr_block(lang).get("givens", {})
        if not isinstance(desc_map, dict) or not desc_map:
            return list(self.givens)
        return [
            GivenData(
                name=g.name,
                value=g.value,
                unit=g.unit,
                description=str(desc_map.get(g.name) or g.description),
            )
            for g in self.givens
        ]

    def get_steps(self, lang: Optional[str] = None) -> List[StepSpec]:
        step_map = self._tr_block(lang).get("steps", {})
        if not isinstance(step_map, dict) or not step_map:
            return list(self.steps)
        out: List[StepSpec] = []
        for s in self.steps:
            ov = step_map.get(s.key, {})
            out.append(
                StepSpec(
                    key=s.key,
                    title=str(ov.get("title") or s.title),
                    hints=[str(h) for h in ov.get("hints", s.hints)],
                )
            )
        return out

    def needs_vectors(self) -> bool:
        """True nếu bài toán yêu cầu biểu diễn vectơ trên Canvas."""
        if "vector" in [t.strip().lower() for t in self.required_tools]:
            return True
        if any(not spec.optional for spec in self.vector_specs):
            return True
        return any(s.key == "vectors" for s in self.steps)

    def effective_stages(self, lang: Optional[str] = None) -> List[StageSpec]:
        """Trả danh sách stage hiệu lực (từ JSON `stages` hoặc suy diễn tương thích ngược từ `steps`)."""
        if self.stages:
            return list(self.stages)
        stage_map = {
            "vectors": "represent",
            "equation": "solve",
            "answer": "verify",
        }
        derived: List[StageSpec] = []
        for step in self.get_steps(lang):
            stage_id = stage_map.get(step.key, step.key)
            task = TaskSpec(
                task_id=step.key,
                task_type=step.key,
                title=step.title,
                hints=list(step.hints),
                required=True,
            )
            derived.append(StageSpec(stage_id=stage_id, title=step.title, tasks=[task]))
        return derived

    def get_buggy_rules(self, lang: Optional[str] = None) -> List[BuggyRuleSpec]:
        bug_map = self._tr_block(lang).get("buggy_rules", {})
        if not isinstance(bug_map, dict) or not bug_map:
            return list(self.buggy_rules)
        return [
            BuggyRuleSpec(
                key=b.key,
                step_key=b.step_key,
                kind=b.kind,
                message=str(bug_map.get(b.key) or b.message),
                params=dict(b.params),
            )
            for b in self.buggy_rules
        ]

    def to_dict(self) -> Dict[str, Any]:
        d: Dict[str, Any] = {
            "schema_version": "1.0",
            "id": self.id,
            "subject": self.subject,
            "title": self.title,
            "topic": self.topic,
            "difficulty": self.difficulty,
            "statement": self.statement,
            "intro": self.intro,
            "givens": [g.to_dict() for g in self.givens],
            "target": self.target,
            "unit": self.unit,
            "answer": self.answer,
            "tolerance": self.tolerance,
            "steps": [s.to_dict() for s in self.steps],
            "vector_specs": [v.to_dict() for v in self.vector_specs],
            "equation_patterns": list(self.equation_patterns),
            "equation_required_tokens": list(self.equation_required_tokens),
            "buggy_rules": [b.to_dict() for b in self.buggy_rules],
        }
        if self.scenario:
            d["scenario"] = self.scenario
        if self.facts:
            d["facts"] = list(self.facts)
        if self.symbol_map:
            d["symbol_map"] = dict(self.symbol_map)
        if self.stages:
            d["stages"] = [s.to_dict() for s in self.stages]
        if self.required_tools:
            d["required_tools"] = list(self.required_tools)
        if self.i18n:
            d["i18n"] = self.i18n
        return d

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "ProblemData":
        raw_i18n = data.get("i18n", {})
        raw_facts = data.get("facts", [])
        raw_symbol_map = data.get("symbol_map", {})
        raw_stages = data.get("stages", [])
        raw_required_tools = data.get("required_tools", [])
        return cls(
            id=str(data["id"]),
            subject=str(data.get("subject", "physics")).strip().lower() or "physics",
            title=str(data["title"]),
            topic=str(data.get("topic", "Mechanics")),
            difficulty=str(data.get("difficulty", "Basic")),
            statement=str(data["statement"]),
            intro=str(data.get("intro", "")),
            givens=[GivenData.from_dict(g) for g in data.get("givens", [])],
            target=str(data["target"]),
            unit=str(data.get("unit", "")),
            answer=float(data["answer"]),
            tolerance=float(data.get("tolerance", 0.05)),
            steps=[StepSpec.from_dict(s) for s in data.get("steps", [])],
            vector_specs=[VectorSpec.from_dict(v) for v in data.get("vector_specs", [])],
            equation_patterns=[str(p) for p in data.get("equation_patterns", [])],
            equation_required_tokens=[
                str(t) for t in data.get("equation_required_tokens", [])
            ],
            buggy_rules=[
                BuggyRuleSpec.from_dict(b) for b in data.get("buggy_rules", [])
            ],
            scenario=str(data["scenario"]) if data.get("scenario") else None,
            facts=[str(f) for f in raw_facts] if isinstance(raw_facts, list) else [],
            symbol_map=(
                {str(k): str(v) for k, v in raw_symbol_map.items()}
                if isinstance(raw_symbol_map, dict)
                else {}
            ),
            stages=(
                [StageSpec.from_dict(s) for s in raw_stages]
                if isinstance(raw_stages, list)
                else []
            ),
            required_tools=(
                [str(t) for t in raw_required_tools]
                if isinstance(raw_required_tools, list)
                else []
            ),
            i18n=dict(raw_i18n) if isinstance(raw_i18n, dict) else {},
        )


# --------------------------------------------------------------------------
# Các Entry người học tạo trên Workbench (gửi qua ITutorService)
# --------------------------------------------------------------------------

@dataclass
class VectorEntry:
    entry_id: str
    label: str
    dx: float
    dy: float
    quantity_kind: str = QuantityKind.FORCE.value
    body: str = "block"
    z_axis: bool = False
    z_dir: str = "out"  # "out" (+z, ⊙) | "in" (-z, ⊗)

    @property
    def magnitude(self) -> float:
        return math.hypot(self.dx, self.dy)

    @property
    def math_angle_deg(self) -> float:
        """Góc theo hệ tọa độ toán học chuẩn (Ox sang phải = 0°, Oy lên trên = 90°)."""
        deg = math.degrees(math.atan2(-self.dy, self.dx))
        return deg % 360.0


@dataclass
class AxesEntry:
    entry_id: str
    angle_deg: float = 0.0
    x_label: str = "x"
    y_label: str = "y"


@dataclass
class VariableEntry:
    entry_id: str
    symbol: str
    description: str = ""
    value: Optional[str] = None
    unit: str = ""
    is_given: bool = False


@dataclass
class EquationEntry:
    entry_id: str
    line_no: int
    raw_text: str


@dataclass
class WorkspaceState:
    """Trạng thái đầy đủ của workspace để lưu/khôi phục theo bài (schema v2.0)."""

    schema_version: str = "2.0"
    items: List[Dict[str, Any]] = field(default_factory=list)
    equations: List[str] = field(default_factory=list)
    variables: List[Dict[str, Any]] = field(default_factory=list)
    answer_text: str = ""
    stage_id: str = ""
    task_states: Dict[str, str] = field(default_factory=dict)
    hint_levels: Dict[str, int] = field(default_factory=dict)

    def has_content(self) -> bool:
        return bool(
            self.items
            or any(eq.strip() for eq in self.equations)
            or self.variables
            or self.answer_text.strip()
            or self.task_states
        )


@dataclass
class WorkspaceSnapshot:
    """Ảnh chụp toàn bộ trạng thái làm bài (dùng cho chế độ Manual Check)."""

    vectors: List[VectorEntry] = field(default_factory=list)
    axes: List[AxesEntry] = field(default_factory=list)
    variables: List[VariableEntry] = field(default_factory=list)
    equations: List[EquationEntry] = field(default_factory=list)
    answer_text: str = ""
    answer_unit: str = ""

    def fingerprint(self) -> tuple:
        """Chữ ký chuẩn hóa của bài làm để nhận diện lần bấm Kiểm tra trùng đầu vào."""
        vecs = tuple(
            sorted(
                (
                    v.label.strip(),
                    round(v.dx, 1),
                    round(v.dy, 1),
                    v.quantity_kind,
                    v.body.strip(),
                    v.z_axis,
                    v.z_dir,
                )
                for v in self.vectors
            )
        )
        axes = tuple(
            sorted(
                (round(a.angle_deg, 1), a.x_label.strip(), a.y_label.strip())
                for a in self.axes
            )
        )
        vars_ = tuple(
            sorted(
                (
                    v.symbol.strip(),
                    (v.value or "").strip(),
                    v.unit.strip(),
                    v.is_given,
                )
                for v in self.variables
            )
        )
        eqs = tuple(
            (e.line_no, e.raw_text.strip())
            for e in self.equations
            if e.raw_text.strip()
        )
        return (vecs, axes, vars_, eqs, self.answer_text.strip(), self.answer_unit.strip())


# --------------------------------------------------------------------------
# Chuẩn hóa biểu thức & kiểm tra cơ bản
# --------------------------------------------------------------------------

def norm_label(text: str) -> str:
    return (text or "").strip().lower().replace(" ", "").replace("_", "")


def norm_equation(text: str) -> str:
    s = (text or "").strip().lower()
    for old, new in (
        ("α", "alpha"),
        ("β", "beta"),
        ("θ", "theta"),
        ("×", "*"),
        ("·", "*"),
        ("⋅", "*"),
        ("−", "-"),
        ("–", "-"),
        ("²", "^2"),
        (" ", ""),
    ):
        s = s.replace(old, new)
    return s


def angle_diff_deg(a: float, b: float) -> float:
    d = abs((a - b) % 360.0)
    return min(d, 360.0 - d)


def vector_matches_spec(vec: VectorEntry, spec: VectorSpec) -> bool:
    if norm_label(vec.label) != norm_label(spec.label):
        return False
    if vec.magnitude < spec.min_mag:
        return False
    direction = (spec.direction or "any").lower()
    if direction == "any":
        return True
    if direction == "right":
        return vec.dx > 0 and abs(vec.dx) >= abs(vec.dy)
    if direction == "left":
        return vec.dx < 0 and abs(vec.dx) >= abs(vec.dy)
    if direction == "up":
        return vec.dy < 0 and abs(vec.dy) > abs(vec.dx)
    if direction == "down":
        return vec.dy > 0 and abs(vec.dy) > abs(vec.dx)
    if direction == "angle" and spec.angle_deg is not None:
        return angle_diff_deg(vec.math_angle_deg, spec.angle_deg) <= spec.angle_tolerance
    return True


def parse_number(text: str) -> Optional[float]:
    cleaned = (text or "").strip().replace(",", ".")
    if not cleaned:
        return None
    try:
        return float(cleaned)
    except ValueError:
        return None


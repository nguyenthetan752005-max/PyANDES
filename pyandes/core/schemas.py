# -*- coding: utf-8 -*-
"""Mô hình dữ liệu (Schemas) chuẩn cho bài tập JSON và các thao tác trên Workbench.

Hoàn toàn độc lập với PyQt6 và engine suy luận để tái sử dụng cho UI,
Authoring Tool, Storage (JSON/SQLite) và sau này là CLIPSpy/SymPy.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, List, Optional, Tuple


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


class QuantityKind(str, Enum):
    """Loại đại lượng vectơ vật lý."""

    FORCE = "Lực"
    VELOCITY = "Vận tốc"
    ACCELERATION = "Gia tốc"
    DISPLACEMENT = "Độ dời"
    MOMENTUM = "Động lượng"
    OTHER = "Khác"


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
            quantity_kind=str(data.get("quantity_kind", QuantityKind.FORCE.value)),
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
    """Cấu trúc đầy đủ của 1 bài tập Vật lý lưu ở định dạng JSON mở."""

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
    steps: List[StepSpec] = field(default_factory=list)
    vector_specs: List[VectorSpec] = field(default_factory=list)
    equation_patterns: List[str] = field(default_factory=list)
    equation_required_tokens: List[str] = field(default_factory=list)
    buggy_rules: List[BuggyRuleSpec] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "schema_version": "1.0",
            "id": self.id,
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

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "ProblemData":
        return cls(
            id=str(data["id"]),
            title=str(data["title"]),
            topic=str(data.get("topic", "Cơ học")),
            difficulty=str(data.get("difficulty", "Cơ bản")),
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
    body: str = "vật"
    z_axis: bool = False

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
class WorkspaceSnapshot:
    """Ảnh chụp toàn bộ trạng thái làm bài (dùng cho chế độ Manual Check)."""

    vectors: List[VectorEntry] = field(default_factory=list)
    axes: List[AxesEntry] = field(default_factory=list)
    variables: List[VariableEntry] = field(default_factory=list)
    equations: List[EquationEntry] = field(default_factory=list)
    answer_text: str = ""
    answer_unit: str = ""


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


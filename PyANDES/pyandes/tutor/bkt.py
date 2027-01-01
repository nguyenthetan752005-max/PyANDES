# -*- coding: utf-8 -*-
"""Bayesian Knowledge Tracing (BKT) cho mô hình người học của PyANDES.

Cài đặt gọn mô hình BKT 4 tham số chuẩn (Corbett & Anderson, 1995) thay cho
bộ cập nhật điểm kinh nghiệm trước đây trong `Help/model.cl` của Andes gốc:

- ``p_known``  — P(L0), xác suất tiên nghiệm đã nắm kỹ năng.
- ``p_learn``  — P(T), xác suất học được kỹ năng sau mỗi cơ hội.
- ``p_slip``   — P(S) = P(trả lời sai | đã biết).
- ``p_guess``  — P(G) = P(trả lời đúng | chưa biết).

Mỗi quan sát (đúng/sai) được cập nhật theo định lý Bayes rồi áp dụng bước
chuyển trạng thái học tập. Dùng hint được mô hình hóa như bằng chứng yếu rằng
người học chưa tự làm được bước đó (không áp dụng bước chuyển học tập).

Tham chiếu: VanLehn et al. (Andes); Corbett & Anderson (1995),
"Knowledge Tracing: Modeling the Acquisition of Procedural Knowledge".
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, Optional


def _clamp01(value: float) -> float:
    if value < 0.0:
        return 0.0
    if value > 1.0:
        return 1.0
    return value


@dataclass(frozen=True)
class BKTParams:
    """Bốn tham số BKT (giá trị mặc định hợp lý cho kỹ năng giải bài tập)."""

    p_known: float = 0.30
    p_learn: float = 0.20
    p_slip: float = 0.10
    p_guess: float = 0.20

    def __post_init__(self) -> None:
        for name in ("p_known", "p_learn", "p_slip", "p_guess"):
            value = float(getattr(self, name))
            if not 0.0 < value < 1.0:
                raise ValueError(f"{name} must be strictly between 0 and 1, got {value}")


class BayesianKnowledgeTracing:
    """Mô hình BKT theo từng kỹ năng (skill), cập nhật online từng quan sát."""

    def __init__(self, params: Optional[BKTParams] = None) -> None:
        self.params = params or BKTParams()
        self._mastery: Dict[str, float] = {}

    def reset(self) -> None:
        self._mastery.clear()

    def mastery(self, skill: str) -> float:
        """P(L) hiện tại của kỹ năng (mặc định là xác suất tiên nghiệm)."""
        return self._mastery.get(skill, self.params.p_known)

    def snapshot(self) -> Dict[str, float]:
        """Bản sao P(L) của mọi kỹ năng đã quan sát."""
        return dict(self._mastery)

    def load_snapshot(self, mastery_map: Dict[str, float]) -> None:
        """Nap lai xac suat P(L) da luu tu kho ben vung."""
        self._mastery = {str(k): _clamp01(float(v)) for k, v in mastery_map.items()}

    def posterior(self, p_known: float, correct: bool) -> float:
        """Xác suất hậu nghiệm P(L | quan sát) trước bước chuyển học tập."""
        p = _clamp01(p_known)
        slip = self.params.p_slip
        guess = self.params.p_guess
        if correct:
            numerator = p * (1.0 - slip)
            denominator = numerator + (1.0 - p) * guess
        else:
            numerator = p * slip
            denominator = numerator + (1.0 - p) * (1.0 - guess)
        if denominator <= 0.0:
            return p
        return _clamp01(numerator / denominator)

    def observe(self, skill: str, correct: bool) -> float:
        """Cập nhật P(L) sau một quan sát đúng/sai rồi áp dụng bước học tập."""
        prior = self.mastery(skill)
        post = self.posterior(prior, correct)
        updated = _clamp01(post + (1.0 - post) * self.params.p_learn)
        self._mastery[skill] = updated
        return updated

    def observe_hint(self, skill: str, strength: float = 0.5) -> float:
        """Cập nhật P(L) khi người học xin gợi ý.

        Gợi ý là bằng chứng yếu cho việc chưa tự làm được bước đó. Ta lấy hậu
        nghiệm của một quan sát "sai" rồi nội suy một phần (``strength``) về
        phía hậu nghiệm đó, và **không** áp dụng bước chuyển học tập — vì gợi ý
        chưa phải là cơ hội tự giải thành công.
        """
        prior = self.mastery(skill)
        post = self.posterior(prior, correct=False)
        factor = _clamp01(strength)
        updated = _clamp01(prior + factor * (post - prior))
        self._mastery[skill] = updated
        return updated


class StudentModel:
    """Mô hình kỹ năng sinh viên (ánh xạ `Help/model.cl`) dựa trên BKT.

    Giữ nguyên API cũ (``reset`` / ``record`` / ``record_hint`` / ``snapshot``) để
    các bộ gia sư không phải thay đổi, nhưng giá trị kỹ năng nay là xác suất hậu
    nghiệm của BKT thay vì cập nhật kinh nghiệm thủ công.
    """

    def __init__(self, params: Optional[BKTParams] = None) -> None:
        self._bkt = BayesianKnowledgeTracing(params)

    @property
    def params(self) -> BKTParams:
        return self._bkt.params

    def reset(self) -> None:
        self._bkt.reset()

    def record(self, skill: str, correct: bool) -> float:
        return self._bkt.observe(skill, correct)

    def record_hint(self, skill: str, strength: float = 0.5) -> float:
        return self._bkt.observe_hint(skill, strength)

    def mastery(self, skill: str) -> float:
        return self._bkt.mastery(skill)

    def snapshot(self) -> Dict[str, float]:
        return self._bkt.snapshot()

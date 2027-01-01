# -*- coding: utf-8 -*-
"""Luu tru ben vung Student Model (BKT) va KnowledgeEvidence bang SQLite.

Tach biet khoi `HistoryRepository` (luu diem/lich su phien) de:
- Giu nguyen mastery dai han khi chuyen bai hoac khoi dong lai ung dung.
- Chong cap nhat trung BKT bang khoa chinh `evidence_id`.
- Ho tro 1 profile cuc bo mac dinh ("default") va mo rong nhieu profile sau nay.
"""
from __future__ import annotations

import sqlite3
from contextlib import closing
from pathlib import Path
from typing import Dict, List, Optional

from ..core.schemas import EvidenceType, KnowledgeEvidence


def default_student_db() -> Path:
    return Path(__file__).resolve().parent.parent / "data" / "student_model.db"


class StudentRepository:
    """Kho luu tru trang thai BKT theo nguyen ly va bang chung hoc tap."""

    def __init__(self, db_path: Optional[Path] = None) -> None:
        self.db_path = Path(db_path) if db_path else default_student_db()
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_db()

    def _connect(self):
        return closing(sqlite3.connect(str(self.db_path)))

    def _init_db(self) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS student_principle_state (
                    student_id TEXT NOT NULL,
                    principle_key TEXT NOT NULL,
                    mastery REAL NOT NULL,
                    model_version TEXT NOT NULL DEFAULT 'bkt-1.0',
                    updated_at TEXT NOT NULL,
                    PRIMARY KEY (student_id, principle_key)
                )
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS knowledge_evidence (
                    evidence_id TEXT PRIMARY KEY,
                    student_id TEXT NOT NULL,
                    session_id TEXT NOT NULL,
                    problem_id TEXT NOT NULL,
                    principle_key TEXT NOT NULL,
                    evidence_type TEXT NOT NULL,
                    hint_level INTEGER NOT NULL DEFAULT 0,
                    attempt_count INTEGER NOT NULL DEFAULT 1,
                    timestamp TEXT NOT NULL,
                    source TEXT NOT NULL
                )
                """
            )
            conn.commit()

    def load_mastery(self, student_id: str = "default") -> Dict[str, float]:
        """Nap toan bo xac suat nam vung BKT theo `principle_key` cua mot profile."""
        with self._connect() as conn:
            rows = conn.execute(
                """
                SELECT principle_key, mastery
                FROM student_principle_state
                WHERE student_id = ?
                """,
                (student_id,),
            ).fetchall()
        return {str(k): float(v) for k, v in rows}

    def save_mastery(
        self,
        student_id: str,
        principle_key: str,
        mastery: float,
        updated_at: str,
        model_version: str = "bkt-1.0",
    ) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO student_principle_state (
                    student_id, principle_key, mastery, model_version, updated_at
                ) VALUES (?, ?, ?, ?, ?)
                ON CONFLICT(student_id, principle_key) DO UPDATE SET
                    mastery = excluded.mastery,
                    model_version = excluded.model_version,
                    updated_at = excluded.updated_at
                """,
                (student_id, principle_key, float(mastery), model_version, updated_at),
            )
            conn.commit()

    def record_evidence(self, evidence: KnowledgeEvidence) -> bool:
        """Ghi mot bang chung hoc tap; tra False neu `evidence_id` da ton tai (idempotent)."""
        with self._connect() as conn:
            cur = conn.execute(
                """
                INSERT OR IGNORE INTO knowledge_evidence (
                    evidence_id, student_id, session_id, problem_id,
                    principle_key, evidence_type, hint_level,
                    attempt_count, timestamp, source
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    evidence.evidence_id,
                    evidence.student_id,
                    evidence.session_id,
                    evidence.problem_id,
                    evidence.principle_key,
                    evidence.evidence_type.value,
                    int(evidence.hint_level),
                    int(evidence.attempt_count),
                    evidence.timestamp,
                    evidence.source,
                ),
            )
            conn.commit()
            return cur.rowcount > 0

    def list_evidence(
        self, student_id: str = "default", limit: int = 200
    ) -> List[KnowledgeEvidence]:
        with self._connect() as conn:
            rows = conn.execute(
                """
                SELECT evidence_id, student_id, session_id, problem_id,
                       principle_key, evidence_type, hint_level,
                       attempt_count, timestamp, source
                FROM knowledge_evidence
                WHERE student_id = ?
                ORDER BY timestamp DESC
                LIMIT ?
                """,
                (student_id, int(limit)),
            ).fetchall()
        return [
            KnowledgeEvidence(
                evidence_id=r[0],
                student_id=r[1],
                session_id=r[2],
                problem_id=r[3],
                principle_key=r[4],
                evidence_type=EvidenceType(r[5]),
                hint_level=int(r[6]),
                attempt_count=int(r[7]),
                timestamp=r[8],
                source=r[9],
            )
            for r in rows
        ]

    def clear_student(self, student_id: str = "default") -> None:
        """Xoa du lieu BKT va bang chung cua mot profile cuc bo."""
        with self._connect() as conn:
            conn.execute(
                "DELETE FROM student_principle_state WHERE student_id = ?",
                (student_id,),
            )
            conn.execute(
                "DELETE FROM knowledge_evidence WHERE student_id = ?",
                (student_id,),
            )
            conn.commit()

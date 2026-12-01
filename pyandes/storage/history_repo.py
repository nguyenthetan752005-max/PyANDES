# -*- coding: utf-8 -*-
"""Lưu trữ lịch sử làm bài và tiến trình học tập cục bộ bằng SQLite."""
from __future__ import annotations

import sqlite3
from contextlib import closing
from datetime import datetime
from pathlib import Path
from typing import Dict, List

from ..core.protocol import HistoryRecord


def default_history_db() -> Path:
    return Path(__file__).resolve().parent.parent / "data" / "history.db"


class HistoryRepository:
    def __init__(self, db_path: Path | None = None) -> None:
        self.db_path = Path(db_path) if db_path else default_history_db()
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_db()

    def _connect(self):
        return closing(sqlite3.connect(str(self.db_path)))

    def _init_db(self) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS session_history (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    problem_id TEXT NOT NULL,
                    problem_title TEXT NOT NULL,
                    topic TEXT NOT NULL,
                    timestamp TEXT NOT NULL,
                    elapsed_sec INTEGER NOT NULL,
                    score_percent INTEGER NOT NULL,
                    solved INTEGER NOT NULL,
                    hints_used INTEGER NOT NULL,
                    attempts INTEGER NOT NULL
                )
                """
            )
            conn.commit()

    def add_record(
        self,
        problem_id: str,
        problem_title: str,
        topic: str,
        elapsed_sec: int,
        score_percent: int,
        solved: bool,
        hints_used: int,
        attempts: int,
    ) -> int:
        ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        with self._connect() as conn:
            cur = conn.execute(
                """
                INSERT INTO session_history (
                    problem_id, problem_title, topic, timestamp,
                    elapsed_sec, score_percent, solved, hints_used, attempts
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    problem_id,
                    problem_title,
                    topic,
                    ts,
                    int(elapsed_sec),
                    int(score_percent),
                    1 if solved else 0,
                    int(hints_used),
                    int(attempts),
                ),
            )
            conn.commit()
            return int(cur.lastrowid)

    def list_records(self, limit: int = 100) -> List[HistoryRecord]:
        with self._connect() as conn:
            rows = conn.execute(
                """
                SELECT id, problem_id, problem_title, topic, timestamp,
                       elapsed_sec, score_percent, solved, hints_used, attempts
                FROM session_history
                ORDER BY id DESC
                LIMIT ?
                """,
                (int(limit),),
            ).fetchall()
        return [
            HistoryRecord(
                record_id=r[0],
                problem_id=r[1],
                problem_title=r[2],
                topic=r[3],
                timestamp=r[4],
                elapsed_sec=r[5],
                score_percent=r[6],
                solved=bool(r[7]),
                hints_used=r[8],
                attempts=r[9],
            )
            for r in rows
        ]

    def solved_problem_ids(self) -> set[str]:
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT DISTINCT problem_id FROM session_history WHERE solved = 1"
            ).fetchall()
        return {r[0] for r in rows}

    def topic_averages(self) -> Dict[str, float]:
        with self._connect() as conn:
            rows = conn.execute(
                """
                SELECT topic, AVG(score_percent)
                FROM session_history
                GROUP BY topic
                """
            ).fetchall()
        return {str(r[0]): float(r[1]) / 100.0 for r in rows}

    def clear(self) -> None:
        with self._connect() as conn:
            conn.execute("DELETE FROM session_history")
            conn.commit()

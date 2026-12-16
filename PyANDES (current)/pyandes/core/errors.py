# -*- coding: utf-8 -*-
"""Tầng chuẩn hóa ngoại lệ miền và ghi nhật ký lỗi dùng chung toàn hệ thống (không phụ thuộc Qt)."""
from __future__ import annotations

import traceback
from datetime import datetime
from pathlib import Path
from types import TracebackType
from typing import Optional, Tuple, Type


class PyAndesError(Exception):
    """Lớp nền cho mọi ngoại lệ nghiệp vụ trong PyAndes."""


class ValidationError(PyAndesError):
    """Dữ liệu đầu vào (JSON đề bài, phương trình, đơn vị) không hợp lệ."""


class KnowledgeBaseError(PyAndesError):
    """Lỗi nạp hoặc suy diễn cơ sở tri thức CLIPS."""


class StorageError(PyAndesError):
    """Lỗi đọc/ghi kho bài tập, cài đặt hoặc cơ sở dữ liệu SQLite."""


def default_error_log_path() -> Path:
    return Path(__file__).resolve().parent.parent / "data" / "pyandes_errors.log"


def format_exception_report(
    exc_type: Type[BaseException],
    exc_value: BaseException,
    exc_tb: Optional[TracebackType],
    context: str = "",
) -> Tuple[str, str]:
    """Trả về `(mô_tả_ngắn, toàn_bộ_traceback)` để hiển thị và ghi log."""
    short = f"{exc_type.__name__}: {exc_value}"
    tb_text = "".join(traceback.format_exception(exc_type, exc_value, exc_tb))
    if context:
        tb_text = f"[{context}]\n{tb_text}"
    return short, tb_text


def record_exception(
    exc_type: Type[BaseException],
    exc_value: BaseException,
    exc_tb: Optional[TracebackType],
    log_path: Optional[Path] = None,
    context: str = "",
) -> Tuple[str, str]:
    """Ghi traceback đầy đủ ra tệp log cục bộ (an toàn ngay cả khi đĩa chỉ đọc)."""
    short, tb_text = format_exception_report(exc_type, exc_value, exc_tb, context=context)
    target = Path(log_path) if log_path else default_error_log_path()
    try:
        target.parent.mkdir(parents=True, exist_ok=True)
        stamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        with target.open("a", encoding="utf-8") as fh:
            fh.write(f"\n=== {stamp} ===\n{tb_text}\n")
    except OSError:
        pass
    return short, tb_text


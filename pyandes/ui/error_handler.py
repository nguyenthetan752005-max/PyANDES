# -*- coding: utf-8 -*-
"""Biên xử lý lỗi tập trung cho tầng giao diện PyQt6 (Global Exception Hook).

Mọi ngoại lệ chưa được bắt trong slot/hành động nút bấm của PyQt6 sẽ:
1. Được ghi traceback đầy đủ vào tệp `pyandes_errors.log` qua `core/errors.py`.
2. Hiển thị hộp thoại báo lỗi thân thiện song ngữ kèm nút xem chi tiết thay vì âm thầm sập/treo UI.
"""
from __future__ import annotations

import sys
import threading
from pathlib import Path
from types import TracebackType
from typing import Callable, Optional, Type

from PyQt6.QtCore import QObject, pyqtSignal
from PyQt6.QtWidgets import QApplication, QMessageBox, QWidget

from ..core.errors import default_error_log_path, record_exception
from ..core.i18n import tr


class _UiErrorBridge(QObject):
    """Cầu tín hiệu đưa thông báo lỗi từ mọi luồng về GUI thread an toàn."""

    error_raised = pyqtSignal(str, str)

    def __init__(
        self,
        parent_provider: Optional[Callable[[], Optional[QWidget]]] = None,
        log_path: Optional[Path] = None,
    ) -> None:
        super().__init__()
        self._parent_provider = parent_provider
        self._log_path = Path(log_path) if log_path else default_error_log_path()
        self._showing = False
        self.error_raised.connect(self._show_dialog)

    def _show_dialog(self, short: str, details: str) -> None:
        if self._showing or QApplication.instance() is None:
            return
        self._showing = True
        try:
            parent = self._parent_provider() if self._parent_provider else None
            box = QMessageBox(parent)
            box.setIcon(QMessageBox.Icon.Critical)
            box.setWindowTitle(tr("error.dialog.title"))
            box.setText(tr("error.dialog.body", message=short, log=str(self._log_path)))
            box.setDetailedText(details)
            box.exec()
        finally:
            self._showing = False


_ACTIVE_BRIDGE: Optional[_UiErrorBridge] = None


def handle_unhandled_exception(
    exc_type: Type[BaseException],
    exc_value: BaseException,
    exc_tb: Optional[TracebackType],
    log_path: Optional[Path] = None,
    context: str = "",
) -> None:
    """Ghi nhận lỗi và chuyển tiếp lên hộp thoại UI nếu ứng dụng Qt đang chạy."""
    if issubclass(exc_type, KeyboardInterrupt):
        sys.__excepthook__(exc_type, exc_value, exc_tb)
        return
    short, tb_text = record_exception(
        exc_type, exc_value, exc_tb, log_path=log_path, context=context
    )
    sys.__excepthook__(exc_type, exc_value, exc_tb)
    if _ACTIVE_BRIDGE is not None and QApplication.instance() is not None:
        _ACTIVE_BRIDGE.error_raised.emit(short, tb_text)


def install_global_exception_hook(
    parent_provider: Optional[Callable[[], Optional[QWidget]]] = None,
    log_path: Optional[Path] = None,
) -> _UiErrorBridge:
    """Cài đặt móc bắt lỗi toàn cục tại điểm khởi chạy ứng dụng (`main.py`)."""
    global _ACTIVE_BRIDGE
    resolved_log = Path(log_path) if log_path else default_error_log_path()
    bridge = _UiErrorBridge(parent_provider=parent_provider, log_path=resolved_log)
    _ACTIVE_BRIDGE = bridge

    def _sys_hook(
        exc_type: Type[BaseException],
        exc_value: BaseException,
        exc_tb: Optional[TracebackType],
    ) -> None:
        handle_unhandled_exception(
            exc_type, exc_value, exc_tb, log_path=resolved_log, context="MainThread/QtSlot"
        )

    def _thread_hook(args: threading.ExceptHookArgs) -> None:
        if args.exc_value is not None:
            handle_unhandled_exception(
                args.exc_type,
                args.exc_value,
                args.exc_traceback,
                log_path=resolved_log,
                context=f"Thread:{getattr(args.thread, 'name', 'worker')}",
            )

    sys.excepthook = _sys_hook
    threading.excepthook = _thread_hook
    return bridge


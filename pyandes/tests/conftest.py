# -*- coding: utf-8 -*-
import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest
from PyQt6.QtWidgets import QApplication

_APP_REF = None


@pytest.fixture(scope="session")
def qapp():
    """Giữ duy nhất 1 QApplication PyQt6 sống suốt phiên pytest (tránh hủy/tạo lại QApplication)."""
    global _APP_REF
    app = QApplication.instance()
    if app is None:
        app = QApplication([])
    _APP_REF = app
    return app

# -*- coding: utf-8 -*-
"""Dịch tự động các hộp thoại và menu gốc của Qt (QColorDialog, QInputDialog, Cut/Copy/Paste...).

Học hỏi từ `PyPAKMA_2/util/qt_builtin_translations.py`, cài đặt gọn nhẹ bằng
`QTranslator` để tự bật khi ngôn ngữ là Tiếng Việt và tự gỡ khi chuyển sang English.
"""
from __future__ import annotations

from PyQt6.QtCore import QCoreApplication, QTranslator

_VI_QT_STRINGS = {
    # Nút chuẩn hộp thoại
    "OK": "Đồng ý",
    "&OK": "Đồng ý",
    "Cancel": "Hủy",
    "&Cancel": "Hủy",
    "Close": "Đóng",
    "&Close": "Đóng",
    "Yes": "Có",
    "&Yes": "Có",
    "No": "Không",
    "&No": "Không",
    "Apply": "Áp dụng",
    "Reset": "Đặt lại",
    "Restore Defaults": "Khôi phục mặc định",
    # QColorDialog
    "Select Color": "Chọn màu",
    "&Basic colors": "Màu cơ bản",
    "&Custom colors": "Màu tùy chỉnh",
    "&Add to Custom Colors": "Thêm vào màu tùy chỉnh",
    "&Pick Screen Color": "Lấy màu trên màn hình",
    "Hu&e:": "Sắc độ:",
    "&Sat:": "Độ bão hòa:",
    "&Val:": "Độ sáng:",
    "&Red:": "Đỏ:",
    "&Green:": "Lục:",
    "&Blue:": "Lam:",
    "A&lpha channel:": "Độ mờ (Alpha):",
    "&HTML:": "Mã HTML:",
    # Menu chuột phải QLineEdit / QTextEdit
    "&Undo": "Hoàn tác",
    "&Redo": "Làm lại",
    "Cu&t": "Cắt",
    "&Copy": "Sao chép",
    "&Paste": "Dán",
    "Delete": "Xoá",
    "Select All": "Chọn tất cả",
}


class QtBuiltinTranslator(QTranslator):
    """QTranslator gọn nhẹ tra bảng từ điển Việt hóa cho các chuỗi gốc của Qt."""

    def translate(self, context, source_text, disambiguation=None, n=-1):
        if not source_text:
            return ""
        return _VI_QT_STRINGS.get(source_text, "")


_ACTIVE_TRANSLATOR: QtBuiltinTranslator | None = None


def apply_qt_builtin_language(lang: str) -> None:
    """Cài QtBuiltinTranslator khi chọn 'vi', gỡ khi chuyển sang 'en'."""
    global _ACTIVE_TRANSLATOR
    app = QCoreApplication.instance()
    if app is None:
        return

    if _ACTIVE_TRANSLATOR is not None:
        try:
            app.removeTranslator(_ACTIVE_TRANSLATOR)
        except RuntimeError:
            pass
        _ACTIVE_TRANSLATOR = None

    if (lang or "").lower() == "vi":
        tr_obj = QtBuiltinTranslator(app)
        app.installTranslator(tr_obj)
        _ACTIVE_TRANSLATOR = tr_obj

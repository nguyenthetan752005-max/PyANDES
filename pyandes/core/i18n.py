# -*- coding: utf-8 -*-
"""Hệ thống quản lý chuỗi đa ngôn ngữ (i18n) thuần Python dựa trên file JSON.

Thiết kế:
- Toàn bộ chuỗi giao diện nằm trong `pyandes/data/i18n/vi.json` và `en.json`.
- Tra cứu O(1) trong bộ nhớ qua `tr(key, **kwargs)` với fallback 3 tầng:
  `ngôn ngữ hiện tại -> vi -> en -> key gốc`.
- Hỗ trợ đăng ký listener (hot-switch) để đổi Anh ↔ Việt tức thời mà không
  cần khởi động lại ứng dụng.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Callable, Dict, List

SUPPORTED_LANGUAGES: Dict[str, str] = {
    "vi": "Tiếng Việt",
    "en": "English",
}


def default_i18n_dir() -> Path:
    return Path(__file__).resolve().parent.parent / "data" / "i18n"


class I18nManager:
    def __init__(self, directory: Path | None = None, default_lang: str = "vi") -> None:
        self.directory = Path(directory) if directory else default_i18n_dir()
        self._catalogs: Dict[str, Dict[str, str]] = {}
        self._listeners: List[Callable[[str], None]] = []
        self._lang: str = default_lang
        self.reload()
        if default_lang in self._catalogs:
            self._lang = default_lang
        elif self._catalogs:
            self._lang = next(iter(self._catalogs))

    def reload(self) -> None:
        self._catalogs.clear()
        if not self.directory.is_dir():
            return
        for path in sorted(self.directory.glob("*.json")):
            try:
                data = json.loads(path.read_text(encoding="utf-8"))
                if isinstance(data, dict):
                    self._catalogs[path.stem.lower()] = {
                        str(k): str(v) for k, v in data.items()
                    }
            except Exception:
                continue

    def language(self) -> str:
        return self._lang

    def available_languages(self) -> Dict[str, str]:
        out: Dict[str, str] = {}
        for code, name in SUPPORTED_LANGUAGES.items():
            if code in self._catalogs:
                out[code] = name
        for code in self._catalogs:
            out.setdefault(code, code.upper())
        return out

    def set_language(self, lang: str) -> bool:
        code = (lang or "").strip().lower()
        if code not in self._catalogs:
            return False
        if code != self._lang:
            self._lang = code
            for cb in list(self._listeners):
                try:
                    cb(code)
                except Exception:
                    continue
        return True

    def subscribe(self, callback: Callable[[str], None]) -> None:
        if callback not in self._listeners:
            self._listeners.append(callback)

    def unsubscribe(self, callback: Callable[[str], None]) -> None:
        if callback in self._listeners:
            self._listeners.remove(callback)

    def tr(self, key: str, **kwargs) -> str:
        text = (
            self._catalogs.get(self._lang, {}).get(key)
            or self._catalogs.get("vi", {}).get(key)
            or self._catalogs.get("en", {}).get(key)
            or key
        )
        if kwargs:
            try:
                return text.format(**kwargs)
            except Exception:
                return text
        return text


# Instance toàn cục dùng chung cho toàn ứng dụng
i18n = I18nManager()


def tr(key: str, **kwargs) -> str:
    return i18n.tr(key, **kwargs)


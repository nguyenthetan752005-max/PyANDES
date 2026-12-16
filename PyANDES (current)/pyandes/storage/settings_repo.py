# -*- coding: utf-8 -*-
"""Lưu trữ cấu hình toàn hệ thống PyAndes vào tệp JSON cục bộ (`data/settings.json`)."""
from __future__ import annotations

import json
from pathlib import Path

from ..core.schemas import CheckMode
from ..core.options import AppOptions


def default_settings_path() -> Path:
    return Path(__file__).resolve().parent.parent / "data" / "settings.json"


class SettingsRepository:
    def __init__(self, path: Path | None = None) -> None:
        self.path = Path(path) if path else default_settings_path()

    def load(self) -> AppOptions:
        defaults = AppOptions()
        if not self.path.exists():
            return defaults
        try:
            raw = json.loads(self.path.read_text(encoding="utf-8"))
        except Exception:
            return defaults

        mode_str = str(raw.get("check_mode", defaults.check_mode.value)).lower()
        mode = (
            CheckMode.INSTANT
            if mode_str == CheckMode.INSTANT.value
            else CheckMode.MANUAL
        )
        return AppOptions(
            language=str(raw.get("language", defaults.language)).lower(),
            check_mode=mode,
            auto_open_vector_dialog=bool(
                raw.get("auto_open_vector_dialog", defaults.auto_open_vector_dialog)
            ),
            z_axis_vector=bool(raw.get("z_axis_vector", defaults.z_axis_vector)),
            angle_snap=int(raw.get("angle_snap", defaults.angle_snap)),
            show_grid=bool(raw.get("show_grid", defaults.show_grid)),
            show_timer=bool(raw.get("show_timer", defaults.show_timer)),
            font_size=int(raw.get("font_size", defaults.font_size)),
            color_unknown=str(raw.get("color_unknown", defaults.color_unknown)),
            color_correct=str(raw.get("color_correct", defaults.color_correct)),
            color_incorrect=str(raw.get("color_incorrect", defaults.color_incorrect)),
            window_geometry=str(raw.get("window_geometry", defaults.window_geometry)),
            right_splitter_state=str(
                raw.get("right_splitter_state", defaults.right_splitter_state)
            ),
            last_problem_id=str(raw.get("last_problem_id", defaults.last_problem_id)),
            subject_filter=str(raw.get("subject_filter", defaults.subject_filter)),
        )

    def save(self, options: AppOptions) -> Path:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        payload = {
            "language": options.language,
            "check_mode": options.check_mode.value,
            "auto_open_vector_dialog": options.auto_open_vector_dialog,
            "z_axis_vector": options.z_axis_vector,
            "angle_snap": options.angle_snap,
            "show_grid": options.show_grid,
            "show_timer": options.show_timer,
            "font_size": options.font_size,
            "color_unknown": options.color_unknown,
            "color_correct": options.color_correct,
            "color_incorrect": options.color_incorrect,
            "window_geometry": options.window_geometry,
            "right_splitter_state": options.right_splitter_state,
            "last_problem_id": options.last_problem_id,
            "subject_filter": options.subject_filter,
        }
        self.path.write_text(
            json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
        return self.path


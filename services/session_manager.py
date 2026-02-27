"""Stroke session recording and playback via JSON."""

import json
import os
import time
from typing import Any, Dict, List
from core.logger import get_logger

log = get_logger("session")


class SessionManager:
    """Records drawing strokes with timestamps and exports/imports them as JSON."""

    def __init__(self) -> None:
        self.is_recording: bool = False
        self.strokes: List[Dict[str, Any]] = []
        self._start_time: float = 0.0

    def start(self) -> None:
        self.is_recording = True
        self.strokes = []
        self._start_time = time.time()
        log.info("Recording started")

    def stop(self) -> None:
        self.is_recording = False
        log.info("Recording stopped (%d points)", len(self.strokes))

    def record(self, x: int, y: int, color: tuple, thickness: int) -> None:
        if not self.is_recording:
            return
        self.strokes.append({
            "x": x, "y": y,
            "color": list(color),
            "thickness": thickness,
            "t": round(time.time() - self._start_time, 4),
        })

    def export(self, output_dir: str = ".") -> str:
        if not self.strokes:
            return ""
        os.makedirs(output_dir, exist_ok=True)
        path = os.path.join(output_dir, f"session_{time.strftime('%Y%m%d_%H%M%S')}.json")
        with open(path, "w") as f:
            json.dump(self.strokes, f)
        log.info("Session exported to %s", path)
        return path

    def load(self, path: str) -> bool:
        if not os.path.exists(path):
            log.error("File not found: %s", path)
            return False
        with open(path, "r") as f:
            self.strokes = json.load(f)
        log.info("Loaded session (%d points)", len(self.strokes))
        return True

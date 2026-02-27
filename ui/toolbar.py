"""Toolbar: two-row, 12-button layout with 800 ms hover-to-trigger."""

import time
from typing import Callable, Dict, List, Optional, Tuple
import cv2
import numpy as np
from core.config import CONFIG, Color
from core.logger import get_logger
from ui.button import Button

log = get_logger("toolbar")

# ── Tooltip map ──
TOOLTIPS: Dict[str, str] = {
    "BLUE": "Blue pen",
    "RED": "Red pen",
    "GREEN": "Green pen",
    "YELLOW": "Yellow pen",
    "ERASER": "Eraser tool",
    "OCR": "AI Text Recognition",
    "CLEAR": "Clear current canvas",
    "SLIDE+": "Add new slide",
    "PREV": "Previous slide",
    "NEXT": "Next slide",
    "PDF": "Export PDF",
    "PNG": "Capture PNG",
    "SVG": "Vector SVG Export",
}


def build_buttons(frame_width: int, callbacks: Dict[str, Callable[[], None]]) -> List[Button]:
    """Create the 12 toolbar buttons arranged in two rows of 6."""
    cols = 7
    bw = frame_width // cols
    rh = CONFIG.toolbar_row_height

    row1 = [
        ("BLUE", Color.BLUE), ("RED", Color.RED), ("GREEN", Color.GREEN),
        ("YELLOW", Color.YELLOW), ("ERASER", (80, 80, 80)), ("OCR", (0, 180, 180)),
        ("CLEAR", (100, 100, 100))
    ]
    row2 = [
        ("PREV", (80, 150, 80)), ("NEXT", (80, 80, 150)), ("SLIDE+", (150, 80, 80)),
        ("PDF", (120, 120, 40)), ("PNG", (140, 100, 40)), ("SVG", (40, 140, 140)),
        ("HELP", (100, 40, 150))
    ]

    buttons: List[Button] = []
    for i, (label, color) in enumerate(row1):
        x2 = (i + 1) * bw if i < cols - 1 else frame_width
        buttons.append(Button(
            label=label, x1=i * bw, y1=0, x2=x2, y2=rh,
            color=color, tooltip=TOOLTIPS.get(label, ""),
            callback=callbacks.get(label),
        ))
    for i, (label, color) in enumerate(row2):
        x2 = (i + 1) * bw if i < cols - 1 else frame_width
        buttons.append(Button(
            label=label, x1=i * bw, y1=rh, x2=x2, y2=rh * 2,
            color=color, tooltip=TOOLTIPS.get(label, ""),
            callback=callbacks.get(label),
        ))
    return buttons


class Toolbar:
    """Manages the hover-to-trigger interaction for the button bar."""

    def __init__(self, frame_width: int, callbacks: Dict[str, Callable[[], None]]) -> None:
        self.buttons = build_buttons(frame_width, callbacks)
        self._hovered: Optional[str] = None
        self._hover_start: float = 0.0
        self._cooldown_until: float = 0.0

    @property
    def hover_progress(self) -> float:
        if self._hovered is None:
            return 0.0
        return min(1.0, (time.time() - self._hover_start) / CONFIG.hover_trigger_seconds)

    @property
    def hovered_label(self) -> Optional[str]:
        return self._hovered

    def hit_test(self, x: int, y: int) -> Optional[Button]:
        if y > CONFIG.toolbar_height:
            return None
        for btn in self.buttons:
            if btn.x1 <= x < btn.x2 and btn.y1 <= y < btn.y2:
                return btn
        return None

    def update(self, x: int, y: int) -> Optional[Button]:
        """Call each frame with fingertip position. Returns the activated Button (or None)."""
        now = time.time()
        btn = self.hit_test(x, y)

        if btn is None:
            self._hovered = None
            return None

        if btn.label != self._hovered:
            self._hovered = btn.label
            self._hover_start = now
            return None

        elapsed = now - self._hover_start
        if elapsed >= CONFIG.hover_trigger_seconds and now >= self._cooldown_until:
            self._cooldown_until = now + CONFIG.hover_cooldown_seconds
            self._hovered = None
            if btn.callback:
                btn.callback()
            return btn

        return None

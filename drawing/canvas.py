"""Canvas buffer management — pixel storage, undo, bbox, merge."""

from typing import List, Optional, Tuple
import cv2
import numpy as np
from core.config import CONFIG, Color
from core.logger import get_logger

log = get_logger("canvas")


class Canvas:
    """Manages the drawing surface, undo stack, and frame compositing."""

    UNDO_LIMIT = 10

    def __init__(self, width: int = 640, height: int = 480) -> None:
        self.width = width
        self.height = height
        self.buffer = np.zeros((height, width, 3), np.uint8)
        self._undo_stack: List[np.ndarray] = []

    def resize(self, width: int, height: int) -> None:
        """Resize canvas to match a new frame size (if changed)."""
        if width != self.width or height != self.height:
            self.width, self.height = width, height
            self.buffer = np.zeros((height, width, 3), np.uint8)
            self._undo_stack.clear()
            log.info("Canvas resized to %dx%d", width, height)

    def push_undo(self) -> None:
        """Snapshot current buffer for undo."""
        if len(self._undo_stack) >= self.UNDO_LIMIT:
            self._undo_stack.pop(0)
        self._undo_stack.append(self.buffer.copy())

    def undo(self) -> bool:
        """Revert to the previous snapshot. Returns True if successful."""
        if self._undo_stack:
            self.buffer = self._undo_stack.pop()
            return True
        return False

    def clear(self) -> None:
        """Wipe the canvas."""
        self.buffer = np.zeros((self.height, self.width, 3), np.uint8)

    def get_bbox(self) -> Optional[Tuple[int, int, int, int]]:
        """Return (x, y, w, h) bounding box of non-black pixels, or None."""
        gray = cv2.cvtColor(self.buffer, cv2.COLOR_BGR2GRAY)
        coords = cv2.findNonZero(gray)
        if coords is not None:
            return cv2.boundingRect(coords)
        return None

    def merge_onto_frame(self, frame: np.ndarray) -> np.ndarray:
        """Composite canvas strokes over the webcam frame."""
        gray = cv2.cvtColor(self.buffer, cv2.COLOR_BGR2GRAY)
        _, mask = cv2.threshold(gray, 1, 255, cv2.THRESH_BINARY)
        mask_inv = cv2.bitwise_not(mask)
        bg = cv2.bitwise_and(frame, frame, mask=mask_inv)
        fg = cv2.bitwise_and(frame, frame, mask=mask)
        blended = cv2.addWeighted(fg, 0.4, self.buffer, 0.6, 0)
        return cv2.add(bg, blended)

    def get_paint_view(self) -> np.ndarray:
        """Return a white-background version of the canvas for the Paint window."""
        white = np.ones_like(self.buffer) * 255
        gray = cv2.cvtColor(self.buffer, cv2.COLOR_BGR2GRAY)
        _, mask = cv2.threshold(gray, 1, 255, cv2.THRESH_BINARY)
        mask_inv = cv2.bitwise_not(mask)
        bg = cv2.bitwise_and(white, white, mask=mask_inv)
        fg = cv2.bitwise_and(self.buffer, self.buffer, mask=mask)
        return cv2.add(bg, fg)

    def snapshot(self) -> np.ndarray:
        """Return a copy of the current buffer."""
        return self.buffer.copy()

"""Camera capture abstraction with error recovery."""

import cv2
import numpy as np
from core.logger import get_logger

log = get_logger("camera")


class Camera:
    """Wraps cv2.VideoCapture with clean lifecycle and automatic recovery."""

    MAX_RETRIES = 5

    def __init__(self, index: int = 0) -> None:
        self._index = index
        self._cap = self._open(index)
        self._fail_count = 0
        log.info("Camera opened (index=%d)", index)

    def _open(self, index: int) -> cv2.VideoCapture:
        cap = cv2.VideoCapture(index)
        if not cap.isOpened():
            raise RuntimeError(f"Cannot open camera at index {index}")
        return cap

    def read(self) -> np.ndarray:
        """Return the next BGR frame (flipped horizontally). Auto-recovers on failure."""
        ok, frame = self._cap.read()
        if not ok:
            self._fail_count += 1
            log.warning("Frame read failed (%d/%d)", self._fail_count, self.MAX_RETRIES)
            if self._fail_count >= self.MAX_RETRIES:
                log.error("Camera unrecoverable after %d failures — attempting reconnect", self.MAX_RETRIES)
                self._recover()
            # Return a black frame to keep the loop alive
            w, h = self.frame_size
            return np.zeros((h or 480, w or 640, 3), np.uint8)
        self._fail_count = 0
        return cv2.flip(frame, 1)

    def _recover(self) -> None:
        """Release and re-open the camera."""
        try:
            self._cap.release()
            self._cap = self._open(self._index)
            self._fail_count = 0
            log.info("Camera recovered successfully")
        except Exception as exc:
            log.error("Camera recovery failed: %s", exc)

    @property
    def frame_size(self) -> tuple:
        w = int(self._cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        h = int(self._cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        return w, h

    def release(self) -> None:
        if self._cap.isOpened():
            self._cap.release()
            log.info("Camera released")

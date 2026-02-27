"""Gesture classification from hand landmarks — pure logic, no MediaPipe dependency."""

from collections import deque, Counter
from typing import List, Optional


TIP_IDS = [4, 8, 12, 16, 20]


def fingers_up(lm: List[List[int]]) -> List[int]:
    """Return a 5-element list (thumb..pinky) with 1=up, 0=down."""
    if len(lm) < 21:
        return [0, 0, 0, 0, 0]
    result = []
    # Thumb — compare x (works for right-hand-mirrored view)
    result.append(1 if lm[4][1] < lm[3][1] else 0)
    # Index, middle, ring, pinky — compare y (lower y = higher on screen)
    for tip_id in [8, 12, 16, 20]:
        result.append(1 if lm[tip_id][2] < lm[tip_id - 2][2] else 0)
    return result


def classify(lm: List[List[int]]) -> str:
    """Classify a gesture from landmark positions. Returns gesture name string."""
    if len(lm) < 21:
        return "NONE"

    fup = fingers_up(lm)
    total = sum(fup)

    if total == 0:
        return "FIST"
    if total == 1 and fup[1] == 1:
        return "DRAW"
    if total == 2 and fup[1] == 1 and fup[2] == 1:
        return "PAUSE"
    if total == 2 and fup[0] == 1 and fup[1] == 1:
        return "RECOGNIZE"
    if total == 3 and fup[1] == 1 and fup[2] == 1 and fup[3] == 1:
        return "INCREASE_BRUSH"
    if total == 2 and fup[1] == 1 and fup[3] == 1:
        return "DECREASE_BRUSH"
    if total == 4:
        return "FINGERS_4"
    if total == 5:
        return "CLEAR"
    if total == 2 and fup[0] == 1 and fup[4] == 1:
        return "LOCK"
    return "NONE"


class GestureStabiliser:
    """5-frame majority-vote buffer to prevent gesture flicker."""

    def __init__(self, window: int = 5) -> None:
        self._buffer: deque = deque(maxlen=window)
        self.gesture = "NONE"

    def update(self, lm: List[List[int]]) -> str:
        raw = classify(lm)
        self._buffer.append(raw)
        if self._buffer:
            most_common = Counter(self._buffer).most_common(1)[0][0]
            self.gesture = most_common
        return self.gesture

    def reset(self) -> None:
        self._buffer.clear()
        self.gesture = "NONE"

"""Button dataclass for the toolbar."""

from dataclasses import dataclass
from typing import Callable, Optional, Tuple


@dataclass
class Button:
    """A single toolbar button with visual and interaction properties."""
    label: str
    x1: int
    y1: int
    x2: int
    y2: int
    color: Tuple[int, int, int]
    tooltip: str = ""
    callback: Optional[Callable[[], None]] = None

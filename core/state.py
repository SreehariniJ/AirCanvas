"""Application state machine."""

from enum import Enum, auto
from core.logger import get_logger

log = get_logger("state")


class AppState(Enum):
    """Finite states the application can be in."""
    IDLE = auto()
    DRAWING = auto()
    SELECTING_TOOL = auto()
    RECOGNIZING = auto()
    SLIDE_NAVIGATION = auto()


class StateManager:
    """Tracks the current application state and validates transitions."""

    def __init__(self) -> None:
        self._state = AppState.IDLE

    @property
    def state(self) -> AppState:
        return self._state

    def transition(self, new_state: AppState) -> None:
        """Move to *new_state*, logging the change."""
        if new_state != self._state:
            log.debug("State: %s -> %s", self._state.name, new_state.name)
            self._state = new_state

    def is_drawing(self) -> bool:
        return self._state == AppState.DRAWING

    def is_idle(self) -> bool:
        return self._state == AppState.IDLE

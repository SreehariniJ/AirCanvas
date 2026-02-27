"""Lightweight event bus for decoupled inter-module communication."""

from typing import Any, Callable, Dict, List


class EventBus:
    """Publish-subscribe event system. Modules never import each other directly."""

    def __init__(self) -> None:
        self._listeners: Dict[str, List[Callable[..., None]]] = {}

    def subscribe(self, event: str, callback: Callable[..., None]) -> None:
        """Register *callback* to be invoked when *event* is emitted."""
        self._listeners.setdefault(event, []).append(callback)

    def emit(self, event: str, **kwargs: Any) -> None:
        """Fire *event*, passing **kwargs to every registered listener."""
        for cb in self._listeners.get(event, []):
            cb(**kwargs)


# ── Well-known event names ──
class Events:
    """Constants for event names used throughout the application."""
    COLOR_CHANGED = "color_changed"
    TOOL_SELECTED = "tool_selected"
    CANVAS_CLEARED = "canvas_cleared"
    RECOGNITION_REQUESTED = "recognition_requested"
    RECOGNITION_RESULT = "recognition_result"
    SLIDE_CHANGED = "slide_changed"
    SLIDE_CREATED = "slide_created"
    EXPORT_REQUESTED = "export_requested"
    AUTOCOMPLETE_ACCEPTED = "autocomplete_accepted"
    NEW_FILE = "new_file"
    STATE_CHANGED = "state_changed"

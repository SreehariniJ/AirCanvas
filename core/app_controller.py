"""Application controller — owns the main loop, multi-hand collaboration, auto-save."""

import os
import time
import cv2
import numpy as np
from typing import List, Optional

from core.config import CONFIG, Color
from core.events import EventBus, Events
from core.state import AppState, StateManager
from core.logger import get_logger

from vision.camera import Camera
from vision.hand_tracker import HandTracker
from vision.gesture_classifier import GestureStabiliser, classify

from drawing.engine import DrawingEngine
from ai.recognition_engine import RecognitionEngine, RecognitionMode
from ai.autocompleter import AutoCompleter
from slides.slide_manager import SlideManager
from ui.toolbar import Toolbar
from ui.renderer import draw_toolbar, draw_hand_hud, draw_status_msg, trigger_flash
from services.cloud_manager import CloudManager
from services.session_manager import SessionManager

log = get_logger("controller")


class AppController:
    """Central controller: multi-hand collaboration, auto-save, clean main loop."""

    def __init__(self) -> None:
        self.bus = EventBus()
        self.state = StateManager()

        # Modules created in run() after camera size is known
        self.camera: Camera = None  # type: ignore[assignment]
        self.tracker: HandTracker = None  # type: ignore[assignment]
        self.drawing: DrawingEngine = None  # type: ignore[assignment]
        self.slides: SlideManager = None  # type: ignore[assignment]
        self.toolbar: Toolbar = None  # type: ignore[assignment]
        self.cloud = CloudManager()

        # Per-hand gesture stabilisers
        self._gestures = [GestureStabiliser() for _ in range(CONFIG.max_hands)]
        self._hand_gestures: List[str] = [""] * CONFIG.max_hands

        self.recogniser = RecognitionEngine()
        self.completer = AutoCompleter()
        self.session = SessionManager()

        self._recognised_text: str = ""
        self._suggestions: list = []
        self._recognition_mode = RecognitionMode.OCR
        self._fps: float = 0.0
        self._prev_time: float = 0.0
        self._last_autosave: float = 0.0
        self._last_gesture: str = ""
        self.is_locked: bool = False
        self._lock_time: float = 0.0
        self._last_frame: Optional[np.ndarray] = None

    # ── Public ──

    def run(self) -> None:
        log.info("Starting Air Canvas Pro")
        try:
            self.camera = Camera(CONFIG.camera_index)
        except RuntimeError as exc:
            log.error("Cannot start: %s", exc)
            return

        w, h = self.camera.frame_size
        self.tracker = HandTracker()
        self.drawing = DrawingEngine(w, h)
        self.slides = SlideManager(w, h)
        self.toolbar = Toolbar(w, self._build_callbacks())

        self._prev_time = time.time()
        self._last_autosave = time.time()

        try:
            while True:
                self._tick()
                key = cv2.waitKey(1) & 0xFF
                if key == ord("q"):
                    break
                self._handle_keyboard(key)
        except KeyboardInterrupt:
            log.info("Interrupted by user")
        finally:
            self._autosave()
            self.camera.release()
            cv2.destroyAllWindows()
            log.info("Shutdown complete")

    # ── Per-frame ──

    def _process_gestures(self, hands: List["HandData"]) -> None:
        """Handle global gesture logic like locking and tool switching."""
        if not hands:
            return

        now = time.time()
        # Use primary hand for control
        hand = hands[0]
        gesture = classify(hand.landmarks)

        # ── v2 Safety Lock ──
        if gesture == "LOCK" and (now - self._lock_time) > 1.0:
            self.is_locked = not self.is_locked
            self._lock_time = now
            msg = "SYSTEM LOCKED" if self.is_locked else "SYSTEM UNLOCKED"
            if self._last_frame is not None:
                from ui.renderer import draw_status_msg
                self._last_frame = draw_status_msg(self._last_frame, msg, Color.RED if self.is_locked else Color.GREEN)
            log.info(msg)

        # Skip drawing logic if locked
        if self.is_locked:
            for hand_id in self.drawing._smoothers:
                self.drawing.reset_hand(hand_id)
            return

    def _tick(self) -> None:
        frame = self.camera.read()
        self._last_frame = frame.copy()
        now = time.time()
        dt = now - self._prev_time
        self._fps = 1.0 / dt if dt > 0 else 0.0
        self._prev_time = now

        self.drawing.update_size(frame.shape)
        frame = self.tracker.process(frame)

        # Multi-hand processing
        self._process_gestures(self.tracker.hands)
        self._process_hands(frame)

        # Check recognition results
        self._poll_recognition()

        # Auto-save periodically
        if now - self._last_autosave > CONFIG.autosave_interval_seconds:
            self._autosave()
            self._last_autosave = now

        # Compose output
        tips = []
        for hand in self.tracker.hands:
            if hand.landmarks and len(hand.landmarks) > 8:
                tips.append((hand.landmarks[8][1], hand.landmarks[8][2]))

        merged = self.drawing.canvas.merge_onto_frame(frame)
        merged = draw_toolbar(
            merged,
            self.toolbar.buttons,
            self.toolbar.hovered_label,
            self.toolbar.hover_progress,
            self.drawing.color,
            self.drawing.brush_thickness,
            self.slides.label(),
            self._fps,
            gesture_name=self._last_gesture,
            recognition_mode=self._recognition_mode.name,
            recognised_text=self._recognised_text,
            suggestions=self._suggestions,
            tips=tips,
            cloud_status=self.cloud.status,
        )
        merged = draw_hand_hud(merged, self.tracker.hands, self.drawing.color, self._hand_gestures)
        
        # ── v2 Premium VFX Trail ──
        for i, smoother in self.drawing._smoothers.items():
            if smoother.is_drawing:
                from ui.renderer import draw_vfx_trail
                merged = draw_vfx_trail(merged, smoother._full_history, self.drawing.color)

        if self.is_locked:
            cv2.putText(merged, "SYSTEM LOCKED", (CONFIG.width // 2 - 80, 80), 
                        cv2.FONT_HERSHEY_SIMPLEX, 0.7, Color.RED, 2, cv2.LINE_AA)

        # ── v2 Particle VFX ──
        from ui.renderer import draw_particles
        merged = draw_particles(merged)

        cv2.imshow("Air Canvas Pro", merged)
        cv2.imshow("Paint View", self.drawing.canvas.get_paint_view())

    def _process_hands(self, frame: np.ndarray) -> None:
        """Process gestures for all detected hands. Both hands can draw and use tools."""
        for hand_id in range(min(self.tracker.num_hands, CONFIG.max_hands)):
            hd = self.tracker.hands[hand_id]
            if not hd.landmarks:
                continue

            lm = hd.landmarks
            stabiliser = self._gestures[hand_id % len(self._gestures)]
            gesture = stabiliser.update(lm)
            self._hand_gestures[hand_id] = gesture
            self._last_gesture = gesture
            tip_x, tip_y = lm[8][1], lm[8][2]

            # ── Toolbar interaction zone ──
            if tip_y <= CONFIG.toolbar_height:
                self.state.transition(AppState.SELECTING_TOOL)
                activated = self.toolbar.update(tip_x, tip_y)
                if activated:
                    trigger_flash(activated.label)
                self.drawing.reset_hand(hand_id)
                continue

            # ── Drawing/Gesture zone ──
            # Skip drawing if locked
            if self.is_locked:
                continue

            if gesture == "DRAW":
                self.state.transition(AppState.DRAWING)
                self.drawing.draw(tip_x, tip_y, hand_id)
            elif gesture in ("PAUSE", "FIST"):
                self.state.transition(AppState.IDLE)
                self.drawing.reset_hand(hand_id)
            elif gesture == "INCREASE_BRUSH":
                self.drawing.set_brush_thickness(self.drawing.brush_thickness + 1)
                self.drawing.reset_hand(hand_id)
            elif gesture == "DECREASE_BRUSH":
                self.drawing.set_brush_thickness(self.drawing.brush_thickness - 1)
                self.drawing.reset_hand(hand_id)
            elif gesture == "CLEAR":
                self.drawing.clear()
                self.drawing.reset_hand(hand_id)
            elif gesture == "RECOGNIZE":
                self._trigger_recognition()
                self.drawing.reset_hand(hand_id)
            else:
                self.drawing.reset_hand(hand_id)

    # ── AI ──

    def _poll_recognition(self) -> None:
        """Poll the recognition engine for new results and apply noise filtering."""
        result = self.recogniser.result
        if not result.success:
            return

        # filter 1: Confidence threshold
        # We explicitly discard 0.0 confidence results as they are usually noise
        if result.confidence < CONFIG.min_recognition_confidence:
            return

        # filter 2: Junk text filtering (especially for OCR noise like '~', '"', etc.)
        text = result.text.strip()
        if not text or text == "[No text detected]":
            return
            
        # If it's very short and not alphanumeric, it's likely noise
        if len(text) <= 2 and not any(c.isalnum() for c in text):
            return

        if text != self._recognised_text:
            self._recognised_text = text
            self._suggestions = self.completer.suggest(text)
            log.info("Recognised: '%s' (mode=%s, conf=%.2f)", text, result.mode, result.confidence)

    def _trigger_recognition(self) -> None:
        if self.recogniser.busy:
            return
        self.state.transition(AppState.RECOGNIZING)
        snapshot = self.drawing.canvas.snapshot()
        bbox = self.drawing.canvas.get_bbox()
        if bbox:
            x, y, w, h = bbox
            # Add 15% padding around the ROI for better AI context
            pad_w = int(w * 0.15)
            pad_h = int(h * 0.15)
            pad = max(pad_w, pad_h, 20)
            
            x1 = max(0, x - pad)
            y1 = max(0, y - pad)
            x2 = min(snapshot.shape[1], x + w + pad)
            y2 = min(snapshot.shape[0], y + h + pad)
            
            roi = snapshot[y1:y2, x1:x2]
            self.recogniser.recognise_async(roi)
        else:
            self.recogniser.recognise_async(snapshot)

    # ── Keyboard shortcuts ──

    def _handle_keyboard(self, key: int) -> None:
        if key == ord("c"):
            self.drawing.clear()
        elif key == ord("u"):
            self.drawing.undo()
        elif key == ord("r"):
            self._trigger_recognition()
        elif key == ord("s"):
            self._export_pdf()
        elif key == ord("n"):
            self._new_slide()
        elif key == ord("p"):
            self._export_png()

    # ── Auto-save ──

    def _autosave(self) -> None:
        try:
            os.makedirs(CONFIG.autosave_dir, exist_ok=True)
            canvas = self.drawing.canvas.snapshot()
            path = os.path.join(CONFIG.autosave_dir, "autosave.png")
            cv2.imwrite(path, canvas)
        except Exception as exc:
            log.warning("Autosave failed: %s", exc)

    # ── Toolbar callbacks ──

    def _build_callbacks(self) -> dict:
        return {
            "BLUE": lambda: self.drawing.set_color(Color.BLUE),
            "RED": lambda: self.drawing.set_color(Color.RED),
            "GREEN": lambda: self.drawing.set_color(Color.GREEN),
            "YELLOW": lambda: self.drawing.set_color(Color.YELLOW),
            "ERASER": lambda: self.drawing.set_eraser(),
            "OCR": lambda: self._cycle_recognition(),
            "CLEAR": lambda: self._new_file(),
            "PREV": lambda: self._prev_slide(),
            "NEXT": lambda: self._next_slide(),
            "SLIDE+": lambda: self._new_slide(),
            "PDF": lambda: self._export_pdf(),
            "PNG": lambda: self._export_png(),
            "SVG": lambda: self._export_svg(),
            "HELP": lambda: self._show_help(),
        }

    def _cycle_recognition(self) -> None:
        modes = list(RecognitionMode)
        idx = modes.index(self._recognition_mode)
        self._recognition_mode = modes[(idx + 1) % len(modes)]
        self.recogniser.mode = self._recognition_mode
        log.info("Recognition mode: %s", self._recognition_mode.name)

    def _new_file(self) -> None:
        self.drawing.clear()
        self._recognised_text = ""

    def _new_slide(self) -> None:
        self.slides.add_slide(self.drawing.canvas.buffer, self._recognised_text, self.drawing.strokes)
        self.cloud.sync_slide(self.slides.current_index - 1, self.slides.slides[self.slides.current_index - 1])
        self.drawing.clear()
        self.drawing.strokes = []
        self._recognised_text = ""

    def _prev_slide(self) -> None:
        self.cloud.sync_slide(self.slides.current_index, self.slides.current())
        if self.slides.prev_slide(self.drawing.canvas.buffer, self._recognised_text, self.drawing.strokes):
            slide = self.slides.current()
            self.drawing.canvas.buffer = slide.canvas.copy()
            self.drawing.strokes = slide.strokes.copy()
            self._recognised_text = slide.text

    def _next_slide(self) -> None:
        self.cloud.sync_slide(self.slides.current_index, self.slides.current())
        if self.slides.next_slide(self.drawing.canvas.buffer, self._recognised_text, self.drawing.strokes):
            slide = self.slides.current()
            self.drawing.canvas.buffer = slide.canvas.copy()
            self.drawing.strokes = slide.strokes.copy()
            self._recognised_text = slide.text

    def _accept_autocomplete(self) -> None:
        if self._suggestions:
            self._recognised_text = self._suggestions[0]
            self._suggestions = []

    def _export_pdf(self) -> None:
        ok = self.slides.export_pdf(self.drawing.canvas.buffer, self._recognised_text, self.drawing.strokes)
        if ok:
            log.info("PDF exported")

    def _export_svg(self) -> None:
        """Export current slide as professional SVG vector."""
        timestamp = int(time.time())
        filename = f"vector_{timestamp}.svg"
        self.slides._save(self.drawing.canvas.buffer, self._recognised_text, self.drawing.strokes)
        ok = self.slides.export_svg(filename)
        if ok:
            log.info("SVG Vector exported: %s", filename)

    def _export_png(self) -> None:
        """Export current frame as a high-res upscaled PNG."""
        timestamp = int(time.time())
        filename = f"capture_{timestamp}.png"
        ok = self.slides.export_png(self.drawing.canvas.buffer, filename)
        if ok:
            log.info("High-res PNG exported: %s", filename)

    def _show_help(self) -> None:
        """Show help overlay (log for now)."""
        log.info("--- Air Canvas Pro Help ---")
        log.info("Gestures: INDEX (Draw), TWO FINGERS (Erase), CLOSED (Hover/UI)")
        log.info("Shortcuts: S (PDF), P (PNG), V (SVG), N (New Slide), C (Clear)")

"""Drawing engine — wires StrokeSmoother + Canvas for multi-hand drawing with anti-aliased strokes."""

from typing import Dict, Tuple, List
import cv2
import numpy as np
from core.config import CONFIG, Color
from core.logger import get_logger
from drawing.stroke_smoother import StrokeSmoother
from drawing.canvas import Canvas
from slides.slide_manager import StrokeData

log = get_logger("drawing")


class DrawingEngine:
    """Coordinates stroke smoothing and canvas rendering for multiple hands."""

    def __init__(self, width: int = 640, height: int = 480) -> None:
        self.canvas = Canvas(width, height)
        self._smoothers: Dict[int, StrokeSmoother] = {}
        self.color: Tuple[int, int, int] = Color.BLUE
        self.brush_thickness: int = CONFIG.default_brush_thickness
        self.eraser_thickness: int = CONFIG.default_eraser_thickness
        self.strokes: List[StrokeData] = []

    def _smoother(self, hand_id: int) -> StrokeSmoother:
        if hand_id not in self._smoothers:
            self._smoothers[hand_id] = StrokeSmoother()
        return self._smoothers[hand_id]

    def update_size(self, frame_shape: tuple) -> None:
        h, w = frame_shape[:2]
        self.canvas.resize(w, h)

    def draw(self, x: int, y: int, hand_id: int = 0) -> None:
        """Push a point through the smoother and render with Bézier curves."""
        sm = self._smoother(hand_id)
        result = sm.smooth(x, y)
        if result is None:
            if sm.is_drawing and sm.px is not None:
                self.canvas.push_undo()
            return

        px, py, sx, sy = result

        # Calculate dynamic thickness
        base_t = self.brush_thickness
        if CONFIG.dynamic_thickness_enabled:
            # Velocity-based scaling: fast = thin, slow = thick
            # Scale from 50% to 100% of base thickness based on velocity
            v_factor = 1.0 - (sm.velocity * CONFIG.thick_velocity_scale)
            base_t = max(1, int(base_t * v_factor))
            
            # Tapered start: ramp up from 1 to base_t over CONFIG.taper_points
            if sm.point_count <= CONFIG.taper_points:
                taper_factor = sm.point_count / CONFIG.taper_points
                base_t = max(1, int(base_t * taper_factor))

        # ── v2 Hyper-Neon Rendering ──
        # Glow pass: thick, semi-transparent (emulated via layer blend or multiple draws)
        glow_t = int(base_t * 2.5)
        glow_color = tuple(int(c * 0.4) for c in self.color)
        
        # Core pass: thinner, intense
        core_t = max(1, int(base_t * 0.8))
        core_color = tuple(min(255, int(c * 1.5 + 50)) for c in self.color)

        # Priority: Bézier curve for ultra-smooth arcs
        bezier_pts = sm.bezier_points()
        if bezier_pts and len(bezier_pts) >= 2:
            prev = bezier_pts[0]
            for pt in bezier_pts[1:]:
                # 1. Glow
                cv2.line(self.canvas.buffer, prev, pt, glow_color, glow_t, cv2.LINE_AA)
                # 2. Core
                cv2.line(self.canvas.buffer, prev, pt, core_color, core_t, cv2.LINE_AA)
                prev = pt
            # Tip line
            cv2.line(self.canvas.buffer, prev, (sx, sy), glow_color, glow_t, cv2.LINE_AA)
            cv2.line(self.canvas.buffer, prev, (sx, sy), core_color, core_t, cv2.LINE_AA)
        else:
            # Fallback to linear
            cv2.line(self.canvas.buffer, (px, py), (sx, sy), glow_color, glow_t, cv2.LINE_AA)
            cv2.line(self.canvas.buffer, (px, py), (sx, sy), core_color, core_t, cv2.LINE_AA)

    def erase(self, x: int, y: int, hand_id: int = 0) -> None:
        """Erase by drawing black with smooth Bézier curves."""
        sm = self._smoother(hand_id)
        result = sm.smooth(x, y)
        if result is None:
            if sm.is_drawing and sm.px is not None:
                self.canvas.push_undo()
            return

        px, py, sx, sy = result

        bezier_pts = sm.bezier_points()
        if bezier_pts and len(bezier_pts) >= 2:
            prev = bezier_pts[0]
            for pt in bezier_pts[1:]:
                cv2.line(self.canvas.buffer, prev, pt, Color.BLACK, self.eraser_thickness, cv2.LINE_AA)
                prev = pt
            # Tip line for eraser responsiveness
            cv2.line(self.canvas.buffer, prev, (sx, sy), Color.BLACK, self.eraser_thickness, cv2.LINE_AA)
        else:
            cv2.line(self.canvas.buffer, (px, py), (sx, sy), Color.BLACK, self.eraser_thickness, cv2.LINE_AA)

    def reset_hand(self, hand_id: int = 0) -> None:
        """Called when a hand stops drawing. Trigger shape snapping if applicable."""
        sm = self._smoother(hand_id)
        
        # v2 Smart Snapping
        if sm.is_drawing and len(sm._full_history) > 15:
            from ai.shape_recognizer import ShapeRecognizer
            shape, bbox = ShapeRecognizer.recognize(sm._full_history)
            
            if shape and bbox:
                # 1. Wipe the "rough" stroke
                self.canvas.undo()
                # 2. Draw the "perfect" shape
                self._draw_snapped_shape(shape, bbox)
                # 2.5 Burst VFX
                from ui.renderer import trigger_burst
                trigger_burst(bbox[0] + bbox[2]//2, bbox[1] + bbox[3]//2, self.color)
                # 3. Commit this to undo history
                self.canvas.push_undo()
                # 4. Record as vector shape
                self.strokes.append(StrokeData(
                    points=sm._full_history.copy(),
                    color=self.color,
                    thickness=self.brush_thickness,
                    is_shape=True,
                    shape_type=shape
                ))
            else:
                # Regular stroke completed
                self.strokes.append(StrokeData(
                    points=sm._full_history.copy(),
                    color=self.color,
                    thickness=self.brush_thickness
                ))

        sm.reset()

    def _draw_snapped_shape(self, shape: str, bbox: Tuple[int, int, int, int]) -> None:
        """Draw a perfect primitive with Neon Glow style."""
        x, y, w, h = bbox
        
        # Calculate neon colors
        glow_t = int(self.brush_thickness * 2.5)
        glow_color = tuple(int(c * 0.4) for c in self.color)
        core_t = max(1, int(self.brush_thickness * 0.8))
        core_color = tuple(min(255, int(c * 1.5 + 50)) for c in self.color)

        if shape == "circle":
            center = (x + w // 2, y + h // 2)
            radius = max(w, h) // 2
            cv2.circle(self.canvas.buffer, center, radius, glow_color, glow_t, cv2.LINE_AA)
            cv2.circle(self.canvas.buffer, center, radius, core_color, core_t, cv2.LINE_AA)
        elif shape == "rectangle":
            pt1, pt2 = (x, y), (x + w, y + h)
            cv2.rectangle(self.canvas.buffer, pt1, pt2, glow_color, glow_t, cv2.LINE_AA)
            cv2.rectangle(self.canvas.buffer, pt1, pt2, core_color, core_t, cv2.LINE_AA)
        elif shape == "triangle":
            pts = np.array([
                (x + w // 2, y),
                (x, y + h),
                (x + w, y + h)
            ], np.int32)
            cv2.polylines(self.canvas.buffer, [pts], True, glow_color, glow_t, cv2.LINE_AA)
            cv2.polylines(self.canvas.buffer, [pts], True, core_color, core_t, cv2.LINE_AA)

    def set_color(self, color: Tuple[int, int, int]) -> None:
        self.color = color

    def set_brush_thickness(self, value: int) -> None:
        self.brush_thickness = max(CONFIG.brush_min, min(CONFIG.brush_max, value))

    def clear(self) -> None:
        self.canvas.clear()

    def undo(self) -> None:
        self.canvas.undo()

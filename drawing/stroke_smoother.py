"""Stroke smoothing pipeline: One-Euro Filter, Bézier splines, and responsive tip rendering."""

import math
from collections import deque
from typing import List, Optional, Tuple
from core.config import CONFIG


class StrokeSmoother:
    """Per-hand smoothing state with production-grade pipeline.

    Pipeline: Moving average → One-Euro Filter → Quadratic Spline → Responsive Tip
    """

    MIN_DIST = 2.0

    def __init__(self) -> None:
        self.px: Optional[int] = None
        self.py: Optional[int] = None
        self.is_drawing: bool = False
        self._history: List[Tuple[float, float]] = []
        self.velocity: float = 0.0
        self.point_count: int = 0
        self._full_history: List[Tuple[float, float]] = []

        # One-Euro Filters for X and Y
        self.filter_x = OneEuroFilter(
            min_cutoff=CONFIG.one_euro_min_cutoff,
            beta=CONFIG.one_euro_beta,
            d_cutoff=CONFIG.one_euro_d_cutoff
        )
        self.filter_y = OneEuroFilter(
            min_cutoff=CONFIG.one_euro_min_cutoff,
            beta=CONFIG.one_euro_beta,
            d_cutoff=CONFIG.one_euro_d_cutoff
        )

    def reset(self) -> None:
        """Reset state between strokes."""
        self.px = None
        self.py = None
        self._history.clear()
        self.is_drawing = False
        self.velocity = 0.0
        self.point_count = 0
        self._full_history.clear()
        self.filter_x.reset()
        self.filter_y.reset()

    def smooth(self, x: int, y: int) -> Optional[Tuple[int, int, int, int]]:
        """
        Push a point through the One-Euro Filter. 
        Returns (prev_x, prev_y, smooth_x, smooth_y) or None for stroke start.
        """
        import time
        t = time.time()
        
        sx = self.filter_x.filter(x, t)
        sy = self.filter_y.filter(y, t)
        
        # Calculate normalized velocity from filter derivatives
        raw_vel = math.hypot(self.filter_x.dx_prev, self.filter_y.dx_prev)
        self.velocity = min(1.0, raw_vel / 1500.0) # 1500px/s is "fast"

        # Current state for PX/PY
        prev_x, prev_y = self.px, self.py

        # First point — initialise
        if prev_x is None or prev_y is None:
            ix, iy = int(sx), int(sy)
            self.px, self.py = ix, iy
            self._history = [(sx, sy)]
            self.is_drawing = True
            self.point_count = 1
            return None

        # Distance thresholding for clean history
        last_h = self._history[-1]
        dist = math.hypot(sx - last_h[0], sy - last_h[1])
        if dist < self.MIN_DIST:
            return None

        ix, iy = int(sx), int(sy)
        self._history.append((sx, sy))
        self._full_history.append((sx, sy))
        self.point_count += 1
        if len(self._history) > 3:
            self._history.pop(0)

        # PX/PY are definitely non-None here
        res: Tuple[int, int, int, int] = (prev_x, prev_y, ix, iy)
        self.px, self.py = ix, iy
        return res

    @staticmethod
    def interpolate(
        x1: int, y1: int, x2: int, y2: int,
        spacing: int = CONFIG.interpolation_spacing,
    ) -> List[Tuple[int, int]]:
        """Linear interpolation for gap-filling."""
        dist = math.hypot(x2 - x1, y2 - y1)
        n = max(1, int(dist / spacing))
        return [
            (int(x1 + (x2 - x1) * t / n), int(y1 + (y2 - y1) * t / n))
            for t in range(1, n + 1)
        ]

    def bezier_points(self) -> List[Tuple[int, int]]:
        """Generate smooth Quadratic Bézier points using midpoints."""
        pts = self._history
        if len(pts) < 3:
            return []

        p0, p1, p2 = pts[0], pts[1], pts[2]
        m1x, m1y = (p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2
        m2x, m2y = (p1[0] + p2[0]) / 2, (p1[1] + p2[1]) / 2
        
        result: List[Tuple[int, int]] = []
        cur_dist = math.hypot(m2x - m1x, m2y - m1y)
        steps = max(5, int(cur_dist / 2)) 
        
        for i in range(steps + 1):
            t = i / steps
            mt = 1 - t
            bx = mt**2 * m1x + 2 * mt * t * p1[0] + t**2 * m2x
            by = mt**2 * m1y + 2 * mt * t * p1[1] + t**2 * m2y
            result.append((int(bx), int(by)))
            
        return result


class OneEuroFilter:
    """Frequency-adaptive first-order low-pass filter."""
    def __init__(self, min_cutoff: float = 1.0, beta: float = 0.0, d_cutoff: float = 1.0) -> None:
        self.min_cutoff = min_cutoff
        self.beta = beta
        self.d_cutoff = d_cutoff
        self.x_prev: Optional[float] = None
        self.dx_prev: float = 0.0
        self.t_prev: Optional[float] = None

    def reset(self) -> None:
        self.x_prev = None
        self.dx_prev = 0.0
        self.t_prev = None

    def _alpha(self, cutoff: float, dt: float) -> float:
        r = 2 * math.pi * cutoff * dt
        return r / (r + 1)

    def filter(self, x: float, t: float) -> float:
        prev_t = self.t_prev
        prev_x = self.x_prev

        if prev_t is None or prev_x is None:
            self.t_prev = t
            self.x_prev = x
            return x

        dt = t - prev_t
        if dt <= 0: 
            return prev_x

        # Compute dX
        dx = (x - prev_x) / dt
        edx = self._alpha(self.d_cutoff, dt)
        self.dx_prev = edx * dx + (1 - edx) * self.dx_prev

        # Cutoff adaptive frequency
        cutoff = self.min_cutoff + self.beta * abs(self.dx_prev)
        a = self._alpha(cutoff, dt)
        
        filtered_x = a * x + (1 - a) * prev_x
        self.x_prev = filtered_x
        self.t_prev = t
        return filtered_x

"""Shape recognition module — detects circles, rectangles, and triangles from points."""

import math
from typing import List, Tuple, Optional


class ShapeRecognizer:
    """Identifies geometric primitives from a list of (x, y) points."""

    @staticmethod
    def recognize(points: List[Tuple[float, float]]) -> Tuple[Optional[str], Optional[Tuple[int, int, int, int]]]:
        """Detect circle, rectangle, triangle. Returns (shape_name, bbox)."""
        if len(points) < 15:
            return None, None

        # 1. Feature Extraction
        # Bounding box
        xs = [p[0] for p in points]
        ys = [p[1] for p in points]
        min_x, max_x = min(xs), max(xs)
        min_y, max_y = min(ys), max(ys)
        width = max_x - min_x
        height = max_y - min_y
        bbox = (int(min_x), int(min_y), int(width), int(height))
        
        if width < 20 or height < 20: # Filter out tiny noise
            return None, None

        # Perimeter (sum of distances)
        perimeter = 0.0
        for i in range(len(points) - 1):
            perimeter += math.hypot(points[i+1][0] - points[i][0], points[i+1][1] - points[i][1])

        # Centroid
        cx = sum(xs) / len(points)
        cy = sum(ys) / len(points)

        # 2. Heuristics
        # Circle: Variance of distances from centroid is low
        distances = [math.hypot(p[0] - cx, p[1] - cy) for p in points]
        avg_dist = sum(distances) / len(distances)
        if avg_dist == 0: return None, None
        var_dist = sum((d - avg_dist)**2 for d in distances) / len(distances)
        rel_var = var_dist / (avg_dist**2)

        if rel_var < 0.05: # High circularity
            return "circle", bbox

        # Rect perimeter is ~ 2*(w+h)
        rect_p = 2 * (width + height)
        if abs(perimeter - rect_p) / rect_p < 0.20:
            return "rectangle", bbox

        # Triangle heuristic: Area vs Perimeter ratio
        # Approx area of rough stroke
        area = 0.5 * abs(sum(points[i][0]*points[i+1][1] - points[i+1][0]*points[i][1] for i in range(len(points)-1)))
        if area > 100:
            # Using Heron's or just isoperimetric inequality for triangles
            # For equilateral triangle: Perimeter^2 / Area is approx 20.78
            # For square it's 16
            # For circle it's 4*pi (12.5)
            ratio = (perimeter ** 2) / area if area > 0 else 100
            if 18 < ratio < 35:
                return "triangle", bbox

        return None, None

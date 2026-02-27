"""Multi-slide manager with professional SVG and PDF export."""

from dataclasses import dataclass
from typing import List, Tuple, Optional
import cv2
import numpy as np
import time
from core.config import CONFIG
from core.logger import get_logger

log = get_logger("slides")

try:
    from PIL import Image
except ImportError:
    Image = None

@dataclass
class StrokeData:
    points: List[Tuple[int, int]]
    color: Tuple[int, int, int]
    thickness: int
    is_shape: bool = False
    shape_type: Optional[str] = None

@dataclass
class Slide:
    canvas: np.ndarray
    text: str
    strokes: List[StrokeData]

class SlideManager:
    """Manages a deck of slides with vector and raster export capabilities."""

    def __init__(self, width: int, height: int) -> None:
        self.width = width
        self.height = height
        self.slides: List[Slide] = [
            Slide(canvas=np.zeros((height, width, 3), np.uint8), text="", strokes=[])
        ]
        self.current_index: int = 0

    def add_slide(self, current_canvas: np.ndarray, current_text: str, current_strokes: Optional[List[StrokeData]] = None) -> None:
        self._save(current_canvas, current_text, current_strokes or [])
        new = Slide(canvas=np.zeros((self.height, self.width, 3), np.uint8), text="", strokes=[])
        self.current_index += 1
        self.slides.insert(self.current_index, new)
        log.info("Slide added (%d total)", len(self.slides))

    def next_slide(self, canvas: np.ndarray, text: str, strokes: Optional[List[StrokeData]] = None) -> bool:
        if self.current_index < len(self.slides) - 1:
            self._save(canvas, text, strokes)
            self.current_index += 1
            return True
        return False

    def prev_slide(self, canvas: np.ndarray, text: str, strokes: Optional[List[StrokeData]] = None) -> bool:
        if self.current_index > 0:
            self._save(canvas, text, strokes)
            self.current_index -= 1
            return True
        return False

    def current(self) -> Slide:
        return self.slides[self.current_index]

    def clear_current(self) -> None:
        self.slides[self.current_index].canvas = np.zeros((self.height, self.width, 3), np.uint8)
        self.slides[self.current_index].text = ""
        self.slides[self.current_index].strokes = []

    def label(self) -> str:
        return f"Slide {self.current_index + 1}/{len(self.slides)}"

    def export_pdf(self, canvas: np.ndarray, text: str, strokes: Optional[List[StrokeData]] = None, filename: str = CONFIG.default_export_filename) -> bool:
        if Image is None:
            log.error("PIL not installed — cannot export PDF")
            return False
        self._save(canvas, text, strokes)
        pil_images = []
        for slide in self.slides:
            bg = np.ones((self.height, self.width, 3), np.uint8) * 255
            gray = cv2.cvtColor(slide.canvas, cv2.COLOR_BGR2GRAY)
            _, mask = cv2.threshold(gray, 1, 255, cv2.THRESH_BINARY)
            mask_inv = cv2.bitwise_not(mask)
            bg_part = cv2.bitwise_and(bg, bg, mask=mask_inv)
            fg_part = cv2.bitwise_and(slide.canvas, slide.canvas, mask=mask)
            merged = cv2.add(bg_part, fg_part)
            if slide.text:
                cv2.putText(merged, slide.text, (30, self.height - 30), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 0), 2, cv2.LINE_AA)
            rgb = cv2.cvtColor(merged, cv2.COLOR_BGR2RGB)
            pil_images.append(Image.fromarray(rgb))

        if not pil_images: return False
        try:
            pil_images[0].save(filename, "PDF", resolution=100.0, save_all=True, append_images=pil_images[1:])
            return True
        except Exception as exc:
            log.error("PDF export failed: %s", exc)
            return False

    def export_png(self, canvas: np.ndarray, filename: str = "capture.png") -> bool:
        hi_res = cv2.resize(canvas, (self.width * 2, self.height * 2), interpolation=cv2.INTER_CUBIC)
        try:
            cv2.imwrite(filename, hi_res)
            return True
        except Exception as exc:
            log.error("PNG export failed: %s", exc)
            return False

    def export_svg(self, filename: str = "capture.svg") -> bool:
        import xml.etree.ElementTree as ET
        slide = self.current()
        svg = ET.Element("svg", {"width": str(self.width), "height": str(self.height), "viewBox": f"0 0 {self.width} {self.height}", "xmlns": "http://www.w3.org/2000/svg"})
        ET.SubElement(svg, "rect", {"width": "100%", "height": "100%", "fill": "#000000"})
        for stroke in slide.strokes:
            color_hex = '#{:02x}{:02x}{:02x}'.format(stroke.color[2], stroke.color[1], stroke.color[0])
            if stroke.is_shape and stroke.shape_type:
                pts = stroke.points
                if not pts: continue
                xs, ys = [p[0] for p in pts], [p[1] for p in pts]
                min_x, max_x, min_y, max_y = min(xs), max(xs), min(ys), max(ys)
                w, h = max_x - min_x, max_y - min_y
                if stroke.shape_type == "circle":
                    r = max(w, h) / 2
                    ET.SubElement(svg, "circle", {"cx": str(min_x + w/2), "cy": str(min_y + h/2), "r": str(r), "stroke": color_hex, "stroke-width": str(stroke.thickness), "fill": "none"})
                elif stroke.shape_type == "rectangle":
                    ET.SubElement(svg, "rect", {"x": str(min_x), "y": str(min_y), "width": str(w), "height": str(h), "stroke": color_hex, "stroke-width": str(stroke.thickness), "fill": "none"})
            else:
                d = "M " + " L ".join([f"{p[0]},{p[1]}" for p in stroke.points])
                ET.SubElement(svg, "path", {"d": d, "stroke": color_hex, "stroke-width": str(stroke.thickness), "fill": "none", "stroke-linecap": "round", "stroke-linejoin": "round"})
        try:
            ET.ElementTree(svg).write(filename, encoding="utf-8", xml_declaration=True)
            return True
        except Exception as exc:
            log.error("SVG export failed: %s", exc)
            return False

    def _save(self, canvas: np.ndarray, text: str, strokes: Optional[List[StrokeData]] = None) -> None:
        self.slides[self.current_index].canvas = canvas.copy()
        self.slides[self.current_index].text = text
        if strokes is not None:
            self.slides[self.current_index].strokes = list(strokes)

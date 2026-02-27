"""Centralized configuration for Air Canvas Pro."""

import os
from dataclasses import dataclass
from typing import Tuple


@dataclass
class AppConfig:
    """Application-wide configuration settings."""

    # Camera
    camera_index: int = 0

    # MediaPipe
    max_hands: int = 2
    detection_confidence: float = 0.7
    tracking_confidence: float = 0.7

    # Drawing defaults
    default_brush_thickness: int = 5
    default_eraser_thickness: int = 50
    brush_min: int = 2
    brush_max: int = 40

    # Smoothing
    smoothing_alpha: float = 0.4
    interpolation_spacing: int = 4
    moving_avg_window: int = 5
    
    # One-Euro Filter parameters
    one_euro_min_cutoff: float = 1.0  # Hz
    one_euro_beta: float = 0.007      # Sensitivity to velocity
    one_euro_d_cutoff: float = 1.0   # Hz for derivative cutoff

    # Premium Drawing
    dynamic_thickness_enabled: bool = True
    thick_velocity_scale: float = 0.5  # Fast = thinner
    taper_points: int = 4  # Number of points to taper at start/end

    # UI
    toolbar_height: int = 120
    toolbar_row_height: int = 60
    hover_trigger_seconds: float = 0.8
    hover_cooldown_seconds: float = 1.0
    ui_alpha: float = 0.7

    # AI / OCR
    tesseract_path: str = r"C:\Program Files\Tesseract-OCR\tesseract.exe"
    ocr_pause_seconds: float = 1.0
    recognition_cooldown: float = 5.0
    min_recognition_confidence: float = 0.3  # Discard results below this

    # Performance
    target_fps: int = 30

    # Slides
    default_export_filename: str = "presentation.pdf"

    # Auto-save
    autosave_dir: str = "sessions"
    autosave_interval_seconds: float = 60.0


# ── Colors (BGR) ──
class Color:
    """BGR color constants."""
    RED: Tuple[int, int, int] = (0, 0, 255)
    GREEN: Tuple[int, int, int] = (0, 255, 0)
    BLUE: Tuple[int, int, int] = (255, 0, 0)
    YELLOW: Tuple[int, int, int] = (0, 255, 255)
    CYAN: Tuple[int, int, int] = (255, 255, 0)
    WHITE: Tuple[int, int, int] = (255, 255, 255)
    BLACK: Tuple[int, int, int] = (0, 0, 0)
    MAGENTA: Tuple[int, int, int] = (255, 0, 255)
    ORANGE: Tuple[int, int, int] = (0, 165, 255)


def _load_yaml_overrides(cfg: AppConfig) -> AppConfig:
    """Load settings.yaml if it exists and override defaults."""
    # Look in the project root (where main.py typically lives)
    project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    yaml_path = os.path.join(project_root, "settings.yaml")
    
    if not os.path.exists(yaml_path):
        return cfg
        
    try:
        import yaml
        with open(yaml_path, "r") as f:
            data = yaml.safe_load(f)
            if not isinstance(data, dict):
                return cfg
        
        for key, value in data.items():
            if hasattr(cfg, key):
                setattr(cfg, key, value)
                
    except (ImportError, Exception):
        pass  # Silently fall back to hardcoded defaults
        
    return cfg


# Singleton instance
CONFIG = _load_yaml_overrides(AppConfig())

"""HUD and overlay rendering — toolbar, tooltips, stats, gesture indicator, activation flash."""

import time
import cv2
import numpy as np
from typing import List, Optional, Tuple
from core.config import CONFIG, Color
from ui.button import Button


# ── Activation flash state ──
_flash_label: str = ""
_flash_time: float = 0.0
FLASH_DURATION = 0.4  # seconds


def trigger_flash(label: str) -> None:
    """Call when a button is activated to start the green flash."""
    global _flash_label, _flash_time
    _flash_label = label
    _flash_time = time.time()


def draw_toolbar(
    frame: np.ndarray,
    buttons: List[Button],
    hovered_label: Optional[str],
    hover_progress: float,
    active_color: tuple,
    brush_thickness: int,
    slide_label: str,
    fps: float,
    gesture_name: str = "",
    recognition_mode: str = "",
    recognised_text: str = "",
    suggestions: Optional[List[str]] = None,
    tips: Optional[List[Tuple[int, int]]] = None,
    cloud_status: str = "OFFLINE",
) -> np.ndarray:
    """Render the two-row toolbar with all HUD elements."""
    global _flash_label, _flash_time
    h = CONFIG.toolbar_height
    overlay = frame.copy()
    tooltip = ""
    now = time.time()
    suggestions = suggestions or []
    tips = tips or []
    flash_active = (now - _flash_time) < FLASH_DURATION

    # Dynamic Alpha: fade toolbar if tips are near
    alpha = CONFIG.ui_alpha
    for tx, ty in tips:
        if ty < h + 60: # Near toolbar
            dist = max(0, ty)
            alpha_factor = min(1.0, dist / (h + 60))
            alpha = min(alpha, alpha_factor * CONFIG.ui_alpha)
    
    alpha = max(0.2, alpha) # Never fully invisible

    # Dark background
    cv2.rectangle(overlay, (0, 0), (frame.shape[1], h), (30, 30, 30), cv2.FILLED)

    for btn in buttons:
        is_hovered = (btn.label == hovered_label)
        is_flashing = flash_active and btn.label == _flash_label

        # Button fill
        fill = btn.color
        if is_flashing:
            # Green pulse that fades
            alpha_flash = 1.0 - ((now - _flash_time) / FLASH_DURATION)
            fill = (
                int(btn.color[0] * (1 - alpha_flash) + 0 * alpha_flash),
                int(btn.color[1] * (1 - alpha_flash) + 255 * alpha_flash),
                int(btn.color[2] * (1 - alpha_flash) + 0 * alpha_flash),
            )
        
        # ── v2 Neon Hover Glow ──
        if is_hovered:
            glow_thickness = int(5 * hover_progress)
            glow_color = tuple(min(255, int(c * 1.5 + 40)) for c in btn.color)
            for t in range(glow_thickness, 0, -1):
                cv2.rectangle(overlay, (btn.x1 - t, btn.y1 - t), (btn.x2 + t, btn.y2 + t), glow_color, 1, cv2.LINE_AA)
            
        cv2.rectangle(overlay, (btn.x1 + 1, btn.y1 + 1), (btn.x2 - 1, btn.y2 - 1), fill, cv2.FILLED)

        # Label
        fs = 0.45
        tw = cv2.getTextSize(btn.label, cv2.FONT_HERSHEY_SIMPLEX, fs, 1)[0][0]
        tx = btn.x1 + (btn.x2 - btn.x1 - tw) // 2
        ty = btn.y1 + (btn.y2 - btn.y1 + 12) // 2
        cv2.putText(overlay, btn.label, (tx, ty), cv2.FONT_HERSHEY_SIMPLEX, fs, Color.WHITE, 1, cv2.LINE_AA)

        if is_hovered:
            cv2.rectangle(overlay, (btn.x1, btn.y1), (btn.x2, btn.y2), Color.WHITE, 2)
            pw = int((btn.x2 - btn.x1 - 4) * hover_progress)
            cv2.rectangle(
                overlay, (btn.x1 + 2, btn.y2 - 8), (btn.x1 + 2 + pw, btn.y2 - 2),
                Color.GREEN, cv2.FILLED,
            )
            tooltip = btn.tooltip

    # Tooltip
    if tooltip:
        cv2.putText(overlay, tooltip, (10, h + 22), cv2.FONT_HERSHEY_SIMPLEX, 0.55, Color.WHITE, 1, cv2.LINE_AA)

    # ── Status bar (right side, below toolbar) ──
    stats_y = h + 20
    fw = frame.shape[1]

    # FPS — color coded
    fps_color = Color.GREEN if fps >= CONFIG.target_fps * 0.8 else Color.RED
    fps_text = f"FPS:{int(fps)}"
    cv2.putText(overlay, fps_text, (fw - 220, stats_y), cv2.FONT_HERSHEY_SIMPLEX, 0.45, fps_color, 1, cv2.LINE_AA)

    # Brush size
    cv2.putText(overlay, f"Brush:{brush_thickness}", (fw - 160, stats_y),
                cv2.FONT_HERSHEY_SIMPLEX, 0.45, Color.WHITE, 1, cv2.LINE_AA)

    # Slide label
    cv2.putText(overlay, slide_label, (fw - 90, stats_y),
                cv2.FONT_HERSHEY_SIMPLEX, 0.45, Color.CYAN, 1, cv2.LINE_AA)

    # Color swatch
    cx, cy = fw - 20, stats_y + 12
    cv2.circle(overlay, (cx, cy), 10, active_color, cv2.FILLED)
    cv2.circle(overlay, (cx, cy), 10, Color.WHITE, 1)

    # ── Gesture indicator (left side) ──
    if gesture_name and gesture_name not in ("NONE", ""):
        cv2.putText(
            overlay, f"Gesture: {gesture_name}", (10, h + 45),
            cv2.FONT_HERSHEY_SIMPLEX, 0.5, Color.YELLOW, 1, cv2.LINE_AA,
        )

    # ── Recognition mode indicator ──
    if recognition_mode:
        cv2.putText(
            overlay, f"AI: {recognition_mode}", (10, h + 65),
            cv2.FONT_HERSHEY_SIMPLEX, 0.45, Color.MAGENTA, 1, cv2.LINE_AA,
        )

    # ── Recognised text ──
    if recognised_text:
        cv2.putText(
            overlay, f'Result: "{recognised_text}"',
            (10, frame.shape[0] - 40),
            cv2.FONT_HERSHEY_SIMPLEX, 0.6, Color.CYAN, 1, cv2.LINE_AA,
        )
    # ── Autocomplete suggestions ──
    if suggestions:
        sug_count = min(5, len(suggestions))
        sug_list = [suggestions[i] for i in range(sug_count)]
        sug_text = "Suggestions: " + " | ".join(sug_list)
        cv2.putText(
            overlay, sug_text, (10, frame.shape[0] - 15),
            cv2.FONT_HERSHEY_SIMPLEX, 0.5, Color.GREEN, 1, cv2.LINE_AA,
        )

    # ── Cloud Sync Status ──
    sw = cv2.getTextSize(cloud_status, cv2.FONT_HERSHEY_SIMPLEX, 0.4, 1)[0][0]
    sx = frame.shape[1] - sw - 20
    cv2.putText(overlay, f"CLOUD: {cloud_status}", (sx - 60, 22), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (0, 255, 255), 1, cv2.LINE_AA)
    cv2.circle(overlay, (sx - 75, 18), 4, (0, 255, 255), cv2.FILLED)

    # Blend
    cv2.addWeighted(overlay, alpha, frame, 1 - alpha, 0, frame)
    return frame


def draw_hand_hud(
    frame: np.ndarray, 
    hands: List["HandData"], 
    active_color: tuple,
    gestures: Optional[List[str]] = None
) -> np.ndarray:
    if gestures is None:
        gestures = [""] * len(hands)
    """Draw small status overlays near each hand's index finger."""
    overlay = frame.copy()
    gestures = gestures or [""] * len(hands)
    
    for i, hand in enumerate(hands):
        if not hand.landmarks or len(hand.landmarks) <= 8:
            continue
            
        g_name = gestures[i] if i < len(gestures) else ""
        
        # Tip of index finger
        tip = hand.landmarks[8]
        tx, ty = tip[1], tip[2]
        
        # Draw status bubble
        side = "L" if hand.handedness == "Left" else "R"
        label = f"#{i} {side}"
        if g_name and g_name != "NONE":
            label += f" | {g_name}"
        
        # Calculate dynamic width based on text
        tw = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, 0.4, 1)[0][0]
        bw, bh = tw + 30, 25
        
        # Positioning
        bx, by = tx + 20, ty - 20
        
        # Clamp to frame
        bx = max(5, min(frame.shape[1] - bw - 5, bx))
        by = max(5, min(frame.shape[0] - bh - 5, by))
        
        # Fading: more transparent if in the drawing center
        alpha = 0.6
        if bh < by < frame.shape[0] - bh:
             alpha = 0.4 # Subtler when in middle ground
        
        # Bubble background (Rounded-ish rect via small circle corners or just clean rect)
        cv2.rectangle(overlay, (bx, by), (bx + bw, by + bh), (20, 20, 20), cv2.FILLED)
        cv2.rectangle(overlay, (bx, by), (bx + bw, by + bh), Color.WHITE, 1)
        
        # Hand status text
        cv2.putText(overlay, label, (bx + 5, by + 17), cv2.FONT_HERSHEY_SIMPLEX, 0.4, Color.WHITE, 1, cv2.LINE_AA)
        
        # Soft Aura around tip
        aura_color = tuple(int(c * 0.8) for c in active_color)
        cv2.circle(overlay, (tx, ty), 30, aura_color, -1) # Solid on overlay, blend will make it alpha
        
        # Active color swatch in bubble
        cv2.circle(overlay, (bx + bw - 12, by + bh // 2), 6, active_color, cv2.FILLED)
        cv2.circle(overlay, (bx + bw - 12, by + bh // 2), 6, Color.WHITE, 1)

    # Blend
    cv2.addWeighted(overlay, 0.4, frame, 0.6, 0, frame)
    return frame


def draw_status_msg(frame: np.ndarray, msg: str, color: tuple = Color.GREEN) -> np.ndarray:
    """Render a transient high-visibility status message in the center."""
    h, w = frame.shape[:2]
    fs = 1.0
    thick = 2
    (tw, th), _ = cv2.getTextSize(msg, cv2.FONT_HERSHEY_SIMPLEX, fs, thick)
    tx, ty = (w - tw) // 2, (h + th) // 2

    # Background box
    pad = 20
    cv2.rectangle(frame, (tx - pad, ty - th - pad), (tx + tw + pad, ty + pad), (30, 30, 30), cv2.FILLED)
    cv2.rectangle(frame, (tx - pad, ty - th - pad), (tx + tw + pad, ty + pad), color, 2)
    
    cv2.putText(frame, msg, (tx, ty), cv2.FONT_HERSHEY_SIMPLEX, fs, color, thick, cv2.LINE_AA)
    return frame

def draw_vfx_trail(frame: np.ndarray, history: List[Tuple[int, int]], color: tuple) -> np.ndarray:
    """Render a beautiful gradient neon trail behind the active brush."""
    if len(history) < 2:
        return frame
    
    # Use overlay for semi-transparent blending
    overlay = frame.copy()
    points = history[-15:] # Only show last 15 points for trail
    
    for i in range(1, len(points)):
        # Ensure points are integers for OpenCV
        p1 = (int(points[i-1][0]), int(points[i-1][1]))
        p2 = (int(points[i][0]), int(points[i][1]))
        
        # Progress from 0 (tail) to 1 (head)
        progress = i / len(points)
        alpha = progress * 0.6
        # Safety clamp for thickness to avoid OpenCV MAX_THICKNESS errors
        thickness = int(CONFIG.default_brush_thickness * progress * 2)
        thickness = max(1, min(255, thickness))
        
        c = tuple(int(channel * progress) for channel in color)
        cv2.line(overlay, p1, p2, c, thickness, cv2.LINE_AA)

    cv2.addWeighted(overlay, 0.5, frame, 0.5, 0, frame)
    return frame


_particles: List[dict] = []

def trigger_burst(x: int, y: int, color: tuple, count: int = 15) -> None:
    """Spawn a burst of particles at (x, y)."""
    import random
    for _ in range(count):
        _particles.append({
            "x": x, "y": y,
            "vx": random.uniform(-10, 10),
            "vy": random.uniform(-10, 10),
            "life": 1.0, # 1.0 to 0.0
            "color": color
        })

def draw_particles(frame: np.ndarray) -> np.ndarray:
    """Update and render all active particles."""
    global _particles
    overlay = frame.copy()
    new_particles = []
    
    for p in _particles:
        p["x"] += p["vx"]
        p["y"] += p["vy"]
        p["life"] -= 0.05
        
        if p["life"] > 0:
            alpha = p["life"]
            size = int(5 * alpha)
            c = tuple(int(channel * alpha) for channel in p["color"])
            cv2.circle(overlay, (int(p["x"]), int(p["y"])), size, c, -1, cv2.LINE_AA)
            new_particles.append(p)
            
    _particles = new_particles
    cv2.addWeighted(overlay, 0.4, frame, 0.6, 0, frame)
    return frame


from vision.hand_tracker import HandData


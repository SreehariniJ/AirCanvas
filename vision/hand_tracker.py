"""MediaPipe hand detection — tracking only, no gesture logic."""

import os
import cv2
import numpy as np
import mediapipe as mp
from mediapipe.tasks import python as mp_tasks
from mediapipe.tasks.python import vision as mp_vision
from typing import List, Optional
from core.config import CONFIG
from core.logger import get_logger

log = get_logger("hand_tracker")

# Skeleton connections for drawing
HAND_CONNECTIONS = [
    (0, 1), (1, 2), (2, 3), (3, 4),
    (0, 5), (5, 6), (6, 7), (7, 8),
    (5, 9), (9, 10), (10, 11), (11, 12),
    (9, 13), (13, 14), (14, 15), (15, 16),
    (0, 17), (13, 17), (17, 18), (18, 19), (19, 20),
]

# Landmark colors per hand
HAND_COLORS = [
    ((0, 0, 255), (0, 255, 0)),    # Hand 0: Red points, Green lines
    ((255, 0, 0), (255, 255, 0)),  # Hand 1: Blue points, Cyan lines
]


class HandData:
    """Per-hand detection result."""

    def __init__(self) -> None:
        self.landmarks: List[List[int]] = []
        self.handedness: str = "Unknown"


class HandTracker:
    """Detect up to N hands via MediaPipe Tasks API and provide raw landmark data."""

    def __init__(self) -> None:
        model_path = os.path.join(
            os.path.dirname(os.path.dirname(__file__)), "hand_landmarker.task"
        )
        options = mp_vision.HandLandmarkerOptions(
            base_options=mp_tasks.BaseOptions(model_asset_path=model_path),
            running_mode=mp_vision.RunningMode.IMAGE,
            num_hands=CONFIG.max_hands,
            min_hand_detection_confidence=CONFIG.detection_confidence,
            min_hand_presence_confidence=CONFIG.tracking_confidence,
            min_tracking_confidence=CONFIG.tracking_confidence,
        )
        self._landmarker = mp_vision.HandLandmarker.create_from_options(options)
        self.hands: List[HandData] = [HandData() for _ in range(CONFIG.max_hands)]
        log.info("HandTracker initialised (max_hands=%d)", CONFIG.max_hands)

    def process(self, frame: np.ndarray) -> np.ndarray:
        """Detect hands, populate self.hands consistently by handedness, draw, and return frame."""
        h, w, _ = frame.shape
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb)
        result = self._landmarker.detect(mp_image)

        # Reset
        for hd in self.hands:
            hd.landmarks = []
            hd.handedness = "Unknown"

        if result.hand_landmarks and result.handedness:
            for idx in range(len(result.hand_landmarks)):
                hand_lm = result.hand_landmarks[idx]
                handedness = result.handedness[idx][0].category_name
                
                # Consistently assign: Left -> index 0, Right -> index 1
                # (MediaPipe handedness is mirrored in IMAGE mode, so 'Left' is usually user's right)
                # We'll just stick to a fixed mapping for identity.
                target_idx = 0 if handedness == "Left" else 1
                if target_idx >= CONFIG.max_hands:
                    continue
                    
                hd = self.hands[target_idx]
                hd.handedness = handedness

                # Build landmark list: [id, px, py]
                lm_list: List[List[int]] = []
                for lm_id, lm in enumerate(hand_lm):
                    px, py = int(lm.x * w), int(lm.y * h)
                    lm_list.append([lm_id, px, py])
                hd.landmarks = lm_list

                # Draw skeleton
                pt_color, ln_color = HAND_COLORS[target_idx % len(HAND_COLORS)]
                for c in HAND_CONNECTIONS:
                    if c[0] < len(lm_list) and c[1] < len(lm_list):
                        pt1 = (lm_list[c[0]][1], lm_list[c[0]][2])
                        pt2 = (lm_list[c[1]][1], lm_list[c[1]][2])
                        cv2.line(frame, pt1, pt2, ln_color, 2)
                for pt in lm_list:
                    cv2.circle(frame, (pt[1], pt[2]), 4, pt_color, cv2.FILLED)

        return frame

    @property
    def num_hands(self) -> int:
        return sum(1 for hd in self.hands if len(hd.landmarks) > 0)

    def get_right_hand_id(self) -> Optional[int]:
        for i, hd in enumerate(self.hands):
            if hd.handedness == "Right" and hd.landmarks:
                return i
        return None

    def get_left_hand_id(self) -> Optional[int]:
        for i, hd in enumerate(self.hands):
            if hd.handedness == "Left" and hd.landmarks:
                return i
        return None

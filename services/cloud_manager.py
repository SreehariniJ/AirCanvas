import requests
import json
import threading
from typing import List, Optional
from core.logger import get_logger
from slides.slide_manager import Slide, StrokeData

log = get_logger("cloud")

class CloudManager:
    """Manages synchronization of vector data to the Air Canvas Cloud API."""

    def __init__(self, api_url: str = "http://localhost:8000"):
        self.api_url = api_url
        self.session_name = f"session_{int(time.time())}"
        self.status = "SYNCED"
        self.last_sync_time = time.time()
        self._sync_thread: Optional[threading.Thread] = None

    def sync_slide(self, index: int, slide: Slide):
        """Sync a single slide to the cloud in a background thread."""
        thread = threading.Thread(target=self._perform_sync, args=(index, slide))
        thread.daemon = True
        thread.start()

    def _perform_sync(self, index: int, slide: Slide):
        try:
            # Convert StrokeData to API-compatible JSON
            strokes_data = []
            for s in slide.strokes:
                strokes_data.append({
                    "points_json": json.dumps(s.points),
                    "color_bgr": f"{s.color[0]},{s.color[1]},{s.color[2]}",
                    "thickness": s.thickness,
                    "is_shape": s.is_shape,
                    "shape_type": s.shape_type
                })

            payload = {
                "session_name": self.session_name,
                "index": index,
                "text": slide.text,
                "strokes": strokes_data
            }

            response = requests.post(f"{self.api_url}/slides/", json=payload, timeout=5)
            if response.status_code == 200:
                self.status = "SYNCED"
                self.last_sync_time = time.time()
                log.debug("Slide %d synced to cloud", index)
            else:
                self.status = "ERROR"
                log.warning("Cloud sync failed for slide %d: %s", index, response.text)
        except Exception as e:
            self.status = "OFFLINE"
            log.error("Cloud sync error: %s", e)

import time # For session naming

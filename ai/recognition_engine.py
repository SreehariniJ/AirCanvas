"""Async recognition engine — runs OCR / CNN / Transformer in a background thread."""

import os
import threading
import time
from dataclasses import dataclass, field
from enum import Enum, auto
from typing import Optional
import cv2
import numpy as np
from core.config import CONFIG
from core.logger import get_logger

log = get_logger("recognition")


class RecognitionMode(Enum):
    OCR = auto()
    CNN_DIGIT = auto()
    TRANSFORMER = auto()


@dataclass
class RecognitionResult:
    """Structured output from any recognition mode."""
    text: str = ""
    confidence: float = 0.0
    mode: str = ""
    success: bool = False


class RecognitionEngine:
    """Background-thread AI engine supporting OCR, CNN, and Transformer modes."""

    def __init__(self) -> None:
        self.mode = RecognitionMode.OCR
        self._latest_result = RecognitionResult()
        self._busy = False
        self._lock = threading.Lock()

        # Lazily-loaded models
        self._tesseract_ready = False
        self._cnn_model = None
        self._trocr_model = None
        self._trocr_processor = None
        self._init_tesseract()
        self._init_cnn()

    # ── Initialisation ──

    def _init_tesseract(self) -> None:
        try:
            import pytesseract
            pytesseract.pytesseract.tesseract_cmd = CONFIG.tesseract_path
            self._tesseract_ready = True
            log.info("Tesseract OCR ready")
        except ImportError:
            log.warning("pytesseract not installed — OCR disabled")

    def _init_cnn(self) -> None:
        try:
            import torch
            from ai.models.mnist_cnn import MNISTCNN
            weight_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), "mnist_cnn.pth")
            if os.path.exists(weight_path):
                self._cnn_model = MNISTCNN()
                self._cnn_model.load_state_dict(torch.load(weight_path, map_location="cpu"))
                self._cnn_model.eval()
                log.info("CNN digit model loaded")
            else:
                log.warning("mnist_cnn.pth not found — CNN disabled")
        except ImportError:
            log.warning("torch not installed — CNN disabled")

    def _ensure_transformer(self) -> None:
        """Load TrOCR on first use (heavy model)."""
        if self._trocr_model is not None:
            return
        try:
            from transformers import TrOCRProcessor, VisionEncoderDecoderModel
            model_name = "microsoft/trocr-base-handwritten"
            log.info("Loading TrOCR model: %s", model_name)
            self._trocr_processor = TrOCRProcessor.from_pretrained(model_name)
            self._trocr_model = VisionEncoderDecoderModel.from_pretrained(model_name)
            self._trocr_model.eval()
            log.info("TrOCR model loaded")
        except ImportError:
            log.warning("transformers not installed — TrOCR disabled")

    # ── Public API ──

    @property
    def busy(self) -> bool:
        return self._busy

    @property
    def result(self) -> RecognitionResult:
        with self._lock:
            return self._latest_result

    def recognise_async(self, image: np.ndarray) -> None:
        """Run recognition in background thread. Non-blocking."""
        if self._busy:
            return
        t = threading.Thread(target=self._run, args=(image.copy(),), daemon=True)
        t.start()

    def _run(self, image: np.ndarray) -> None:
        self._busy = True
        try:
            if self.mode == RecognitionMode.OCR:
                res = self._ocr(image)
            elif self.mode == RecognitionMode.CNN_DIGIT:
                res = self._cnn(image)
            elif self.mode == RecognitionMode.TRANSFORMER:
                res = self._transformer(image)
            else:
                res = RecognitionResult()
            with self._lock:
                self._latest_result = res
        except Exception as exc:
            log.error("Recognition error: %s", exc)
        finally:
            self._busy = False

    # ── Mode implementations ──

    def _ocr(self, image: np.ndarray) -> RecognitionResult:
        if not self._tesseract_ready:
            return RecognitionResult(text="[Tesseract not available]", mode="OCR")
        import pytesseract
        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY) if len(image.shape) == 3 else image
        _, thresh = cv2.threshold(gray, 30, 255, cv2.THRESH_BINARY)
        text = pytesseract.image_to_string(thresh, config="--psm 7").strip()
        if not text:
            text = "[No text detected]"
        return RecognitionResult(text=text, mode="OCR", success=bool(text and text != "[No text detected]"))

    def _cnn(self, image: np.ndarray) -> RecognitionResult:
        if self._cnn_model is None:
            return RecognitionResult(text="[CNN not available]", mode="CNN")
        import torch
        import torch.nn.functional as F
        from ai.models.mnist_cnn import preprocess_for_cnn
        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY) if len(image.shape) == 3 else image
        tensor = preprocess_for_cnn(gray)
        with torch.no_grad():
            out = self._cnn_model(tensor)
            probs = F.softmax(out, dim=1)
            conf, pred = probs.max(1)
        return RecognitionResult(text=str(pred.item()), confidence=conf.item(), mode="CNN", success=True)

    def _transformer(self, image: np.ndarray) -> RecognitionResult:
        self._ensure_transformer()
        if self._trocr_model is None or self._trocr_processor is None:
            return RecognitionResult(text="[TrOCR not available]", mode="Transformer")
        from PIL import Image as PILImage
        if len(image.shape) == 3:
            pil = PILImage.fromarray(cv2.cvtColor(image, cv2.COLOR_BGR2RGB))
        else:
            pil = PILImage.fromarray(image)
        inputs = self._trocr_processor(images=pil, return_tensors="pt")
        import torch
        with torch.no_grad():
            generated = self._trocr_model.generate(**inputs.data)
        text = self._trocr_processor.batch_decode(generated, skip_special_tokens=True)[0].strip()
        if not text:
            text = "[No text detected]"
        return RecognitionResult(text=text, mode="Transformer", success=bool(text and text != "[No text detected]"))

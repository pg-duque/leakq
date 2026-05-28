from __future__ import annotations

import logging
from dataclasses import dataclass
from pathlib import Path
from typing import Optional, Tuple

import cv2
import numpy as np

from capture.screen import CaptureRegion


logger = logging.getLogger("leakq.detection")


@dataclass(frozen=True)
class DetectionResult:
    found: bool
    confidence: float
    center: Optional[Tuple[int, int]]
    bbox: Optional[Tuple[int, int, int, int]]  # x, y, w, h (absolute screen coords)


class TemplateNotFoundError(RuntimeError):
    pass


class TemplateMatcher:
    """
    Classical template matching (OpenCV) for LeakQ.

    - Single template (MVP)
    - Single scale (MVP)
    - No tracking
    - No retries
    """

    def __init__(
        self,
        template_path: str,
        threshold: float = 0.85,
        grayscale: bool = True,
    ):
        self.template_path = Path(template_path)
        self.threshold = float(threshold)
        self.grayscale = grayscale

        if not self.template_path.exists():
            raise TemplateNotFoundError(f"Template not found: {self.template_path}")

        self.template = self._load_template(self.template_path)
        self.th, self.tw = self.template.shape[:2]

        logger.info(
            "TemplateMatcher initialized | template=%s | threshold=%.2f | size=%sx%s",
            self.template_path.name,
            self.threshold,
            self.tw,
            self.th,
        )

    def _load_template(self, path: Path) -> np.ndarray:
        flag = cv2.IMREAD_GRAYSCALE if self.grayscale else cv2.IMREAD_COLOR
        img = cv2.imread(str(path), flag)

        if img is None:
            raise TemplateNotFoundError(f"Failed to load template image: {path}")

        return img

    def match(
        self,
        frame: np.ndarray,
        region: CaptureRegion,
    ) -> DetectionResult:
        """
        Args:
            frame: image captured from ScreenCapturer (ROI only)
            region: CaptureRegion used to grab the frame (for absolute coords)

        Returns:
            DetectionResult
        """
        if frame is None or frame.size == 0:
            return DetectionResult(False, 0.0, None, None)

        # Ensure grayscale consistency
        if self.grayscale and frame.ndim == 3:
            frame_gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        else:
            frame_gray = frame

        fh, fw = frame_gray.shape[:2]

        # Template larger than frame → impossible
        if self.th > fh or self.tw > fw:
            logger.debug("Template larger than frame, skipping match")
            return DetectionResult(False, 0.0, None, None)

        result = cv2.matchTemplate(
            frame_gray,
            self.template,
            cv2.TM_CCOEFF_NORMED,
        )

        min_val, max_val, min_loc, max_loc = cv2.minMaxLoc(result)
        
        logger.debug(
             "Template match confidence=%.3f (threshold=%.2f)",
             max_val,
             self.threshold,
)

        if max_val < self.threshold:
            return DetectionResult(False, max_val, None, None)

        # Match found
        top_left_x = max_loc[0]
        top_left_y = max_loc[1]

        # Convert to absolute screen coordinates
        abs_x = region.left + top_left_x
        abs_y = region.top + top_left_y

        center_x = abs_x + self.tw // 2
        center_y = abs_y + self.th // 2

        bbox = (abs_x, abs_y, self.tw, self.th)

        return DetectionResult(
            found=True,
            confidence=max_val,
            center=(center_x, center_y),
            bbox=bbox,
        )

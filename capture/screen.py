from __future__ import annotations

import json
import logging
import os
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, Optional, Tuple

import numpy as np
import mss


logger = logging.getLogger("leakq.capture")


@dataclass(frozen=True)
class CaptureRegion:
    left: int
    top: int
    width: int
    height: int

    @property
    def right(self) -> int:
        return self.left + self.width

    @property
    def bottom(self) -> int:
        return self.top + self.height

    def to_mss_dict(self) -> Dict[str, int]:
        return {"left": self.left, "top": self.top, "width": self.width, "height": self.height}


class ScreenCaptureError(RuntimeError):
    pass


def _clamp_int(value: int, min_value: int, max_value: int) -> int:
    return max(min_value, min(value, max_value))


def _safe_float(v: Any, name: str) -> float:
    try:
        return float(v)
    except Exception as e:
        raise ScreenCaptureError(f"Invalid float for '{name}': {v!r}") from e


def _safe_int(v: Any, name: str) -> int:
    try:
        return int(v)
    except Exception as e:
        raise ScreenCaptureError(f"Invalid int for '{name}': {v!r}") from e


def _ensure_dir(path: str) -> None:
    Path(path).mkdir(parents=True, exist_ok=True)


def _merge_dict(base: dict, override: dict) -> dict:
    result = base.copy()
    for key, value in override.items():
        if isinstance(value, dict) and isinstance(result.get(key), dict):
            result[key] = _merge_dict(result[key], value)
        else:
            result[key] = value
    return result


def load_settings(settings_path: str) -> Dict[str, Any]:
    p = Path(settings_path)
    if not p.exists():
        raise ScreenCaptureError(f"settings file not found: {settings_path}")

    try:
        settings = json.loads(p.read_text(encoding="utf-8"))
    except Exception as e:
        raise ScreenCaptureError(
            f"failed to parse settings json: {settings_path}"
        ) from e

    # -----------------------------
    # Apply preset (if any)
    # -----------------------------
    preset_name = settings.get("preset")
    presets = settings.get("presets", {})

    if preset_name:
        preset = presets.get(preset_name)
        if not preset:
            raise ScreenCaptureError(f"Preset not found: {preset_name}")

        logger.info("Applying preset: %s", preset_name)
        settings = _merge_dict(settings, preset)

    return settings


def list_monitors() -> list[Dict[str, int]]:
    """
    Returns MSS monitor dicts. Index 0 is the virtual screen (all monitors).
    Index 1..N are physical monitors.
    """
    with mss.mss() as sct:
        return [dict(m) for m in sct.monitors]
    

def resolve_region(settings: Dict[str, Any], monitors: Optional[list[Dict[str, int]]] = None) -> Tuple[int, CaptureRegion]:
    """
    Convert region settings (relative or absolute) into a concrete CaptureRegion
    for the specified monitor.
    """
    cap = settings.get("capture", {})
    monitor_index = _safe_int(cap.get("monitor", 1), "capture.monitor")

    if monitors is None:
        monitors = list_monitors()

    if monitor_index < 0 or monitor_index >= len(monitors):
        raise ScreenCaptureError(
            f"capture.monitor out of range: {monitor_index}. Available: 0..{len(monitors)-1}"
        )

    mon = monitors[monitor_index]
    mon_left = int(mon["left"])
    mon_top = int(mon["top"])
    mon_width = int(mon["width"])
    mon_height = int(mon["height"])

    region_cfg = cap.get("region", {}) or {}
    mode = str(region_cfg.get("mode", "relative")).lower().strip()

    if mode not in ("relative", "absolute"):
        raise ScreenCaptureError("capture.region.mode must be 'relative' or 'absolute'")

    if mode == "absolute":
        left = _safe_int(region_cfg.get("left", mon_left), "capture.region.left")
        top = _safe_int(region_cfg.get("top", mon_top), "capture.region.top")
        width = _safe_int(region_cfg.get("width", mon_width), "capture.region.width")
        height = _safe_int(region_cfg.get("height", mon_height), "capture.region.height")
    else:
        # relative: 0..1 within monitor bounds
        left_r = _safe_float(region_cfg.get("left", 0.35), "capture.region.left")
        top_r = _safe_float(region_cfg.get("top", 0.35), "capture.region.top")
        width_r = _safe_float(region_cfg.get("width", 0.30), "capture.region.width")
        height_r = _safe_float(region_cfg.get("height", 0.30), "capture.region.height")

        # clamp ratios
        left_r = max(0.0, min(left_r, 1.0))
        top_r = max(0.0, min(top_r, 1.0))
        width_r = max(0.0, min(width_r, 1.0))
        height_r = max(0.0, min(height_r, 1.0))

        left = mon_left + int(round(mon_width * left_r))
        top = mon_top + int(round(mon_height * top_r))
        width = int(round(mon_width * width_r))
        height = int(round(mon_height * height_r))

    # sanitize
    width = max(1, width)
    height = max(1, height)

    # clamp to monitor bounds
    left = _clamp_int(left, mon_left, mon_left + mon_width - 1)
    top = _clamp_int(top, mon_top, mon_top + mon_height - 1)

    # ensure region doesn't overflow
    max_width = (mon_left + mon_width) - left
    max_height = (mon_top + mon_height) - top
    width = _clamp_int(width, 1, max_width)
    height = _clamp_int(height, 1, max_height)

    region = CaptureRegion(left=left, top=top, width=width, height=height)
    return monitor_index, region


class ScreenCapturer:
    """
    Lightweight region-based screen capture:
    - Uses MSS (fast, OS-level)
    - Captures a configured region only (ROI)
    - Optionally converts to grayscale
    - Optionally downsamples
    """

    def __init__(self, settings: Dict[str, Any]):
        self.settings = settings
        self.cap_cfg = settings.get("capture", {}) or {}
        self.debug_cfg = settings.get("debug", {}) or {}

        self.grayscale = bool(self.cap_cfg.get("grayscale", True))
        self.downscale = float(self.cap_cfg.get("downscale", 1.0))
        if self.downscale <= 0 or self.downscale > 1.0:
            raise ScreenCaptureError("capture.downscale must be within (0, 1]")

        self.save_frames = bool(self.debug_cfg.get("save_frames", False))
        self.save_every_n = int(self.debug_cfg.get("save_every_n", 30))
        self.output_dir = str(self.debug_cfg.get("output_dir", "debug_frames"))

        if self.save_frames:
            _ensure_dir(self.output_dir)

        self._frame_idx = 0
        self._monitors = list_monitors()
        self.monitor_index, self.region = resolve_region(self.settings, self._monitors)

        logger.info("ScreenCapturer initialized | monitor=%s | region=%s", self.monitor_index, self.region)

    def refresh_region(self) -> None:
        """Re-resolve region (useful if monitor layout changed)."""
        self._monitors = list_monitors()
        self.monitor_index, self.region = resolve_region(self.settings, self._monitors)
        logger.info("Region refreshed | monitor=%s | region=%s", self.monitor_index, self.region)

    def grab(self) -> np.ndarray:
        """
        Returns:
            frame: numpy array
                - if grayscale=True -> shape (H, W), dtype uint8
                - else -> shape (H, W, 3) BGR order, dtype uint8
        """
        self._frame_idx += 1

        with mss.mss() as sct:
            raw = sct.grab(self.region.to_mss_dict())

        # MSS gives BGRA
        frame = np.asarray(raw, dtype=np.uint8)

        # Drop alpha
        frame_bgr = frame[..., :3]

        if self.grayscale:
            # fast grayscale without cv2 dependency here
            # BGR -> Y (approx)
            b = frame_bgr[..., 0].astype(np.uint16)
            g = frame_bgr[..., 1].astype(np.uint16)
            r = frame_bgr[..., 2].astype(np.uint16)
            gray = ((29 * b + 150 * g + 77 * r) >> 8).astype(np.uint8)  # ~0.114B +0.587G +0.299R
            out = gray
        else:
            out = frame_bgr

        if self.downscale < 1.0:
            out = self._resize_nearest(out, self.downscale)

        if self.save_frames and (self._frame_idx % self.save_every_n == 0):
            self._save_debug_frame(out, self._frame_idx)

        return out

    def _resize_nearest(self, img: np.ndarray, scale: float) -> np.ndarray:
        """
        Simple nearest-neighbor resize to avoid adding OpenCV dependency in capture module.
        Detection module can use cv2 if needed.
        """
        if scale == 1.0:
            return img

        h, w = img.shape[:2]
        new_w = max(1, int(round(w * scale)))
        new_h = max(1, int(round(h * scale)))

        y_idx = (np.linspace(0, h - 1, new_h)).astype(np.int32)
        x_idx = (np.linspace(0, w - 1, new_w)).astype(np.int32)

        if img.ndim == 2:
            return img[y_idx][:, x_idx]
        return img[y_idx][:, x_idx, :]

    def _save_debug_frame(self, img: np.ndarray, idx: int) -> None:
        """
        Saves frames as .npy to keep dependencies minimal.
        If you want PNGs, do it in a separate debug utility using cv2 or PIL.
        """
        path = os.path.join(self.output_dir, f"frame_{idx:06d}.npy")
        try:
            np.save(path, img)
            logger.debug("Saved debug frame: %s", path)
        except Exception as e:
            logger.warning("Failed to save debug frame %s: %s", path, e)


def setup_logging(logs_dir: str = "logs", level: int = logging.INFO) -> None:
    _ensure_dir(logs_dir)
    log_path = os.path.join(logs_dir, "leakq.log")

    logging.basicConfig(
        level=level,
        format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
        handlers=[
            logging.FileHandler(log_path, encoding="utf-8"),
            logging.StreamHandler()
        ],
    )
    logger.info("Logging initialized | %s", log_path)

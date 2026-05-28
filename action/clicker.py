from __future__ import annotations

import logging
import random
import time
from typing import Tuple

import pyautogui


logger = logging.getLogger("leakq.action")

# Basic safety: moving the mouse to a screen corner aborts PyAutoGUI actions.
pyautogui.FAILSAFE = True
pyautogui.PAUSE = 0.0


class Clicker:
    """
    Human-like mouse movement + single click executor.

    Safety design rules:
    - One movement per action
    - One click only
    - No retries
    - No tracking
    - No deterministic timing
    """

    def __init__(
        self,
        mouse_mode: str = "move_and_click",
        move_duration_range: Tuple[float, float] = (0.15, 0.40),
        pre_click_delay_range: Tuple[float, float] = (0.15, 0.35),
        post_click_delay_range: Tuple[float, float] = (0.05, 0.20),
        offset_radius_px: int = 6,
    ):
        self.mouse_mode = mouse_mode
        self.move_duration_range = move_duration_range
        self.pre_click_delay_range = pre_click_delay_range
        self.post_click_delay_range = post_click_delay_range
        self.offset_radius_px = int(offset_radius_px)

        logger.info(
            "Clicker initialized | mode=%s | offset_radius=%dpx",
            self.mouse_mode,
            self.offset_radius_px,
        )

    def execute(self, target: Tuple[int, int]) -> None:
        """
        Execute mouse action based on configured mode.

        This method MUST be called at most once per valid detection.
        """
        if self.mouse_mode == "disabled":
            logger.info("Clicker disabled | no action taken")
            return

        x, y = self._apply_offset(target)

        if self.mouse_mode == "click_only":
            self._human_sleep(self.pre_click_delay_range)
            self._click(x, y)
            self._human_sleep(self.post_click_delay_range)
            return

        if self.mouse_mode == "move_and_click":
            self._move_mouse(x, y)
            self._human_sleep(self.pre_click_delay_range)
            self._click(x, y)
            self._human_sleep(self.post_click_delay_range)
            return

        logger.warning("Unknown mouse_mode '%s' | no action taken", self.mouse_mode)

    def _apply_offset(self, target: Tuple[int, int]) -> Tuple[int, int]:
        """
        Apply small random offset so we don't always click the exact same pixel.
        """
        x, y = target

        if self.offset_radius_px <= 0:
            return x, y

        dx = random.randint(-self.offset_radius_px, self.offset_radius_px)
        dy = random.randint(-self.offset_radius_px, self.offset_radius_px)

        return x + dx, y + dy

    def _move_mouse(self, x: int, y: int) -> None:
        duration = random.uniform(*self.move_duration_range)

        logger.debug(
            "Moving mouse | target=(%d,%d) | duration=%.3fs",
            x,
            y,
            duration,
        )

        pyautogui.moveTo(x, y, duration=duration)

    def _click(self, x: int, y: int) -> None:
        logger.info("Click executed")
        pyautogui.click(x=x, y=y, button="left")

    @staticmethod
    def _human_sleep(delay_range: Tuple[float, float]) -> None:
        delay = random.uniform(*delay_range)
        time.sleep(delay)

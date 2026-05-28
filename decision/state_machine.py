from __future__ import annotations

import logging
import time
from enum import Enum, auto
from typing import Optional

from detection.template_match import DetectionResult


logger = logging.getLogger("leakq.decision")


class LeakQState(Enum):
    IDLE = auto()
    ARMED = auto()
    DETECTED = auto()
    CLICKED = auto()
    COOLDOWN = auto()


class StateMachine:
    """
    Finite state machine for LeakQ.

    Safety guarantees:
    - One click per valid detection
    - No retries
    - No tracking
    - Mandatory silence after action
    """

    def __init__(
        self,
        cooldown_seconds: float = 10.0,
        confirmations_required: int = 2,
        debounce_seconds: float = 0.35,
    ):
        self.cooldown_seconds = float(cooldown_seconds)

        self.state: LeakQState = LeakQState.IDLE
        self._last_action_ts: Optional[float] = None

        self._confirmations_required = max(1, int(confirmations_required))
        self._confirmations = 0

        # Stored only for debug / logging. NOT used for tracking.
        self._last_center = None

        self._debounce_seconds = float(debounce_seconds)
        self._first_detected_ts: Optional[float] = None

        logger.info(
            "StateMachine initialized | cooldown=%.1fs | confirmations=%d | debounce=%.2fs",
            self.cooldown_seconds,
            self._confirmations_required,
            self._debounce_seconds,
        )

    # -------- External controls --------

    def set_armed(self, armed: bool) -> None:
        if armed:
            if self.state == LeakQState.IDLE:
                self.state = LeakQState.ARMED
                logger.info("State -> ARMED")
        else:
            self.state = LeakQState.IDLE
            logger.info("State -> IDLE")

    def is_armed(self) -> bool:
        return self.state != LeakQState.IDLE

    # -------- Core logic --------

    def update(self, detection: DetectionResult) -> bool:
        """
        Returns True exactly once when a click should be executed.
        """
        now = time.monotonic()

        if self.state == LeakQState.IDLE:
            return False

        if self.state == LeakQState.ARMED:
            if detection.found:
                if self._first_detected_ts is None:
                    self._first_detected_ts = now

                self._confirmations += 1
                self._last_center = detection.center

                visible_time = now - self._first_detected_ts

                logger.debug(
                    "Detection confirmations %d/%d | visible_time=%.3fs",
                    self._confirmations,
                    self._confirmations_required,
                    visible_time,
                )

                if (
                    self._confirmations >= self._confirmations_required
                    and visible_time >= self._debounce_seconds
                ):
                    self.state = LeakQState.DETECTED
                    logger.info(
                        "State -> DETECTED | confidence=%.3f | visible_time=%.2fs",
                        detection.confidence,
                        visible_time,
                    )
            else:
                self._confirmations = 0
                self._first_detected_ts = None
                self._last_center = None

            return False

        if self.state == LeakQState.DETECTED:
            self.state = LeakQState.CLICKED
            self._last_action_ts = now

            self._confirmations = 0
            self._first_detected_ts = None
            self._last_center = None

            logger.info("State -> CLICKED")
            return True

        if self.state == LeakQState.CLICKED:
            self.state = LeakQState.COOLDOWN
            logger.info("State -> COOLDOWN")
            return False

        if self.state == LeakQState.COOLDOWN:
            if self._last_action_ts is None:
                self.state = LeakQState.ARMED
                logger.warning("Cooldown without timestamp, resetting to ARMED")
                return False

            if now - self._last_action_ts >= self.cooldown_seconds:
                self.state = LeakQState.ARMED
                logger.info("Cooldown finished | State -> ARMED")

            return False

        return False

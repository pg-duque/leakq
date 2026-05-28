from __future__ import annotations

import time
import logging
import threading

from capture.screen import load_settings, setup_logging, ScreenCapturer
from detection.template_match import TemplateMatcher
from decision.state_machine import StateMachine
from action.clicker import Clicker
from ui.tray import TrayUI
from ui.hotkey import HotkeyListener
from leakq_utils.paths import resource_path


logger = logging.getLogger("leakq.main")


def main() -> None:
    settings = load_settings(resource_path("config/settings.json"))
    setup_logging(
        settings["paths"]["logs_dir"],
        level=logging.INFO,
    )

    logger.info("LeakQ starting up")

    capturer = ScreenCapturer(settings)

    matcher = TemplateMatcher(
        template_path=resource_path(
            f'{settings["paths"]["templates_dir"]}/accept_button.png'
        ),
        threshold=settings.get("detection", {}).get("threshold", 0.85),
    )

    state_machine = StateMachine(
        cooldown_seconds=settings["safety"]["cooldown_seconds"],
        confirmations_required=settings.get("detection", {}).get(
            "confirmations_required", 2
        ),
    )

    clicker = Clicker(
        mouse_mode=settings["safety"]["mouse_mode"]
    )

    state_machine.set_armed(settings["safety"]["enabled_by_default"])

    exit_event = threading.Event()

    # ---- Tray UI ----
    tray = TrayUI(
        is_armed_fn=state_machine.is_armed,
        set_armed_fn=state_machine.set_armed,
        on_exit_fn=lambda: exit_event.set(),
    )

    threading.Thread(target=tray.run, daemon=True).start()

    hotkey = HotkeyListener(
        hotkey=settings.get("hotkey", {}).get("toggle", "ctrl+alt+q"),
        is_armed_fn=state_machine.is_armed,
        set_armed_fn=state_machine.set_armed,
        enabled=settings.get("hotkey", {}).get("enabled", False),
    )
    hotkey.start()

    fps = max(0.5, float(settings["capture"]["fps"]))
    frame_delay = 1.0 / fps

    logger.info(
        "Main loop started | fps=%.2f | mouse_mode=%s",
        fps,
        settings["safety"]["mouse_mode"],
    )

    try:
        while not exit_event.is_set():
            loop_start = time.monotonic()

            frame = capturer.grab()
            detection = matcher.match(frame, capturer.region)

            should_click = state_machine.update(detection)

            if should_click:
                center = detection.center
                if center is not None:
                    logger.info("Action triggered")
                    clicker.execute(center)

            elapsed = time.monotonic() - loop_start
            time.sleep(max(0.0, frame_delay - elapsed))

    except KeyboardInterrupt:
        logger.info("LeakQ stopped by user")

    except Exception:
        logger.exception("Unhandled exception in main loop")

    finally:
        logger.info("LeakQ shutdown initiated")
        tray.stop()
        hotkey.stop()
        logger.info("LeakQ shutdown complete")


if __name__ == "__main__":
    main()

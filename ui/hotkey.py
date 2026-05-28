import logging
from typing import Callable

import keyboard


logger = logging.getLogger("leakq.ui.hotkey")


class HotkeyListener:
    """
    Global hotkey listener for LeakQ.
    """

    def __init__(
        self,
        hotkey: str,
        is_armed_fn: Callable[[], bool],
        set_armed_fn: Callable[[bool], None],
        enabled: bool = True,
    ):
        self.hotkey = hotkey
        self._is_armed = is_armed_fn
        self._set_armed = set_armed_fn
        self.enabled = enabled

    def start(self) -> None:
        if not self.enabled:
            logger.info("Hotkey disabled")
            return

        keyboard.add_hotkey(self.hotkey, self._on_hotkey)
        logger.info("Hotkey registered | key=%s", self.hotkey)

    def stop(self) -> None:
        if self.enabled:
            keyboard.remove_hotkey(self.hotkey)
            logger.info("Hotkey unregistered | key=%s", self.hotkey)

    def _on_hotkey(self) -> None:
        new_state = not self._is_armed()
        self._set_armed(new_state)
        logger.info("Hotkey toggle | armed=%s", new_state)

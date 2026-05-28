from __future__ import annotations

import logging
import os
from typing import Callable

import pystray
from PIL import Image
from pystray import MenuItem as Item


logger = logging.getLogger("leakq.ui")


class TrayUI:
    """
    System tray UI for LeakQ.
    Provides ON / OFF toggle and Exit.
    """

    def __init__(
        self,
        is_armed_fn: Callable[[], bool],
        set_armed_fn: Callable[[bool], None],
        on_exit_fn: Callable[[], None],
    ):
        self._is_armed = is_armed_fn
        self._set_armed = set_armed_fn
        self._on_exit = on_exit_fn

        self.icon = pystray.Icon(
            "LeakQ",
            self._load_icon(),
            "LeakQ",
            self._create_menu(),
        )

    def run(self) -> None:
        logger.info("Tray UI started")
        self.icon.run()

    def stop(self) -> None:
        logger.info("Tray UI stopped")
        self.icon.stop()

    def _toggle(self, icon, item) -> None:
        new_state = not self._is_armed()
        self._set_armed(new_state)
        logger.info("Tray toggle | armed=%s", new_state)
        icon.update_menu()

    def _exit(self, icon, item) -> None:
        logger.info("Tray exit requested")
        self._on_exit()
        icon.stop()

    def _create_menu(self):
        return pystray.Menu(
            Item(
                lambda _: "Armed" if self._is_armed() else "Disarmed",
                None,
                enabled=False,
            ),
            Item("Toggle ON / OFF", self._toggle),
            Item("Exit LeakQ", self._exit),
        )

    @staticmethod
    def _load_icon() -> Image.Image:
        """
        Load LeakQ icon from assets/leakq.ico.
        """
        base_dir = os.path.dirname(os.path.abspath(__file__))
        icon_path = os.path.join(base_dir, "..", "assets", "leakq.ico")

        return Image.open(icon_path)

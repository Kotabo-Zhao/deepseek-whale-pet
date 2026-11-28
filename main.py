"""Entry point for DeepSeek Whale-Chan Desktop Pet (Windows 11)."""

from __future__ import annotations

import sys

from src.config import ConfigManager, get_resource_path
from src.win_utils import enable_windows_dpi_awareness


def main() -> int:
    enable_windows_dpi_awareness()

    from PyQt6.QtGui import QIcon
    from PyQt6.QtWidgets import QApplication

    from src.ui.pet_window import WhalePetWindow

    app = QApplication(sys.argv)
    app.setApplicationName("DeepSeekWhalePet")
    app.setQuitOnLastWindowClosed(False)

    icon_path = get_resource_path("assets/icon.png")
    if icon_path.exists():
        app.setWindowIcon(QIcon(str(icon_path)))

    config_manager = ConfigManager()
    pet = WhalePetWindow(config_manager)
    pet.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())

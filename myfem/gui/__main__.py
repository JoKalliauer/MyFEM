# AI created the file
# Author: Copilot
# Copyright, License: GPLv3
# Created: 2026-11-22

# Last Changes:
# YYYY-MM-DD HH:mm CET: Author: Changes
# 2026-11-22 18:45 CET: Copilot: Added the GUI application entry point
# 2026-11-23 22:17 CET: Copilot: Filtered repetitive Wayland text-input warnings
# 2026-11-27 20:17 CET: Copilot: Opens a supplied .mfs path at startup
# 2026-12-22 17:08 CET: Claude Opus 5.6: Shows the MyFEM icon
# 2026-12-23 21:32 CET: Claude Opus 5.6: Names its desktop entry, so that Wayland shows the icon
# 2026-12-25 08:46 CET: Claude Opus 5.6: Uses the desktop entry of the Flatpak
# 2026-12-26 16:31 CET: Claude Opus 5.6: Opens IQ 100 files (.esw)
# 2026-12-27 11:20 CET: Claude Opus 5.6: Offers unsaved scripts after a crash

import ctypes
import os
import sys
from pathlib import Path

from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QApplication

from myfem.gui.main_window import MainWindow

_APPLICATION_ICON = Path(__file__).parent / "icons" / "myfem.ico"


def _configure_wayland_textinput_logging() -> None:
    if not os.environ.get("WAYLAND_DISPLAY"):
        return

    rule = "qt.qpa.wayland.textinput.warning=false"
    rules = os.environ.get("QT_LOGGING_RULES", "").strip()
    existing_rules = [
        item.strip() for item in rules.replace("\n", ";").split(";") if item.strip()
    ]
    if any(
        item.startswith("qt.qpa.wayland.textinput.warning=") for item in existing_rules
    ):
        return

    os.environ["QT_LOGGING_RULES"] = f"{rules};{rule}" if rules else rule


def _use_own_taskbar_icon() -> None:
    """Keep Windows from showing the Python icon in the taskbar."""
    if sys.platform == "win32":
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("MyFEM.MyFEM")


def main() -> int:
    _configure_wayland_textinput_logging()
    _use_own_taskbar_icon()
    application = QApplication(sys.argv)
    # Wayland takes the icon from the installed myfem.desktop, not from the window.
    application.setDesktopFileName(os.environ.get("FLATPAK_ID", "myfem"))
    application.setWindowIcon(QIcon(str(_APPLICATION_ICON)))
    window = MainWindow()
    window.show()
    if not window.offer_recovery() and len(sys.argv) > 1:
        script_path = Path(sys.argv[-1]).expanduser()
        if script_path.suffix.lower() in (".mfs", ".esw", ".inp"):
            window.open_script_path(script_path)
    return application.exec()


if __name__ == "__main__":
    raise SystemExit(main())

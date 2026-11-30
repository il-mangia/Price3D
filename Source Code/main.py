#!/usr/bin/env python3
"""
Price3D - 3D Printing Price Calculator
Main entry point.
"""

import sys
from pathlib import Path

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QIcon, QPixmap
from PyQt6.QtWidgets import QApplication, QSplashScreen

from price3d import (
    APP_VERSION,
    APP_NAME,
    DATA_DIR,
    PROFILES_DIR,
    CONFIG_FILE,
    LOGO_FILE,
    run_first_run_wizard,
    load_config,
    save_config,
    get_current_language,
    set_language,
    check_for_updates,
)
from price3d.ui.main_window import PriceCalculator
from price3d.ui.wizard import FirstRunWizard


def setup_directories() -> None:
    """Ensure data directories exist."""
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    PROFILES_DIR.mkdir(parents=True, exist_ok=True)


def check_first_run() -> bool:
    """Check if this is the first run."""
    config = load_config()
    return not config.get("first_run_done", False)


def main() -> int:
    """Main application entry point."""
    # Set up high DPI scaling
    QApplication.setHighDpiScaleFactorRoundingPolicy(
        Qt.HighDpiScaleFactorRoundingPolicy.PassThrough
    )

    app = QApplication(sys.argv)
    app.setApplicationName(APP_NAME)
    app.setApplicationVersion(APP_VERSION)
    app.setOrganizationName("il-mangia")

    # Setup directories
    setup_directories()

    # Load language preference
    config = load_config()
    saved_lang = config.get("language", "en")
    set_language(saved_lang)

    # Show splash screen
    splash = None
    if LOGO_FILE.exists():
        pixmap = QPixmap(str(LOGO_FILE))
        splash = QSplashScreen(pixmap)
        splash.showMessage(
            f"{APP_NAME} v{APP_VERSION}\nCaricamento...",
            Qt.AlignmentFlag.AlignBottom | Qt.AlignmentFlag.AlignHCenter,
            Qt.GlobalColor.white,
        )
        splash.show()
        app.processEvents()

    # Check for first run
    if check_first_run():
        if splash:
            splash.close()
        wizard = FirstRunWizard()
        result = wizard.exec()
        if result != wizard.DialogCode.Accepted:
            return 0  # User cancelled

        # Reload config after wizard
        config = load_config()
        saved_lang = config.get("language", "en")
        set_language(saved_lang)

        # Show splash again for main window
        if LOGO_FILE.exists():
            pixmap = QPixmap(str(LOGO_FILE))
            splash = QSplashScreen(pixmap)
            splash.showMessage(
                f"{APP_NAME} v{APP_VERSION}\nCaricamento...",
                Qt.AlignmentFlag.AlignBottom | Qt.AlignmentFlag.AlignHCenter,
                Qt.GlobalColor.white,
            )
            splash.show()
            app.processEvents()

    # Create and show main window
    window = PriceCalculator()

    # Finish splash
    if splash:
        splash.finish(window)

    window.show()

    # Start update check in background (handled by PriceCalculator)

    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
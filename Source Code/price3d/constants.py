"""Constants for Price3D application."""

import os
import sys
from pathlib import Path

# Application metadata
APP_NAME = "Price3D"
APP_VERSION = "1.4.0-beta"
REPO = "il-mangia/Price3D"

# Determine base directory (works for both source and PyInstaller frozen)
if getattr(sys, "frozen", False):
    BASE_DIR = Path(sys.executable).parent
else:
    BASE_DIR = Path(__file__).resolve().parent.parent

# Per-OS data directory
if sys.platform == "win32":
    DATA_DIR = Path(os.getenv("APPDATA", Path.home() / "AppData" / "Roaming")) / APP_NAME
else:
    DATA_DIR = Path.home() / "Documents" / APP_NAME

# Subdirectories and files
PROFILES_DIR = DATA_DIR / "profiles"
CONFIG_FILE = DATA_DIR / "config.json"
SETTINGS_FILE = DATA_DIR / "settings.json"
COMPANY_LOGO_FILE = DATA_DIR / "company_logo.png"
TICK_FILE = DATA_DIR / "tick.png"
LANGUAGES_FILE = BASE_DIR / "languages.json"
LOGO_FILE = BASE_DIR / "Logo.png"

# Default profile
DEFAULT_PROFILE = {
    "name": "Default",
    "energy_cost": 0.25,
    "printer_power": 120,
    "material_cost": 20.0,
    "design_rate": 30.0,
    "pc_power": 60,
    "usura_ammortamento": 0.0,
}

# UI constants
SPLASH_TIMEOUT_MS = 2000
UPDATE_CHECK_TIMEOUT_S = 8

# Default language
DEFAULT_LANGUAGE = "en"

# Supported languages
SUPPORTED_LANGUAGES = ["en", "it", "es", "fr"]

# GitHub API
GITHUB_API_URL = "https://api.github.com/repos/il-mangia/Price3D/releases/latest"
"""Utility functions for Price3D."""

import json
import os
import re
import shutil
import urllib.request
from pathlib import Path
from typing import Any, Dict, List, Optional

from price3d.constants import (
    BASE_DIR,
    COMPANY_LOGO_FILE,
    CONFIG_FILE,
    DATA_DIR,
    DEFAULT_PROFILE,
    LOGO_FILE,
    PROFILES_DIR,
    REPO,
    SETTINGS_FILE,
    TICK_FILE,
    UPDATE_CHECK_TIMEOUT_S,
)


def euro(val: float) -> str:
    """Format a value as Euro currency string."""
    return f"{val:,.2f} €".replace(",", "X").replace(".", ",").replace("X", ".")


def slugify(text: str) -> str:
    """Convert text to a filesystem-safe slug."""
    text = text.strip().lower()
    text = re.sub(r"[^\w\s-]", "", text, flags=re.UNICODE)
    text = re.sub(r"[\s_-]+", "_", text)
    return text.strip("_")


def ensure_data_dir() -> None:
    """Create data directory and profiles subdirectory if they don't exist."""
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    PROFILES_DIR.mkdir(parents=True, exist_ok=True)


def load_json(path: Path, default: Any = None) -> Any:
    """Load JSON from file, return default if not found or invalid."""
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        return default


def save_json(path: Path, data: Any) -> None:
    """Save data as JSON to file."""
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def load_config() -> Dict[str, Any]:
    """Load application configuration."""
    return load_json(CONFIG_FILE, {"language": "en"})


def save_config(config: Dict[str, Any]) -> None:
    """Save application configuration."""
    save_json(CONFIG_FILE, config)


def load_settings() -> Dict[str, Any]:
    """Load company settings."""
    return load_json(SETTINGS_FILE, {"company_name": "", "company_logo": ""})


def save_settings(settings: Dict[str, Any]) -> None:
    """Save company settings."""
    save_json(SETTINGS_FILE, settings)


def load_profiles() -> List[Dict[str, Any]]:
    """Load all printer profiles from the profiles directory."""
    profiles = []
    if PROFILES_DIR.exists():
        for file in sorted(PROFILES_DIR.glob("*.json")):
            profile = load_json(file)
            if profile:
                profiles.append(profile)
    return profiles


def save_profile(profile: Dict[str, Any]) -> Path:
    """Save a printer profile to its JSON file."""
    ensure_data_dir()
    filename = slugify(profile["name"]) + ".json"
    path = PROFILES_DIR / filename
    save_json(path, profile)
    return path


def delete_profile(name: str) -> bool:
    """Delete a printer profile by name."""
    filename = slugify(name) + ".json"
    path = PROFILES_DIR / filename
    try:
        path.unlink()
        return True
    except FileNotFoundError:
        return False


def get_profile_names() -> List[str]:
    """Get list of profile names."""
    return [p["name"] for p in load_profiles()]


def find_profile(name: str) -> Optional[Dict[str, Any]]:
    """Find a profile by name."""
    for p in load_profiles():
        if p["name"] == name:
            return p
    return None


def copy_default_logo_if_needed() -> None:
    """Copy default logo to data directory if it doesn't exist."""
    if not COMPANY_LOGO_FILE.exists() and LOGO_FILE.exists():
        shutil.copy2(LOGO_FILE, COMPANY_LOGO_FILE)


def generate_tick_image() -> None:
    """Generate a checkbox tick image using Pillow if it doesn't exist."""
    if TICK_FILE.exists():
        return
    try:
        from PIL import Image, ImageDraw
        img = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
        draw = ImageDraw.Draw(img)
        # Draw a green checkmark
        draw.line([(3, 8), (7, 12), (13, 4)], fill=(0, 200, 0, 255), width=3)
        img.save(TICK_FILE)
    except ImportError:
        pass  # Pillow not available


def migrate_legacy_data() -> None:
    """Migrate legacy config and profiles from the script directory to data directory."""
    legacy_config = BASE_DIR / "config.json"
    legacy_profiles = BASE_DIR / "profiles"

    if legacy_config.exists() and not CONFIG_FILE.exists():
        shutil.copy2(legacy_config, CONFIG_FILE)

    if legacy_profiles.exists() and legacy_profiles.is_dir():
        ensure_data_dir()
        for file in legacy_profiles.glob("*.json"):
            dest = PROFILES_DIR / file.name
            if not dest.exists():
                shutil.copy2(file, dest)


def check_for_updates(current_version: str) -> Dict[str, Any]:
    """Check GitHub for newer releases."""
    url = f"https://api.github.com/repos/{REPO}/releases/latest"
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Price3D-Updater"})
        with urllib.request.urlopen(req, timeout=UPDATE_CHECK_TIMEOUT_S) as resp:
            data = json.loads(resp.read().decode())

        latest_version = data.get("tag_name", "").lstrip("v")
        is_newer = _version_compare(latest_version, current_version) > 0
        is_beta = "beta" in current_version.lower()

        return {
            "latest_version": latest_version,
            "is_newer": is_newer,
            "is_beta": is_beta,
            "release_url": data.get("html_url", ""),
            "body": data.get("body", ""),
        }
    except Exception:
        return {
            "latest_version": "",
            "is_newer": False,
            "is_beta": "beta" in current_version.lower(),
            "release_url": "",
            "body": "",
            "offline": True,
        }


def _version_compare(v1: str, v2: str) -> int:
    """Compare two version strings. Returns 1 if v1 > v2, -1 if v1 < v2, 0 if equal."""
    def parse(v: str) -> List[int]:
        # Remove beta/alpha suffixes for comparison
        v = re.sub(r"[^0-9.]", "", v)
        return [int(x) for x in v.split(".") if x.isdigit()]

    p1, p2 = parse(v1), parse(v2)
    for a, b in zip(p1, p2):
        if a > b:
            return 1
        if a < b:
            return -1
    if len(p1) > len(p2):
        return 1
    if len(p1) < len(p2):
        return -1
    return 0
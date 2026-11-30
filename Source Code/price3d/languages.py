"""Language/translation management for Price3D."""

import json
from pathlib import Path
from typing import Dict, Any, Optional

from price3d.constants import LANGUAGES_FILE, SUPPORTED_LANGUAGES, DEFAULT_LANGUAGE
from price3d.utils import load_config, save_config


class LanguageManager:
    """Manages application translations."""

    def __init__(self):
        self._translations: Dict[str, Dict[str, str]] = {}
        self._current_lang = DEFAULT_LANGUAGE
        self._load_translations()
        self._load_saved_language()

    def _load_translations(self) -> None:
        """Load all translations from languages.json."""
        try:
            with open(LANGUAGES_FILE, "r", encoding="utf-8") as f:
                self._translations = json.load(f)
        except (FileNotFoundError, json.JSONDecodeError):
            self._translations = {}

    def _load_saved_language(self) -> None:
        """Load saved language from config."""
        config = load_config()
        lang = config.get("language", DEFAULT_LANGUAGE)
        if lang in SUPPORTED_LANGUAGES:
            self._current_lang = lang

    def get_language_name(self, code: str) -> str:
        """Get the display name for a language code."""
        return self._translations.get(code, {}).get("_name", code)

    def get_available_languages(self) -> Dict[str, str]:
        """Get dict of available languages {code: display_name}."""
        return {code: self.get_language_name(code) for code in SUPPORTED_LANGUAGES}

    def set_language(self, code: str) -> bool:
        """Set current language. Returns True if successful."""
        if code in SUPPORTED_LANGUAGES:
            self._current_lang = code
            config = load_config()
            config["language"] = code
            save_config(config)
            return True
        return False

    def get_current_language(self) -> str:
        """Get current language code."""
        return self._current_lang

    def tr(self, key: str, **kwargs) -> str:
        """Translate a key with optional formatting."""
        # Try current language
        text = self._translations.get(self._current_lang, {}).get(key)
        # Fallback to English
        if text is None:
            text = self._translations.get(DEFAULT_LANGUAGE, {}).get(key, key)
        # Format with kwargs
        if kwargs:
            try:
                text = text.format(**kwargs)
            except (KeyError, ValueError):
                pass
        return text


# Global instance
_lang_manager: Optional[LanguageManager] = None


def get_language_manager() -> LanguageManager:
    """Get the global language manager instance."""
    global _lang_manager
    if _lang_manager is None:
        _lang_manager = LanguageManager()
    return _lang_manager


def tr(key: str, **kwargs) -> str:
    """Shortcut for translating a key."""
    return get_language_manager().tr(key, **kwargs)


def set_language(code: str) -> bool:
    """Set the application language."""
    return get_language_manager().set_language(code)


def get_available_languages() -> Dict[str, str]:
    """Get available languages."""
    return get_language_manager().get_available_languages()


def get_current_language() -> str:
    """Get current language code."""
    return get_language_manager().get_current_language()
"""Price3D - 3D Printing Price Calculator."""

from price3d.constants import (
    APP_VERSION,
    APP_NAME,
    DATA_DIR,
    PROFILES_DIR,
    CONFIG_FILE,
    SETTINGS_FILE,
    DEFAULT_PROFILE,
    LOGO_FILE,
    COMPANY_LOGO_FILE,
    TICK_FILE,
    GITHUB_API_URL,
)

from price3d.utils import (
    load_config,
    save_config,
    load_settings,
    save_settings,
    load_profiles,
    find_profile,
    save_profile,
    delete_profile,
    get_profile_names,
    migrate_legacy_data,
    copy_default_logo_if_needed,
    generate_tick_image,
    check_for_updates,
    euro,
    slugify,
)

from price3d.languages import (
    LanguageManager,
    get_language_manager,
    get_current_language,
    set_language,
    get_available_languages,
    tr,
)

from price3d.ui.wizard import FirstRunWizard, run_first_run_wizard
from price3d.ui.settings import SettingsDialog
from price3d.ui.main_window import PriceCalculator
from price3d.export.pdf import PDFExporter
from price3d.export.docx import DocxExporter

__all__ = [
    # Constants
    "APP_VERSION",
    "APP_NAME",
    "DATA_DIR",
    "PROFILES_DIR",
    "CONFIG_FILE",
    "SETTINGS_FILE",
    "DEFAULT_PROFILE",
    "LOGO_FILE",
    "COMPANY_LOGO_FILE",
    "TICK_FILE",
    "GITHUB_API_URL",
    # Utils
    "load_config",
    "save_config",
    "load_settings",
    "save_settings",
    "load_profiles",
    "find_profile",
    "save_profile",
    "delete_profile",
    "get_profile_names",
    "migrate_legacy_data",
    "copy_default_logo_if_needed",
    "generate_tick_image",
    "check_for_updates",
    "euro",
    "slugify",
    # Languages
    "LanguageManager",
    "get_language_manager",
    "get_current_language",
    "set_language",
    "get_available_languages",
    "tr",
    # UI
    "FirstRunWizard",
    "run_first_run_wizard",
    "SettingsDialog",
    "PriceCalculator",
    # Export
    "PDFExporter",
    "DocxExporter",
]

__version__ = APP_VERSION
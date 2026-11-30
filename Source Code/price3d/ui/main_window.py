"""Main window for Price3D."""

import os
import sys
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional

from PyQt6.QtCore import QThread, Qt, pyqtSignal, pyqtSlot
from PyQt6.QtGui import QAction, QIcon, QKeySequence, QPixmap, QShortcut
from PyQt6.QtWidgets import (
    QApplication,
    QComboBox,
    QDialog,
    QFileDialog,
    QFormLayout,
    QFrame,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMainWindow,
    QMenu,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QSpinBox,
    QStackedWidget,
    QTextEdit,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

from price3d.constants import APP_VERSION, LOGO_FILE
from price3d.export.docx import DocxExporter
from price3d.export.pdf import PDFExporter
from price3d.languages import get_available_languages, get_current_language, set_language, tr
from price3d.ui.settings import SettingsDialog
from price3d.utils import (
    check_for_updates,
    copy_default_logo_if_needed,
    euro,
    find_profile,
    generate_tick_image,
    get_profile_names,
    load_config,
    load_profiles,
    load_settings,
    migrate_legacy_data,
    save_config,
)


class UpdateCheckerThread(QThread):
    """Background thread to check for updates."""

    finished = pyqtSignal(dict)

    def __init__(self, current_version: str):
        super().__init__()
        self.current_version = current_version

    def run(self) -> None:
        result = check_for_updates(self.current_version)
        self.finished.emit(result)


class AboutDialog(QDialog):
    """About dialog with version info and update status."""

    def __init__(self, parent=None, update_info: Optional[dict] = None):
        super().__init__(parent)
        self.setWindowTitle(tr("about_title"))
        self.setFixedSize(400, 300)
        self.setWindowFlags(Qt.WindowType.Dialog | Qt.WindowType.WindowCloseButtonHint)

        self.update_info = update_info or {}
        self._setup_ui()
        self._apply_styles()

    def _setup_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(16)

        # Logo
        logo_label = QLabel()
        if LOGO_FILE.exists():
            pixmap = QPixmap(str(LOGO_FILE)).scaled(
                100, 100, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation
            )
            logo_label.setPixmap(pixmap)
        logo_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(logo_label)

        # Title
        title = QLabel("Price3D")
        title.setStyleSheet("font-size: 24px; font-weight: 700; color: #4a90d9;")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(title)

        # Version
        version_label = QLabel(f"{tr('about_version')} {APP_VERSION}")
        version_label.setStyleSheet("font-size: 13px; color: #aaa;")
        version_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(version_label)

        # Update status
        self.update_label = QLabel()
        self.update_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.update_label.setWordWrap(True)
        layout.addWidget(self.update_label)

        self._update_status_text()

        layout.addStretch()

        # GitHub button
        github_btn = QPushButton(tr("wiz_github"))
        github_btn.clicked.connect(lambda: __import__("webbrowser").open("https://github.com/il-mangia/Price3D"))
        layout.addWidget(github_btn)

    def _apply_styles(self) -> None:
        self.setStyleSheet("""
            QDialog {
                background: #1e1e1e;
                color: #e0e0e0;
            }
            QPushButton {
                background: #2d2d2d;
                border: 1px solid #3d3d3d;
                border-radius: 6px;
                padding: 8px 16px;
                color: #e0e0e0;
            }
            QPushButton:hover {
                background: #3d3d3d;
            }
        """)

    def _update_status_text(self) -> None:
        """Update the update status label."""
        if self.update_info.get("offline"):
            self.update_label.setText(tr("upd_offline"))
            self.update_label.setStyleSheet("color: #888;")
        elif self.update_info.get("is_newer"):
            self.update_label.setText(tr("upd_available", v=self.update_info.get("latest_version", "?")))
            self.update_label.setStyleSheet("color: #e94560; font-weight: 600;")
        else:
            self.update_label.setText(tr("upd_ok"))
            self.update_label.setStyleSheet("color: #4caf50;")

        if self.update_info.get("is_beta"):
            beta_text = self.update_label.text()
            self.update_label.setText(f"{beta_text}\n{tr('upd_beta')}")
            self.update_label.setStyleSheet("color: #ff9800;")


class PriceCalculator(QMainWindow):
    """Main application window."""

    def __init__(self):
        super().__init__()
        self.setWindowTitle("Price3D")
        self.resize(900, 700)
        self.setMinimumSize(800, 600)

        # State
        self.current_profile: Optional[Dict] = None
        self.calc_results: Optional[Dict] = None
        self.extras: List[Dict] = []
        self.update_info: Optional[Dict] = None
        self.mode = "single"  # "single" or "multi"

        self._setup_ui()
        self._apply_styles()
        self._load_data()
        self._setup_shortcuts()
        self._start_update_check()

    def _setup_ui(self) -> None:
        """Set up the main window UI."""
        # Central widget with scroll area
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.setCentralWidget(scroll)

        central = QWidget()
        scroll.setWidget(central)

        layout = QVBoxLayout(central)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(16)

        # Header with language selector
        header = QHBoxLayout()
        title = QLabel(tr("header"))
        title.setStyleSheet("font-size: 22px; font-weight: 700; color: #4a90d9;")
        header.addWidget(title)
        header.addStretch()

        self.lang_combo = QComboBox()
        self.lang_combo.addItems([f"{name} ({code})" for code, name in get_available_languages().items()])
        self.lang_combo.setCurrentText(f"{get_available_languages()[get_current_language()]} ({get_current_language()})")
        self.lang_combo.currentTextChanged.connect(self._on_language_changed)
        self.lang_combo.setFixedWidth(180)
        header.addWidget(self.lang_combo)

        layout.addLayout(header)

        # Subheader
        subheader = QLabel(tr("subheader"))
        subheader.setStyleSheet("color: #aaa; font-size: 13px;")
        layout.addWidget(subheader)

        # Printer profile selector (dropdown button)
        profile_frame = QFrame()
        profile_frame.setFrameShape(QFrame.Shape.StyledPanel)
        profile_layout = QHBoxLayout(profile_frame)
        profile_layout.setContentsMargins(12, 8, 12, 8)

        profile_label = QLabel(tr("profile"))
        profile_label.setStyleSheet("font-weight: 600;")
        profile_layout.addWidget(profile_label)

        # Profile dropdown button
        self.profile_btn = QToolButton()
        self.profile_btn.setText(tr("profile") + " ▼")
        self.profile_btn.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)
        self.profile_btn.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextBesideIcon)
        self.profile_menu = QMenu(self)
        self.profile_btn.setMenu(self.profile_menu)
        self.profile_btn.setMinimumWidth(200)
        profile_layout.addWidget(self.profile_btn)

        settings_btn = QPushButton(tr("settings"))
        settings_btn.clicked.connect(self._open_settings)
        profile_layout.addWidget(settings_btn)

        profile_layout.addStretch()
        layout.addWidget(profile_frame)

        # Mode selector (collapsible)
        self.mode_group = QGroupBox(tr("mode_label"))
        self.mode_group.setCheckable(True)
        self.mode_group.setChecked(True)
        self.mode_group.setFlat(True)
        mode_layout = QHBoxLayout(self.mode_group)
        mode_layout.setContentsMargins(12, 8, 12, 8)

        self.mode_combo = QComboBox()
        self.mode_combo.addItems([tr("mode_single"), tr("mode_multi")])
        self.mode_combo.currentIndexChanged.connect(self._on_mode_changed)
        self.mode_combo.setFixedWidth(200)
        mode_layout.addWidget(self.mode_combo)

        # Multi-object fields (hidden by default)
        self.num_prints_spin = QSpinBox()
        self.num_prints_spin.setRange(1, 10000)
        self.num_prints_spin.setValue(1)
        self.num_prints_spin.setFixedWidth(100)
        self.num_prints_spin.setPrefix(f"{tr('num_prints')} ")
        self.num_prints_spin.setVisible(False)
        self.num_prints_spin.valueChanged.connect(self._on_multi_value_changed)
        mode_layout.addWidget(self.num_prints_spin)

        self.total_objects_spin = QSpinBox()
        self.total_objects_spin.setRange(1, 10000)
        self.total_objects_spin.setValue(1)
        self.total_objects_spin.setFixedWidth(150)
        self.total_objects_spin.setPrefix(f"{tr('total_objects')} ")
        self.total_objects_spin.setVisible(False)
        self.total_objects_spin.valueChanged.connect(self._on_multi_value_changed)
        mode_layout.addWidget(self.total_objects_spin)

        self.multi_hint = QLabel(tr("multi_hint"))
        self.multi_hint.setStyleSheet("color: #888; font-size: 12px;")
        self.multi_hint.setVisible(False)
        mode_layout.addWidget(self.multi_hint)

        mode_layout.addStretch()
        layout.addWidget(self.mode_group)

        # Input fields (collapsible)
        self.input_group = QGroupBox(tr("input_params"))
        self.input_group.setCheckable(True)
        self.input_group.setChecked(True)
        self.input_group.setFlat(True)
        input_layout = QFormLayout(self.input_group)
        input_layout.setLabelAlignment(Qt.AlignmentFlag.AlignRight)
        input_layout.setHorizontalSpacing(16)
        input_layout.setVerticalSpacing(12)
        input_layout.setContentsMargins(16, 16, 16, 16)

        # Time hours
        self.time_hours = QSpinBox()
        self.time_hours.setRange(0, 1000)
        self.time_hours.setSuffix(f" {tr('time_hours').split('—')[-1].strip() if '—' in tr('time_hours') else 'h'}")
        input_layout.addRow(tr("time_hours"), self.time_hours)

        # Time minutes
        self.time_minutes = QSpinBox()
        self.time_minutes.setRange(0, 59)
        self.time_minutes.setSuffix(f" {tr('minutes')}")
        input_layout.addRow("", self.time_minutes)

        # Grams
        self.grams = QSpinBox()
        self.grams.setRange(0, 100000)
        self.grams.setSuffix(f" {tr('grams').split('(')[-1].replace(')', '').strip()}")
        input_layout.addRow(tr("grams"), self.grams)

        # Design hours
        self.design_hours = QSpinBox()
        self.design_hours.setRange(0, 1000)
        self.design_hours.setSuffix(f" {tr('design_hours').split('—')[-1].strip() if '—' in tr('design_hours') else 'h'}")
        input_layout.addRow(tr("design_hours"), self.design_hours)

        # Pieces
        self.pieces = QSpinBox()
        self.pieces.setRange(1, 10000)
        self.pieces.setValue(1)
        self.pieces.setSuffix(f" {tr('pieces')}")
        input_layout.addRow(tr("pieces"), self.pieces)

        # Checkboxes
        self.chk_design = QCheckBox(tr("chk_design"))
        self.chk_design.setChecked(False)
        self.chk_design.toggled.connect(self._on_design_toggled)
        input_layout.addRow("", self.chk_design)

        self.chk_round = QCheckBox(tr("chk_round"))
        self.chk_round.setChecked(False)
        input_layout.addRow("", self.chk_round)

        self.chk_include_usura = QCheckBox(tr("chk_include_usura"))
        self.chk_include_usura.setChecked(True)
        input_layout.addRow("", self.chk_include_usura)

        self.chk_include_ricarico = QCheckBox(tr("chk_include_ricarico"))
        self.chk_include_ricarico.setChecked(True)
        input_layout.addRow("", self.chk_include_ricarico)

        layout.addWidget(self.input_group)

        # Extras section (collapsible)
        self.extras_group = QGroupBox(tr("group_extras"))
        self.extras_group.setCheckable(True)
        self.extras_group.setChecked(True)
        self.extras_group.setFlat(True)
        extras_layout = QVBoxLayout(self.extras_group)
        extras_layout.setContentsMargins(12, 12, 12, 12)
        extras_layout.setSpacing(8)

        extras_header = QHBoxLayout()
        extras_title = QLabel(tr("group_extras"))
        extras_title.setStyleSheet("font-weight: 600; font-size: 13px; color: #4a90d9;")
        extras_header.addWidget(extras_title)

        self.btn_add_extra = QPushButton(tr("add_extra"))
        self.btn_add_extra.clicked.connect(self._add_extra)
        self.btn_add_extra.setFixedWidth(120)
        extras_header.addWidget(self.btn_add_extra)

        self.btn_remove_extra = QPushButton(tr("remove_extra"))
        self.btn_remove_extra.clicked.connect(self._remove_extra)
        self.btn_remove_extra.setFixedWidth(120)
        self.btn_remove_extra.setEnabled(False)
        extras_header.addWidget(self.btn_remove_extra)

        extras_header.addStretch()
        extras_layout.addLayout(extras_header)

        self.extras_list = QListWidget()
        self.extras_list.setAlternatingRowColors(True)
        self.extras_list.setMaximumHeight(120)
        self.extras_list.itemSelectionChanged.connect(self._on_extra_selection_changed)
        extras_layout.addWidget(self.extras_list)

        layout.addWidget(self.extras_group)

        # Calculate button
        self.btn_calc = QPushButton(tr("calc"))
        self.btn_calc.setFixedHeight(44)
        self.btn_calc.setStyleSheet("font-size: 15px; font-weight: 600;")
        self.btn_calc.clicked.connect(self._calculate)
        layout.addWidget(self.btn_calc)

        # Results area
        self.results_area = QTextEdit()
        self.results_area.setReadOnly(True)
        self.results_area.setMinimumHeight(200)
        self.results_area.setStyleSheet("""
            QTextEdit {
                background: #252525;
                border: 1px solid #333;
                border-radius: 6px;
                color: #e0e0e0;
                font-family: 'Consolas', 'Monospace';
                font-size: 13px;
                padding: 12px;
            }
        """)
        layout.addWidget(self.results_area, 1)

        # Export buttons
        export_layout = QHBoxLayout()
        export_layout.setSpacing(12)

        self.btn_pdf = QPushButton(tr("export_pdf"))
        self.btn_pdf.clicked.connect(self._export_pdf)
        self.btn_pdf.setEnabled(False)

        self.btn_word = QPushButton(tr("export_word"))
        self.btn_word.clicked.connect(self._export_word)
        self.btn_word.setEnabled(False)

        export_layout.addStretch()
        export_layout.addWidget(self.btn_pdf)
        export_layout.addWidget(self.btn_word)

        layout.addLayout(export_layout)

        # Footer
        footer = QLabel(tr("footer"))
        footer.setStyleSheet("color: #666; font-size: 11px;")
        footer.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(footer)

    def _apply_styles(self) -> None:
        """Apply main window styles."""
        self.setStyleSheet("""
            QMainWindow {
                background: #1e1e1e;
                color: #e0e0e0;
            }
            QFrame {
                background: #252525;
                border: 1px solid #333;
                border-radius: 8px;
            }
            QLabel {
                color: #e0e0e0;
            }
            QPushButton {
                background: #2d2d2d;
                border: 1px solid #3d3d3d;
                border-radius: 6px;
                padding: 8px 16px;
                color: #e0e0e0;
                font-size: 13px;
            }
            QPushButton:hover {
                background: #3d3d3d;
                border-color: #555;
            }
            QPushButton:pressed {
                background: #252525;
            }
            QPushButton:disabled {
                color: #666;
                border-color: #333;
            }
            QPushButton[flat="true"] {
                background: transparent;
                border: none;
            }
            QComboBox {
                background: #252525;
                border: 1px solid #3d3d3d;
                border-radius: 4px;
                padding: 6px 12px;
                color: #e0e0e0;
                font-size: 13px;
            }
            QComboBox:hover {
                border-color: #555;
            }
            QComboBox::drop-down {
                border: none;
                width: 20px;
            }
            QComboBox QAbstractItemView {
                background: #252525;
                border: 1px solid #3d3d3d;
                selection-background-color: #4a90d9;
                color: #e0e0e0;
            }
            QSpinBox {
                background: #252525;
                border: 1px solid #3d3d3d;
                border-radius: 4px;
                padding: 6px;
                color: #e0e0e0;
                font-size: 13px;
            }
            QSpinBox:focus {
                border-color: #4a90d9;
            }
            QSpinBox::up-button, QSpinBox::down-button {
                background: #2d2d2d;
                border: none;
                width: 20px;
            }
            QSpinBox::up-button:hover, QSpinBox::down-button:hover {
                background: #3d3d3d;
            }
            QCheckBox {
                color: #e0e0e0;
                font-size: 13px;
                spacing: 8px;
            }
            QCheckBox::indicator {
                width: 16px;
                height: 16px;
            }
            QCheckBox::indicator:unchecked {
                border: 1px solid #3d3d3d;
                background: #252525;
                border-radius: 3px;
            }
            QCheckBox::indicator:checked {
                border: 1px solid #4a90d9;
                background: #4a90d9;
                border-radius: 3px;
            }
            QListWidget {
                background: #252525;
                border: 1px solid #333;
                border-radius: 6px;
                color: #e0e0e0;
                font-size: 13px;
            }
            QListWidget::item {
                padding: 6px;
            }
            QListWidget::item:selected {
                background: #4a90d9;
            }
        """)

    def _load_data(self) -> None:
        """Load profiles and settings."""
        migrate_legacy_data()
        copy_default_logo_if_needed()
        generate_tick_image()

        # Load profiles
        self._load_profiles()

        # Load last language
        config = load_config()
        lang = config.get("language", "en")
        lang_display = f"{get_available_languages().get(lang, 'English')} ({lang})"
        index = self.lang_combo.findText(lang_display)
        if index >= 0:
            self.lang_combo.setCurrentIndex(index)

    def _load_profiles(self) -> None:
        """Load profiles into the dropdown menu."""
        config = load_config()
        last_profile = config.get("last_profile")

        profiles = load_profiles()
        self.profile_menu.clear()

        for p in profiles:
            action = self.profile_menu.addAction(p["name"])
            action.setData(p["name"])
            action.triggered.connect(self._on_profile_selected)
            if p["name"] == last_profile:
                self.profile_btn.setText(f"{p['name']} ▼")
                self.current_profile = p

        # If no profile was selected, select the first one
        if not self.current_profile and profiles:
            self.current_profile = profiles[0]
            self.profile_btn.setText(f"{profiles[0]['name']} ▼")

    def _setup_shortcuts(self) -> None:
        """Set up keyboard shortcuts."""
        # F1 for About
        shortcut_about = QShortcut(QKeySequence(Qt.Key.Key_F1), self)
        shortcut_about.activated.connect(self._show_about)

        # Enter for Calculate
        shortcut_calc = QShortcut(QKeySequence(Qt.Key.Key_Return), self)
        shortcut_calc.activated.connect(self._calculate)

    def _start_update_check(self) -> None:
        """Start background update check."""
        self.update_thread = UpdateCheckerThread(APP_VERSION)
        self.update_thread.finished.connect(self._on_update_check_finished)
        self.update_thread.start()

    @pyqtSlot(dict)
    def _on_update_check_finished(self, info: dict) -> None:
        """Handle update check result."""
        self.update_info = info

    def _on_language_changed(self, text: str) -> None:
        """Handle language change."""
        # Extract language code from "Name (code)"
        code = text.split("(")[-1].rstrip(")")
        if set_language(code):
            # Reload UI with new language
            self._retranslate_ui()
            # Save language preference
            config = load_config()
            config["language"] = code
            save_config(config)

    def _retranslate_ui(self) -> None:
        """Retranslate all UI elements."""
        # This is a simplified approach - in a real app you'd want a more robust solution
        self.setWindowTitle("Price3D")
        # Update all labels, buttons, etc. with new translations
        # For now, we'll just update the main elements
        # A full retranslation would require storing references to all widgets
        # or rebuilding the UI, which is complex. Let's update what we can.
        self._load_data()  # Reload profile names which might be translated

    def _on_profile_selected(self) -> None:
        """Handle profile selection from dropdown menu."""
        action = self.sender()
        if action:
            name = action.data()
            if name:
                self.current_profile = find_profile(name)
                self.profile_btn.setText(f"{name} ▼")
                # Save last used profile
                config = load_config()
                config["last_profile"] = name
                save_config(config)

    def _on_profile_changed(self, name: str) -> None:
        """Handle profile selection change (legacy - kept for compatibility)."""
        if name:
            self.current_profile = find_profile(name)
            # Save last used profile
            config = load_config()
            config["last_profile"] = name
            save_config(config)

    def _on_mode_changed(self, index: int) -> None:
        """Handle mode change (single/multi)."""
        self.mode = "multi" if index == 1 else "single"
        is_multi = self.mode == "multi"

        self.num_prints_spin.setVisible(is_multi)
        self.total_objects_spin.setVisible(is_multi)
        self.multi_hint.setVisible(is_multi)

        # Update pieces label visibility
        self.pieces.setVisible(not is_multi)

        if is_multi:
            # In multi mode, pieces becomes total objects
            self.total_objects_spin.setValue(self.pieces.value())
        else:
            self.pieces.setValue(self.total_objects_spin.value())

    def _on_multi_value_changed(self) -> None:
        """Handle multi-object value changes."""
        pass  # Values are read directly when calculating

    def _on_design_toggled(self, checked: bool) -> None:
        """Handle design hours checkbox toggle."""
        self.design_hours.setEnabled(checked)

    def _add_extra(self) -> None:
        """Add an extra item."""
        from price3d.ui.extra_dialog import ExtraDialog
        dialog = ExtraDialog(self)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            name, price = dialog.get_data()
            self.extras.append({"name": name, "price": price})
            self.extras_list.addItem(f"{name} — {price:.2f} €")
            self._update_remove_extra_button()

    def _remove_extra(self) -> None:
        """Remove selected extra item."""
        row = self.extras_list.currentRow()
        if row >= 0:
            self.extras_list.takeItem(row)
            self.extras.pop(row)
            self._update_remove_extra_button()

    def _on_extra_selection_changed(self) -> None:
        """Handle extra selection change."""
        self._update_remove_extra_button()

    def _update_remove_extra_button(self) -> None:
        """Update remove extra button state."""
        self.btn_remove_extra.setEnabled(len(self.extras) > 0 and self.extras_list.currentRow() >= 0)

    def _calculate(self) -> None:
        """Perform the price calculation."""
        if not self.current_profile:
            QMessageBox.warning(self, tr("msg_invalid_title"), tr("msg_invalid_text"))
            return

        profile = self.current_profile

        try:
            # Get input values
            hours = self.time_hours.value()
            minutes = self.time_minutes.value()
            grams = self.grams.value()
            design_h = self.design_hours.value() if self.chk_design.isChecked() else 0
            pieces = self.total_objects_spin.value() if self.mode == "multi" else self.pieces.value()
            num_prints = self.num_prints_spin.value() if self.mode == "multi" else 1

            # Validate
            if hours == 0 and minutes == 0:
                QMessageBox.warning(self, tr("msg_invalid_title"), tr("msg_invalid_text"))
                return
            if grams <= 0:
                QMessageBox.warning(self, tr("msg_invalid_title"), tr("msg_invalid_text"))
                return

            # Time in hours
            total_hours = hours + minutes / 60.0

            # Profile values
            energy_cost_kwh = profile["energy_cost"]
            printer_power_w = profile["printer_power"]
            material_cost_kg = profile["material_cost"]
            design_rate = profile["design_rate"]
            pc_power_w = profile["pc_power"]
            usura_ammortamento = profile.get("usura_ammortamento", 0.0)

            # Calculations
            # Energy cost
            printer_energy_kwh = (printer_power_w / 1000.0) * total_hours * num_prints
            pc_energy_kwh = (pc_power_w / 1000.0) * design_h if design_h > 0 else 0
            total_energy_kwh = printer_energy_kwh + pc_energy_kwh
            energy_cost = total_energy_kwh * energy_cost_kwh

            # Wear / Amortization cost (usura_ammortamento is hourly wear cost)
            usura_cost = total_hours * usura_ammortamento * num_prints if self.chk_include_usura.isChecked() else 0

            # Material cost
            material_cost = (grams / 1000.0) * material_cost_kg * num_prints

            # Design cost (once per order)
            design_cost = design_h * design_rate if design_h > 0 else 0

            # Base cost for waste/failed prints percentage calculation
            base_cost_for_scarti = energy_cost + usura_cost + material_cost
            scarti_amount = base_cost_for_scarti * 0.05  # 5% waste buffer

            # Per piece subtotal (material + energy + wear + scarti per print)
            energy_per_print = (printer_power_w / 1000.0) * total_hours * energy_cost_kwh
            usura_per_print = total_hours * usura_ammortamento if self.chk_include_usura.isChecked() else 0
            material_per_print = (grams / 1000.0) * material_cost_kg
            scarti_per_print = (energy_per_print + usura_per_print + material_per_print) * 0.05
            subtotal_piece = energy_per_print + usura_per_print + material_per_print + scarti_per_print

            # Prints subtotal
            prints_subtotal = subtotal_piece * num_prints

            # Markup / Ricarico
            ricarico_amount = (prints_subtotal + design_cost) * 0.20 if self.chk_include_ricarico.isChecked() else 0

            # Extras total
            extras_total = sum(e["price"] for e in self.extras)

            # Total calculation
            total_order_cost = prints_subtotal + design_cost + ricarico_amount + extras_total

            if self.mode == "multi":
                grand_total = total_order_cost * pieces
                subtotal_piece = total_order_cost  # Cost per object (includes all its prints)
            else:
                grand_total = total_order_cost
                subtotal_piece = grand_total / pieces if pieces > 0 else grand_total

            # Round up if checked
            round_up = self.chk_round.isChecked()
            if round_up:
                import math
                rounded = math.ceil(grand_total)
                diff = rounded - grand_total
                energy_cost += diff
                grand_total = rounded

            # Time string
            time_str = f"{hours}h {minutes:02d}min" if minutes > 0 else f"{hours}h"

            # Store results
            self.calc_results = {
                "mode": self.mode,
                "time_str": time_str,
                "num_prints": num_prints,
                "total_objects": pieces,
                "pieces": pieces,
                "material_cost": material_cost,
                "energy_cost": energy_cost,
                "usura_cost": usura_cost,
                "scarti_amount": scarti_amount,
                "ricarico_amount": ricarico_amount,
                "design_cost": design_cost,
                "subtotal_piece": subtotal_piece,
                "prints_subtotal": prints_subtotal,
                "extras_total": extras_total,
                "grand_total": grand_total,
                "include_design": self.chk_design.isChecked() and design_h > 0,
                "round_up": round_up,
                "extras": self.extras.copy(),
                "profile_name": profile["name"],
                "hours": hours,
                "minutes": minutes,
                "grams": grams,
                "design_hours": design_h,
            }

            # Display results
            self._display_results()

            # Enable export buttons
            self.btn_pdf.setEnabled(True)
            self.btn_word.setEnabled(True)

        except Exception as e:
            QMessageBox.critical(self, tr("msg_invalid_title"), str(e))

    def _display_results(self) -> None:
        """Display calculation results in the text area."""
        if not self.calc_results:
            return

        r = self.calc_results
        profile = self.current_profile

        lines = []
        lines.append(f"{tr('r_title')}")
        lines.append("=" * 40)
        lines.append(f"{tr('r_printer')}: {profile['name']}")
        lines.append(f"{tr('r_time')}: {r['time_str']}")

        if r["mode"] == "multi":
            lines.append(f"{tr('r_prints')}: {r['num_prints']}")
            lines.append(f"{tr('r_objects')}: {r['total_objects']}")
        else:
            lines.append(f"{tr('r_pieces')}: {r['pieces']}")

        lines.append("")
        lines.append(f"{tr('r_costs_per_piece')}")
        lines.append("-" * 40)
        lines.append(f"{tr('r_material'):<25} {euro(r['material_cost']):>15}")
        lines.append(f"{tr('r_energy'):<25} {euro(r['energy_cost']):>15}")
        lines.append(f"{'Usura/ammortamento':<25} {euro(r['usura_cost']):>15}")
        lines.append(f"{'Scarti (5%)':<25} {euro(r['scarti_amount']):>15}")
        lines.append(f"{'Ricarico (20%)':<25} {euro(r['ricarico_amount']):>15}")

        if r["mode"] == "multi":
            lines.append(f"{tr('r_subtotal_piece'):<25} {euro(r['subtotal_piece']):>15}")
            lines.append(f"{tr('r_subtotal_total'):<25} {euro(r['prints_subtotal']):>15}")
        else:
            lines.append(f"{tr('r_subtotal_piece'):<25} {euro(r['subtotal_piece']):>15}")

        if r["include_design"] and r["design_cost"] > 0:
            lines.append(f"{tr('r_design'):<25} {euro(r['design_cost']):>15}")

        if r["extras"]:
            lines.append(f"{tr('r_extras')}")
            for extra in r["extras"]:
                lines.append(f"  {extra['name']:<23} {euro(extra['price']):>15}")
            lines.append(f"  {'Subtotal':<25} {euro(r['extras_total']):>15}")

        lines.append("=" * 40)
        lines.append(f"{tr('r_total'):<25} {euro(r['grand_total']):>15}")

        self.results_area.setPlainText("\n".join(lines))

    def _export_pdf(self) -> None:
        """Export results to PDF."""
        if not self.calc_results:
            QMessageBox.warning(self, tr("msg_nocalc_title"), tr("msg_nocalc_text"))
            return

        # Choose logo
        logo_path = self._choose_logo_for_export()
        if logo_path is None:
            return  # User cancelled

        # Choose photo
        photo_path = self._choose_photo_for_export()

        # Choose save location
        filepath, _ = QFileDialog.getSaveFileName(
            self,
            tr("save_receipt"),
            f"Price3D_{datetime.now().strftime('%Y%m%d_%H%M%S')}.pdf",
            "PDF Files (*.pdf)",
        )
        if not filepath:
            return

        try:
            exporter = PDFExporter()
            exporter.export(filepath, self.calc_results, self.current_profile, logo_path, photo_path)
            QMessageBox.information(self, tr("msg_export_title"), f"{tr('msg_export_text')}\n{filepath}")
        except Exception as e:
            QMessageBox.critical(self, tr("msg_export_err_title"), f"{tr('msg_export_err_text')}\n{e}")

    def _export_word(self) -> None:
        """Export results to Word."""
        if not self.calc_results:
            QMessageBox.warning(self, tr("msg_nocalc_title"), tr("msg_nocalc_text"))
            return

        # Choose logo
        logo_path = self._choose_logo_for_export()
        if logo_path is None:
            return

        # Choose photo
        photo_path = self._choose_photo_for_export()

        # Choose save location
        filepath, _ = QFileDialog.getSaveFileName(
            self,
            tr("save_receipt"),
            f"Price3D_{datetime.now().strftime('%Y%m%d_%H%M%S')}.docx",
            "Word Files (*.docx)",
        )
        if not filepath:
            return

        try:
            exporter = DocxExporter()
            exporter.export(filepath, self.calc_results, self.current_profile, logo_path, photo_path)
            QMessageBox.information(self, tr("msg_export_title"), f"{tr('msg_export_text')}\n{filepath}")
        except Exception as e:
            QMessageBox.critical(self, tr("msg_export_err_title"), f"{tr('msg_export_err_text')}\n{e}")

    def _choose_logo_for_export(self) -> Optional[str]:
        """Choose logo for export. Returns path or None if cancelled."""
        settings = load_settings()
        saved_logo = settings.get("company_logo", "")

        if saved_logo:
            from price3d.constants import COMPANY_LOGO_FILE
            if COMPANY_LOGO_FILE.exists():
                return str(COMPANY_LOGO_FILE)

        # Ask user to choose
        path, _ = QFileDialog.getOpenFileName(
            self,
            tr("pdf_choose_logo_title"),
            "",
            "Images (*.png *.jpg *.jpeg *.bmp)",
        )
        return path if path else None

    def _choose_photo_for_export(self) -> Optional[str]:
        """Choose project photo for export. Returns path or None if skipped."""
        reply = QMessageBox.question(
            self,
            tr("pdf_choose_photo_title"),
            tr("pdf_choose_photo_text"),
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        )
        if reply == QMessageBox.StandardButton.No:
            return None

        path, _ = QFileDialog.getOpenFileName(
            self,
            tr("pdf_choose_photo_title"),
            "",
            "Images (*.png *.jpg *.jpeg *.bmp)",
        )
        return path if path else None

    def _open_settings(self) -> None:
        """Open settings dialog."""
        dialog = SettingsDialog(self)
        dialog.profiles_changed.connect(self._on_profiles_changed)
        dialog.exec()

    def _on_profiles_changed(self) -> None:
        """Handle profiles changed signal."""
        current_name = self.current_profile["name"] if self.current_profile else None
        self.profile_combo.clear()
        for p in load_profiles():
            self.profile_combo.addItem(p["name"])
        if current_name:
            idx = self.profile_combo.findText(current_name)
            if idx >= 0:
                self.profile_combo.setCurrentIndex(idx)

    def _show_about(self) -> None:
        """Show about dialog."""
        dialog = AboutDialog(self, self.update_info)
        dialog.exec()


# Need to import QCheckBox
from PyQt6.QtWidgets import QCheckBox
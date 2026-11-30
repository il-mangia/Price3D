"""Settings dialog for Price3D."""

from pathlib import Path
from typing import Optional

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QPixmap
from PyQt6.QtWidgets import (
    QDialog,
    QFileDialog,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMessageBox,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from price3d.constants import COMPANY_LOGO_FILE
from price3d.languages import tr
from price3d.utils import (
    delete_profile,
    find_profile,
    load_profiles,
    load_settings,
    save_profile,
    save_settings,
    slugify,
)


class SettingsDialog(QDialog):
    """Settings dialog for managing printer profiles and company info."""

    profiles_changed = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle(tr("dlg_title"))
        self.resize(560, 520)
        self.setMinimumSize(520, 480)

        self._editing_profile: Optional[str] = None
        self._logo_path = ""

        self._setup_ui()
        self._apply_styles()
        self._load_data()

    def _setup_ui(self) -> None:
        """Set up the settings UI."""
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(12)

        # Company section
        company_group = QWidget()
        company_layout = QFormLayout(company_group)
        company_layout.setLabelAlignment(Qt.AlignmentFlag.AlignRight)
        company_layout.setHorizontalSpacing(12)
        company_layout.setVerticalSpacing(10)

        self.company_name_edit = QLineEdit()
        self.company_name_edit.setPlaceholderText(tr("wiz_company_name_ph"))
        company_layout.addRow(tr("wiz_company_name"), self.company_name_edit)

        self.logo_label = QLabel(tr("wiz_no_logo"))
        self.logo_label.setStyleSheet("color: #888; font-size: 12px;")
        self.logo_label.setWordWrap(True)

        logo_btn = QPushButton(tr("wiz_choose_logo"))
        logo_btn.clicked.connect(self._choose_logo)

        logo_layout = QHBoxLayout()
        logo_layout.addWidget(self.logo_label, 1)
        logo_layout.addWidget(logo_btn)
        company_layout.addRow(tr("wiz_company_logo"), logo_layout)

        layout.addWidget(company_group)

        # Separator
        sep = QLabel()
        sep.setFixedHeight(1)
        sep.setStyleSheet("background: #333;")
        layout.addWidget(sep)

        # Profiles section
        profiles_label = QLabel(tr("saved_profiles"))
        profiles_label.setStyleSheet("font-weight: 600; font-size: 13px; color: #4a90d9;")
        layout.addWidget(profiles_label)

        self.profile_list = QListWidget()
        self.profile_list.setAlternatingRowColors(True)
        self.profile_list.currentItemChanged.connect(self._on_profile_selected)
        layout.addWidget(self.profile_list, 1)

        # Profile form
        form_group = QWidget()
        self.profile_form = QFormLayout(form_group)
        self.profile_form.setLabelAlignment(Qt.AlignmentFlag.AlignRight)
        self.profile_form.setHorizontalSpacing(12)
        self.profile_form.setVerticalSpacing(10)

        self.profile_name_edit = QLineEdit()
        self.profile_name_edit.setPlaceholderText(tr("name_placeholder"))

        self.energy_cost_edit = QLineEdit()
        self.energy_cost_edit.setPlaceholderText("0.25")

        self.printer_power_edit = QLineEdit()
        self.printer_power_edit.setPlaceholderText("120")

        self.material_cost_edit = QLineEdit()
        self.material_cost_edit.setPlaceholderText("20.0")

        self.design_rate_edit = QLineEdit()
        self.design_rate_edit.setPlaceholderText("30.0")

        self.pc_power_edit = QLineEdit()
        self.pc_power_edit.setPlaceholderText("60")

        self.usura_ammortamento_edit = QLineEdit()
        self.usura_ammortamento_edit.setPlaceholderText("0.0")

        self.profile_form.addRow(tr("profile_name"), self.profile_name_edit)
        self.profile_form.addRow(tr("energy_cost"), self.energy_cost_edit)
        self.profile_form.addRow(tr("printer_power"), self.printer_power_edit)
        self.profile_form.addRow(tr("material_cost"), self.material_cost_edit)
        self.profile_form.addRow(tr("design_rate"), self.design_rate_edit)
        self.profile_form.addRow(tr("pc_power"), self.pc_power_edit)
        self.profile_form.addRow(tr("usura_ammortamento"), self.usura_ammortamento_edit)

        layout.addWidget(form_group)

        # Buttons
        btn_layout = QHBoxLayout()
        btn_layout.setSpacing(8)

        self.btn_new = QPushButton(tr("new_profile"))
        self.btn_new.clicked.connect(self._new_profile)

        self.btn_save = QPushButton(tr("save_profile"))
        self.btn_save.clicked.connect(self._save_profile)

        self.btn_delete = QPushButton(tr("delete_profile"))
        self.btn_delete.clicked.connect(self._delete_profile)

        btn_close = QPushButton(tr("close"))
        btn_close.clicked.connect(self.accept)

        btn_layout.addWidget(self.btn_new)
        btn_layout.addStretch()
        btn_layout.addWidget(self.btn_save)
        btn_layout.addWidget(self.btn_delete)
        btn_layout.addWidget(btn_close)

        layout.addLayout(btn_layout)

    def _apply_styles(self) -> None:
        """Apply settings dialog styles."""
        self.setStyleSheet("""
            QDialog {
                background: #1e1e1e;
                color: #e0e0e0;
                font-family: 'Segoe UI', sans-serif;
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
            QLineEdit {
                background: #252525;
                border: 1px solid #3d3d3d;
                border-radius: 4px;
                padding: 8px;
                color: #e0e0e0;
                font-size: 13px;
            }
            QLineEdit:focus {
                border-color: #4a90d9;
            }
            QListWidget {
                background: #252525;
                border: 1px solid #333;
                border-radius: 6px;
                color: #e0e0e0;
                font-size: 13px;
                padding: 4px;
            }
            QListWidget::item {
                padding: 8px;
                border-radius: 4px;
            }
            QListWidget::item:selected {
                background: #4a90d9;
                color: white;
            }
            QListWidget::item:alternate {
                background: #1e1e1e;
            }
        """)

    def _load_data(self) -> None:
        """Load company settings and profiles."""
        # Company settings
        settings = load_settings()
        self.company_name_edit.setText(settings.get("company_name", ""))
        logo = settings.get("company_logo", "")
        if logo and COMPANY_LOGO_FILE.exists():
            self.logo_label.setText("company_logo.png")
            self.logo_label.setStyleSheet("color: #ccc; font-size: 12px;")
            self._logo_path = str(COMPANY_LOGO_FILE)

        # Profiles
        self._refresh_profile_list()

    def _refresh_profile_list(self) -> None:
        """Refresh the profile list widget."""
        self.profile_list.clear()
        for profile in load_profiles():
            item = QListWidgetItem(profile["name"])
            item.setData(Qt.ItemDataRole.UserRole, profile["name"])
            self.profile_list.addItem(item)

    def _on_profile_selected(self, current: QListWidgetItem, previous: QListWidgetItem) -> None:
        """Handle profile selection change."""
        if current is None:
            self._clear_form()
            self._editing_profile = None
            self.btn_delete.setEnabled(False)
            return

        name = current.data(Qt.ItemDataRole.UserRole)
        profile = find_profile(name)
        if profile:
            self._load_profile_to_form(profile)
            self._editing_profile = name
            self.btn_delete.setEnabled(True)
        else:
            self._clear_form()
            self._editing_profile = None
            self.btn_delete.setEnabled(False)

    def _load_profile_to_form(self, profile: dict) -> None:
        """Load profile data into form fields."""
        self.profile_name_edit.setText(profile.get("name", ""))
        self.energy_cost_edit.setText(str(profile.get("energy_cost", "")))
        self.printer_power_edit.setText(str(profile.get("printer_power", "")))
        self.material_cost_edit.setText(str(profile.get("material_cost", "")))
        self.design_rate_edit.setText(str(profile.get("design_rate", "")))
        self.pc_power_edit.setText(str(profile.get("pc_power", "")))
        self.usura_ammortamento_edit.setText(str(profile.get("usura_ammortamento", "0.0")))

    def _clear_form(self) -> None:
        """Clear the profile form."""
        self.profile_name_edit.clear()
        self.energy_cost_edit.clear()
        self.printer_power_edit.clear()
        self.material_cost_edit.clear()
        self.design_rate_edit.clear()
        self.pc_power_edit.clear()
        self.usura_ammortamento_edit.clear()

    def _new_profile(self) -> None:
        """Start a new profile."""
        self.profile_list.clearSelection()
        self._clear_form()
        self._editing_profile = None
        self.btn_delete.setEnabled(False)
        self.profile_name_edit.setFocus()

    def _save_profile(self) -> None:
        """Save the current profile."""
        name = self.profile_name_edit.text().strip()
        if not name:
            QMessageBox.warning(self, tr("msg_noname_title"), tr("msg_noname_text"))
            return

        try:
            energy = float(self.energy_cost_edit.text().replace(",", "."))
            power = int(self.printer_power_edit.text())
            material = float(self.material_cost_edit.text().replace(",", "."))
            design = float(self.design_rate_edit.text().replace(",", "."))
            pc = int(self.pc_power_edit.text())
            usura_text = self.usura_ammortamento_edit.text().strip().replace(",", ".")
            usura = float(usura_text) if usura_text else 0.0
        except ValueError:
            QMessageBox.warning(self, tr("msg_invalid_title"), tr("msg_invalid_text"))
            return

        # If renaming, delete old profile file
        if self._editing_profile and self._editing_profile != name:
            delete_profile(self._editing_profile)

        profile = {
            "name": name,
            "energy_cost": energy,
            "printer_power": power,
            "material_cost": material,
            "design_rate": design,
            "pc_power": pc,
            "usura_ammortamento": usura,
        }
        save_profile(profile)

        # Save company settings
        save_settings({
            "company_name": self.company_name_edit.text().strip(),
            "company_logo": "company_logo.png" if self._logo_path else "",
        })

        self._refresh_profile_list()
        # Select the saved profile
        for i in range(self.profile_list.count()):
            item = self.profile_list.item(i)
            if item.data(Qt.ItemDataRole.UserRole) == name:
                self.profile_list.setCurrentItem(item)
                break

        self.profiles_changed.emit()
        QMessageBox.information(self, tr("msg_saved_title"), f"{tr('msg_saved_text')} {name}")

    def _delete_profile(self) -> None:
        """Delete the selected profile."""
        if not self._editing_profile:
            QMessageBox.warning(self, tr("msg_nosel_title"), tr("msg_nosel_text"))
            return

        reply = QMessageBox.question(
            self,
            tr("confirm_del_title"),
            tr("confirm_del_text", name=self._editing_profile),
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        )
        if reply == QMessageBox.StandardButton.Yes:
            if delete_profile(self._editing_profile):
                self._refresh_profile_list()
                self._clear_form()
                self._editing_profile = None
                self.btn_delete.setEnabled(False)
                self.profiles_changed.emit()
            else:
                QMessageBox.critical(self, tr("msg_delerr"), "File not found")

    def _choose_logo(self) -> None:
        """Open file dialog to choose company logo."""
        path, _ = QFileDialog.getOpenFileName(
            self,
            tr("pdf_choose_logo_title"),
            "",
            "Images (*.png *.jpg *.jpeg *.bmp)",
        )
        if path:
            self._logo_path = path
            import shutil
            shutil.copy2(path, COMPANY_LOGO_FILE)
            self.logo_label.setText(Path(path).name)
            self.logo_label.setStyleSheet("color: #ccc; font-size: 12px;")
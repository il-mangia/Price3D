"""First-run wizard for Price3D."""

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
    QMessageBox,
    QPushButton,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from price3d.constants import COMPANY_LOGO_FILE, LOGO_FILE
from price3d.languages import tr
from price3d.utils import save_profile, save_settings, slugify


class FirstRunWizard(QDialog):
    """Three-step first-run setup wizard."""

    finished_setup = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle(tr("wiz_welcome"))
        self.setFixedSize(520, 420)
        self.setWindowFlags(Qt.WindowType.Window | Qt.WindowType.WindowCloseButtonHint)

        # State
        self.company_name = ""
        self.company_logo_path = ""
        self.profile_data = {}

        self._setup_ui()
        self._apply_styles()

    def _setup_ui(self) -> None:
        """Set up the wizard UI with stacked pages."""
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)

        # Stacked widget for steps
        self.stack = QStackedWidget()
        layout.addWidget(self.stack)

        # Create pages
        self.page_welcome = self._create_welcome_page()
        self.page_company = self._create_company_page()
        self.page_profile = self._create_profile_page()

        self.stack.addWidget(self.page_welcome)
        self.stack.addWidget(self.page_company)
        self.stack.addWidget(self.page_profile)

        # Navigation bar
        nav = QWidget()
        nav_layout = QHBoxLayout(nav)
        nav_layout.setContentsMargins(16, 12, 16, 12)

        self.btn_back = QPushButton(tr("wiz_back"))
        self.btn_back.clicked.connect(self._go_back)
        self.btn_back.setEnabled(False)

        self.step_label = QLabel(tr("wiz_step", n=1))
        self.step_label.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.btn_next = QPushButton(tr("wiz_next"))
        self.btn_next.clicked.connect(self._go_next)

        self.btn_github = QPushButton(tr("wiz_github"))
        self.btn_github.clicked.connect(self._open_github)

        nav_layout.addWidget(self.btn_back)
        nav_layout.addStretch()
        nav_layout.addWidget(self.step_label)
        nav_layout.addStretch()
        nav_layout.addWidget(self.btn_next)
        nav_layout.addWidget(self.btn_github)

        layout.addWidget(nav)

    def _apply_styles(self) -> None:
        """Apply wizard-specific styles."""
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
        """)

    def _create_welcome_page(self) -> QWidget:
        """Create welcome page."""
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.setSpacing(16)

        # Logo
        logo_label = QLabel()
        if LOGO_FILE.exists():
            pixmap = QPixmap(str(LOGO_FILE)).scaled(
                120, 120, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation
            )
            logo_label.setPixmap(pixmap)
        logo_label.setAlignment(Qt.AlignmentFlag.AlignCenter)

        title = QLabel("Price3D")
        title.setStyleSheet("font-size: 32px; font-weight: 700; color: #4a90d9;")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)

        subtitle = QLabel(tr("subheader"))
        subtitle.setStyleSheet("font-size: 15px; color: #aaa;")
        subtitle.setAlignment(Qt.AlignmentFlag.AlignCenter)
        subtitle.setWordWrap(True)

        intro = QLabel(tr("wiz_intro"))
        intro.setStyleSheet("font-size: 13px; color: #ccc;")
        intro.setAlignment(Qt.AlignmentFlag.AlignCenter)
        intro.setWordWrap(True)
        intro.setFixedWidth(400)

        layout.addWidget(logo_label)
        layout.addWidget(title)
        layout.addWidget(subtitle)
        layout.addSpacing(20)
        layout.addWidget(intro)
        layout.addStretch()

        return page

    def _create_company_page(self) -> QWidget:
        """Create company details page."""
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(40, 30, 40, 30)
        layout.setSpacing(20)

        title = QLabel(tr("wiz_company_title"))
        title.setStyleSheet("font-size: 22px; font-weight: 600; color: #4a90d9;")

        # Company name
        form = QFormLayout()
        form.setLabelAlignment(Qt.AlignmentFlag.AlignRight)
        form.setFormAlignment(Qt.AlignmentFlag.AlignHCenter)
        form.setHorizontalSpacing(16)
        form.setVerticalSpacing(14)

        self.company_name_edit = QLineEdit()
        self.company_name_edit.setPlaceholderText(tr("wiz_company_name_ph"))
        self.company_name_edit.setFixedWidth(300)
        form.addRow(tr("wiz_company_name"), self.company_name_edit)

        # Logo
        self.logo_path_label = QLabel(tr("wiz_no_logo"))
        self.logo_path_label.setStyleSheet("color: #888; font-size: 12px;")
        self.logo_path_label.setWordWrap(True)

        logo_btn = QPushButton(tr("wiz_choose_logo"))
        logo_btn.clicked.connect(self._choose_logo)

        logo_layout = QHBoxLayout()
        logo_layout.addWidget(self.logo_path_label, 1)
        logo_layout.addWidget(logo_btn)
        form.addRow(tr("wiz_company_logo"), logo_layout)

        layout.addWidget(title)
        layout.addLayout(form)
        layout.addStretch()

        return page

    def _create_profile_page(self) -> QWidget:
        """Create printer profile page."""
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(40, 30, 40, 30)
        layout.setSpacing(20)

        title = QLabel(tr("wiz_profile_title"))
        title.setStyleSheet("font-size: 22px; font-weight: 600; color: #4a90d9;")

        desc = QLabel(tr("wiz_profile_desc"))
        desc.setStyleSheet("color: #aaa; font-size: 13px;")
        desc.setWordWrap(True)

        form = QFormLayout()
        form.setLabelAlignment(Qt.AlignmentFlag.AlignRight)
        form.setFormAlignment(Qt.AlignmentFlag.AlignHCenter)
        form.setHorizontalSpacing(16)
        form.setVerticalSpacing(14)

        self.profile_name_edit = QLineEdit()
        self.profile_name_edit.setPlaceholderText(tr("name_placeholder"))
        self.profile_name_edit.setFixedWidth(300)

        self.energy_cost_edit = QLineEdit()
        self.energy_cost_edit.setPlaceholderText("0.25")
        self.energy_cost_edit.setFixedWidth(300)

        self.printer_power_edit = QLineEdit()
        self.printer_power_edit.setPlaceholderText("120")
        self.printer_power_edit.setFixedWidth(300)

        self.material_cost_edit = QLineEdit()
        self.material_cost_edit.setPlaceholderText("20.0")
        self.material_cost_edit.setFixedWidth(300)

        self.design_rate_edit = QLineEdit()
        self.design_rate_edit.setPlaceholderText("30.0")
        self.design_rate_edit.setFixedWidth(300)

        self.pc_power_edit = QLineEdit()
        self.pc_power_edit.setPlaceholderText("60")
        self.pc_power_edit.setFixedWidth(300)

        self.usura_ammortamento_edit = QLineEdit()
        self.usura_ammortamento_edit.setPlaceholderText("0.0")
        self.usura_ammortamento_edit.setFixedWidth(300)

        form.addRow(tr("profile_name"), self.profile_name_edit)
        form.addRow(tr("energy_cost"), self.energy_cost_edit)
        form.addRow(tr("printer_power"), self.printer_power_edit)
        form.addRow(tr("material_cost"), self.material_cost_edit)
        form.addRow(tr("design_rate"), self.design_rate_edit)
        form.addRow(tr("pc_power"), self.pc_power_edit)
        form.addRow(tr("usura_ammortamento"), self.usura_ammortamento_edit)

        layout.addWidget(title)
        layout.addWidget(desc)
        layout.addLayout(form)
        layout.addStretch()

        return page

    def _choose_logo(self) -> None:
        """Open file dialog to choose company logo."""
        path, _ = QFileDialog.getOpenFileName(
            self,
            tr("pdf_choose_logo_title"),
            "",
            "Images (*.png *.jpg *.jpeg *.bmp)",
        )
        if path:
            self.company_logo_path = path
            self.logo_path_label.setText(Path(path).name)
            self.logo_path_label.setStyleSheet("color: #ccc; font-size: 12px;")

    def _go_back(self) -> None:
        """Go to previous step."""
        idx = self.stack.currentIndex()
        if idx > 0:
            self.stack.setCurrentIndex(idx - 1)
            self._update_nav()

    def _go_next(self) -> None:
        """Go to next step or finish."""
        idx = self.stack.currentIndex()

        if idx == 0:  # Welcome -> Company
            self.stack.setCurrentIndex(1)
            self._update_nav()
        elif idx == 1:  # Company -> Profile
            name = self.company_name_edit.text().strip()
            if not name:
                QMessageBox.warning(self, tr("msg_noname_title"), tr("msg_noname_text"))
                return
            self.company_name = name
            # Copy logo if selected
            if self.company_logo_path:
                import shutil
                shutil.copy2(self.company_logo_path, COMPANY_LOGO_FILE)
            self.stack.setCurrentIndex(2)
            self._update_nav()
        elif idx == 2:  # Profile -> Finish
            self._finish()

    def _finish(self) -> None:
        """Save data and finish wizard."""
        # Validate profile
        pname = self.profile_name_edit.text().strip()
        if not pname:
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

        # Save company settings
        save_settings({
            "company_name": self.company_name,
            "company_logo": "company_logo.png" if COMPANY_LOGO_FILE.exists() else "",
        })

        # Save printer profile
        profile = {
            "name": pname,
            "energy_cost": energy,
            "printer_power": power,
            "material_cost": material,
            "design_rate": design,
            "pc_power": pc,
            "usura_ammortamento": usura,
        }
        save_profile(profile)

        # Mark first run as done
        from price3d.utils import save_config
        save_config({"language": get_language_manager().get_current_language(), "first_run_done": True})

        self.accept()
        self.finished_setup.emit()

    def _update_nav(self) -> None:
        """Update navigation buttons and step label."""
        idx = self.stack.currentIndex()
        self.btn_back.setEnabled(idx > 0)

        if idx == 2:
            self.btn_next.setText(tr("wiz_finish"))
        else:
            self.btn_next.setText(tr("wiz_next"))

        self.step_label.setText(tr("wiz_step", n=idx + 1))

        # Hide GitHub button after welcome page
        self.btn_github.setVisible(idx == 0)

    def _open_github(self) -> None:
        """Open GitHub repository in browser."""
        import webbrowser
        webbrowser.open("https://github.com/il-mangia/Price3D")


def run_first_run_wizard(parent=None) -> bool:
    """Run the first-run wizard. Returns True if completed successfully."""
    wizard = FirstRunWizard(parent)
    result = wizard.exec()
    return result == QDialog.DialogCode.Accepted


# Need to import get_language_manager here to avoid circular import
from price3d.languages import get_language_manager
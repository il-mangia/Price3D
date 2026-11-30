"""Extra item dialog for Price3D."""

from PyQt6.QtWidgets import (
    QDialog,
    QFormLayout,
    QLineEdit,
    QPushButton,
    QVBoxLayout,
    QHBoxLayout,
    QMessageBox,
)

from price3d.languages import tr


class ExtraDialog(QDialog):
    """Dialog for adding/editing extra items."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle(tr("add_extra"))
        self.setFixedSize(360, 180)
        self.setWindowFlags(
            self.windowFlags() & ~self.windowFlags().WindowContextHelpButtonHint
        )

        self._setup_ui()
        self._apply_styles()

    def _setup_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(16)

        form = QFormLayout()
        form.setLabelAlignment(self.layout().alignment())
        form.setHorizontalSpacing(12)
        form.setVerticalSpacing(12)

        self.name_edit = QLineEdit()
        self.name_edit.setPlaceholderText(tr("extra_name_ph"))
        self.name_edit.setFixedWidth(280)

        self.price_edit = QLineEdit()
        self.price_edit.setPlaceholderText(tr("extra_price_ph"))
        self.price_edit.setFixedWidth(280)

        form.addRow(tr("extra_name"), self.name_edit)
        form.addRow(tr("extra_price"), self.price_edit)

        layout.addLayout(form)

        # Buttons
        btn_layout = QHBoxLayout()
        btn_layout.addStretch()

        self.btn_cancel = QPushButton(tr("cancel"))
        self.btn_cancel.clicked.connect(self.reject)
        btn_layout.addWidget(self.btn_cancel)

        self.btn_ok = QPushButton(tr("ok"))
        self.btn_ok.clicked.connect(self._on_ok)
        self.btn_ok.setDefault(True)
        btn_layout.addWidget(self.btn_ok)

        layout.addLayout(btn_layout)

    def _apply_styles(self) -> None:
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
            QPushButton:default {
                background: #4a90d9;
                border-color: #4a90d9;
            }
            QPushButton:default:hover {
                background: #5a9fe0;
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

    def _on_ok(self) -> None:
        name = self.name_edit.text().strip()
        price_text = self.price_edit.text().strip().replace(",", ".")

        if not name:
            QMessageBox.warning(self, tr("msg_noname_title"), tr("msg_noname_text"))
            return

        try:
            price = float(price_text)
        except ValueError:
            QMessageBox.warning(self, tr("msg_invalid_title"), tr("msg_invalid_text"))
            return

        self._name = name
        self._price = price
        self.accept()

    def get_data(self):
        return self._name, self._price
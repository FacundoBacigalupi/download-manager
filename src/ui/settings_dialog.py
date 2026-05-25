from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QFormLayout, QSpinBox,
    QLineEdit, QDialogButtonBox,
)


class SettingsDialog(QDialog):
    def __init__(self, config: dict, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Settings")
        self.setMinimumWidth(340)
        self._build_ui(config)

    def _build_ui(self, config: dict):
        layout = QVBoxLayout(self)

        form = QFormLayout()
        form.setVerticalSpacing(10)

        self.spin_concurrent = QSpinBox()
        self.spin_concurrent.setRange(1, 10)
        self.spin_concurrent.setValue(config.get("max_concurrent", 3))
        form.addRow("Max concurrent downloads:", self.spin_concurrent)

        self.spin_retries = QSpinBox()
        self.spin_retries.setRange(0, 10)
        self.spin_retries.setValue(config.get("retry_attempts", 3))
        form.addRow("Retry attempts:", self.spin_retries)

        self.txt_dir = QLineEdit(config.get("download_dir", "downloads"))
        form.addRow("Download folder:", self.txt_dir)

        layout.addLayout(form)
        layout.addSpacing(8)

        buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def get_config(self) -> dict:
        return {
            "max_concurrent": self.spin_concurrent.value(),
            "retry_attempts": self.spin_retries.value(),
            "download_dir": self.txt_dir.text().strip() or "downloads",
        }

from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QLabel, QPlainTextEdit, QDialogButtonBox,
)


class AddUrlDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Add URLs")
        self.setMinimumSize(520, 280)
        self._build_ui()

    def _build_ui(self):
        layout = QVBoxLayout(self)
        layout.addWidget(QLabel("Enter one URL per line:"))

        self.text_edit = QPlainTextEdit()
        self.text_edit.setPlaceholderText(
            "https://example.com/file.pdf\nhttps://example.com/image.jpg"
        )
        layout.addWidget(self.text_edit)

        buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def get_urls(self) -> list[str]:
        return [
            line.strip()
            for line in self.text_edit.toPlainText().splitlines()
            if line.strip()
        ]

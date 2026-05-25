from PySide6.QtWidgets import (
    QFrame, QHBoxLayout, QVBoxLayout, QLabel, QProgressBar, QPushButton,
)
from PySide6.QtCore import Qt

from ..models import DownloadItem, DownloadStatus, format_size, format_speed
from ..classifier import CATEGORY_ICONS

STATUS_COLORS: dict[DownloadStatus, str] = {
    DownloadStatus.PENDING: "#9E9E9E",
    DownloadStatus.DOWNLOADING: "#2196F3",
    DownloadStatus.PAUSED: "#FF9800",
    DownloadStatus.COMPLETED: "#4CAF50",
    DownloadStatus.FAILED: "#F44336",
    DownloadStatus.DUPLICATE: "#9C27B0",
}

PROGRESS_COLORS: dict[DownloadStatus, str] = {
    DownloadStatus.DOWNLOADING: "#2196F3",
    DownloadStatus.COMPLETED: "#4CAF50",
    DownloadStatus.PAUSED: "#FF9800",
    DownloadStatus.FAILED: "#F44336",
}


class DownloadCard(QFrame):
    def __init__(self, item: DownloadItem, manager, parent=None):
        super().__init__(parent)
        self.item = item
        self.manager = manager
        self.setFrameShape(QFrame.StyledPanel)
        self.setStyleSheet(
            "DownloadCard { border: 1px solid #ddd; border-radius: 4px; background: #fafafa; }"
            "DownloadCard:hover { background: #f0f0f0; }"
        )
        self._build_ui()
        self.update_item(item)

    def _build_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(10, 8, 10, 8)
        layout.setSpacing(4)

        row1 = QHBoxLayout()
        self.lbl_icon = QLabel()
        self.lbl_icon.setFixedWidth(24)

        self.lbl_filename = QLabel()
        font = self.lbl_filename.font()
        font.setBold(True)
        self.lbl_filename.setFont(font)

        self.lbl_status = QLabel()
        self.lbl_status.setFixedWidth(90)
        self.lbl_status.setAlignment(Qt.AlignCenter)

        self.btn_action = QPushButton("Pause")
        self.btn_action.setFixedWidth(62)
        self.btn_action.setFixedHeight(24)

        self.btn_remove = QPushButton("✕")
        self.btn_remove.setFixedWidth(28)
        self.btn_remove.setFixedHeight(24)
        self.btn_remove.setToolTip("Remove")
        self.btn_remove.setStyleSheet("color: #999;")

        row1.addWidget(self.lbl_icon)
        row1.addWidget(self.lbl_filename, 1)
        row1.addStretch()
        row1.addWidget(self.lbl_status)
        row1.addSpacing(6)
        row1.addWidget(self.btn_action)
        row1.addWidget(self.btn_remove)
        layout.addLayout(row1)

        self.lbl_url = QLabel()
        self.lbl_url.setStyleSheet("color: #888; font-size: 11px;")
        layout.addWidget(self.lbl_url)

        row3 = QHBoxLayout()
        self.progress_bar = QProgressBar()
        self.progress_bar.setFixedHeight(8)
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setTextVisible(False)
        self._set_progress_color(DownloadStatus.PENDING)

        self.lbl_stats = QLabel("—")
        self.lbl_stats.setFixedWidth(230)
        self.lbl_stats.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        self.lbl_stats.setStyleSheet("font-size: 11px; color: #555;")

        row3.addWidget(self.progress_bar, 1)
        row3.addSpacing(8)
        row3.addWidget(self.lbl_stats)
        layout.addLayout(row3)

        self.btn_action.clicked.connect(self._on_action)
        self.btn_remove.clicked.connect(self._on_remove)

    def _set_progress_color(self, status: DownloadStatus):
        color = PROGRESS_COLORS.get(status, "#9E9E9E")
        self.progress_bar.setStyleSheet(f"""
            QProgressBar {{
                border: none;
                border-radius: 4px;
                background: #e0e0e0;
            }}
            QProgressBar::chunk {{
                border-radius: 4px;
                background: {color};
            }}
        """)

    def update_item(self, item: DownloadItem):
        self.item = item

        icon = CATEGORY_ICONS.get(item.category, "📁")
        self.lbl_icon.setText(icon)

        name = item.filename or item.url.split("/")[-1][:60]
        self.lbl_filename.setText(name)

        url_display = item.url if len(item.url) <= 80 else item.url[:77] + "..."
        self.lbl_url.setText(url_display)

        color = STATUS_COLORS.get(item.status, "#9E9E9E")
        self.lbl_status.setText(item.status.value.capitalize())
        self.lbl_status.setStyleSheet(
            f"background: {color}; color: white; border-radius: 3px; "
            f"padding: 2px 6px; font-size: 11px; font-weight: bold;"
        )

        self.progress_bar.setValue(int(item.progress))
        self._set_progress_color(item.status)

        if item.status == DownloadStatus.DOWNLOADING:
            dl = format_size(item.size_downloaded)
            total = format_size(item.size_total) if item.size_total else "?"
            speed = format_speed(item.speed)
            self.lbl_stats.setText(f"{dl} / {total}  ·  {speed}")
            self.btn_action.setText("Pause")
            self.btn_action.setEnabled(True)
        elif item.status == DownloadStatus.PAUSED:
            dl = format_size(item.size_downloaded)
            total = format_size(item.size_total) if item.size_total else "?"
            self.lbl_stats.setText(f"{dl} / {total}  ·  paused")
            self.btn_action.setText("Resume")
            self.btn_action.setEnabled(True)
        elif item.status == DownloadStatus.COMPLETED:
            chk = f"  sha256:{item.checksum_sha256[:12]}…" if item.checksum_sha256 else ""
            self.lbl_stats.setText(f"{format_size(item.size_total)}{chk}")
            self.btn_action.setText("—")
            self.btn_action.setEnabled(False)
        elif item.status == DownloadStatus.FAILED:
            err = item.error_msg[:50] if item.error_msg else "unknown error"
            self.lbl_stats.setText(f"Error: {err}")
            self.btn_action.setText("Retry")
            self.btn_action.setEnabled(True)
        elif item.status == DownloadStatus.DUPLICATE:
            self.lbl_stats.setText("Already downloaded")
            self.btn_action.setText("—")
            self.btn_action.setEnabled(False)
        else:
            self.lbl_stats.setText("Waiting…")
            self.btn_action.setText("—")
            self.btn_action.setEnabled(False)

    def _on_action(self):
        s = self.item.status
        if s == DownloadStatus.DOWNLOADING:
            self.manager.pause_item(self.item.id)
        elif s == DownloadStatus.PAUSED:
            self.manager.resume_item(self.item.id)
        elif s == DownloadStatus.FAILED:
            self.manager.retry_item(self.item.id)

    def _on_remove(self):
        self.manager.remove_item(self.item.id)

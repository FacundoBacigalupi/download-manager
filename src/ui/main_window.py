from pathlib import Path

from PySide6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QPushButton,
    QLabel, QFileDialog, QScrollArea, QTabWidget, QStatusBar,
    QDialog, QMessageBox, QTableWidget, QTableWidgetItem,
    QHeaderView, QFrame,
)
from PySide6.QtCore import Qt, Signal, Slot
from PySide6.QtGui import QCursor

from ..manager import DownloadManager
from ..models import DownloadItem, DownloadStatus, format_size
from .download_card import DownloadCard
from .add_url_dialog import AddUrlDialog
from .settings_dialog import SettingsDialog


class _ClickableStat(QLabel):
    clicked = Signal()

    def __init__(self, text: str, tooltip: str, color: str = "", parent=None):
        super().__init__(text, parent)
        self.setCursor(QCursor(Qt.PointingHandCursor))
        self.setToolTip(tooltip)
        base = f"font-weight: bold; padding: 2px 6px; border-radius: 3px;"
        if color:
            self.setStyleSheet(f"{base} color: {color};")
        else:
            self.setStyleSheet(base)

    def mousePressEvent(self, event):
        self.clicked.emit()
        super().mousePressEvent(event)


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.manager = DownloadManager()
        self.cards: dict[str, DownloadCard] = {}
        self._setup_ui()
        self._connect_signals()

    def _setup_ui(self):
        self.setWindowTitle("Download Manager")
        self.setMinimumSize(820, 580)
        self.resize(960, 680)

        central = QWidget()
        self.setCentralWidget(central)
        root = QVBoxLayout(central)
        root.setContentsMargins(10, 10, 10, 10)
        root.setSpacing(8)

        root.addWidget(self._build_toolbar())

        self.tabs = QTabWidget()
        root.addWidget(self.tabs)
        self.tabs.addTab(self._build_downloads_tab(), "Downloads")
        self.tabs.addTab(self._build_history_tab(), "History")
        self.tabs.currentChanged.connect(self._on_tab_changed)

        self.status_bar = QStatusBar()
        self.setStatusBar(self.status_bar)
        self.status_bar.showMessage("Ready — load a links.txt file or add URLs to begin")

    def _build_toolbar(self) -> QFrame:
        frame = QFrame()
        frame.setFrameShape(QFrame.StyledPanel)
        layout = QHBoxLayout(frame)
        layout.setContentsMargins(8, 6, 8, 6)
        layout.setSpacing(6)

        self.btn_load = QPushButton("📂  Load links.txt")
        self.btn_add_url = QPushButton("＋  Add URL")
        self.btn_sort = QPushButton("Sort")

        for btn in [self.btn_load, self.btn_add_url, self.btn_sort]:
            layout.addWidget(btn)

        layout.addStretch()

        self.btn_start_all = QPushButton("▶  Download All")
        self.btn_start_all.setStyleSheet(
            "QPushButton { background: #1976D2; color: white; font-weight: bold; "
            "padding: 4px 14px; border-radius: 3px; }"
            "QPushButton:hover { background: #1565C0; }"
        )
        self.btn_pause_all = QPushButton("⏸  Pause All")
        self.btn_resume_all = QPushButton("⏵  Resume All")
        self.btn_settings = QPushButton("⚙  Settings")

        for btn in [self.btn_start_all, self.btn_pause_all, self.btn_resume_all, self.btn_settings]:
            layout.addWidget(btn)

        return frame

    def _build_downloads_tab(self) -> QWidget:
        widget = QWidget()
        layout = QVBoxLayout(widget)
        layout.setContentsMargins(4, 6, 4, 4)
        layout.setSpacing(6)

        # Stats row — always at top, labels are clickable to sort
        stats_row = QHBoxLayout()
        stats_row.setSpacing(16)

        self.lbl_pending = _ClickableStat("Pending: 0", "Click to sort: Pending first")
        self.lbl_downloading = _ClickableStat(
            "Downloading: 0", "Click to sort: Downloading first", "#1976D2"
        )
        self.lbl_completed = _ClickableStat(
            "Completed: 0", "Click to sort: Completed first", "#388E3C"
        )
        self.lbl_failed = _ClickableStat(
            "Failed: 0", "Click to sort: Failed first", "#D32F2F"
        )

        for lbl in [self.lbl_pending, self.lbl_downloading, self.lbl_completed, self.lbl_failed]:
            stats_row.addWidget(lbl)
        stats_row.addStretch()

        self.btn_clear_done = QPushButton("Clear finished")
        self.btn_clear_done.setToolTip("Remove completed and failed items from the list")
        stats_row.addWidget(self.btn_clear_done)
        layout.addLayout(stats_row)

        # Content area — empty label or scroll area, both get stretch=1
        self.lbl_empty = QLabel(
            "No downloads yet.\n\nLoad a links.txt file or click  ＋ Add URL  to get started."
        )
        self.lbl_empty.setAlignment(Qt.AlignCenter)
        self.lbl_empty.setStyleSheet("color: #aaa; font-size: 15px;")
        layout.addWidget(self.lbl_empty, stretch=1)

        self.scroll_area = QScrollArea()
        self.scroll_area.setWidgetResizable(True)
        self.scroll_area.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.scroll_area.setVisible(False)

        self.cards_container = QWidget()
        self.cards_layout = QVBoxLayout(self.cards_container)
        self.cards_layout.setContentsMargins(2, 2, 2, 2)
        self.cards_layout.setSpacing(4)
        self.cards_layout.addStretch()

        self.scroll_area.setWidget(self.cards_container)
        layout.addWidget(self.scroll_area, stretch=1)

        return widget

    def _build_history_tab(self) -> QWidget:
        widget = QWidget()
        layout = QVBoxLayout(widget)
        layout.setContentsMargins(0, 8, 0, 0)
        layout.setSpacing(6)

        btn_row = QHBoxLayout()
        self.btn_refresh_history = QPushButton("Refresh")
        self.btn_clear_history = QPushButton("Clear History")
        btn_row.addWidget(self.btn_refresh_history)
        btn_row.addWidget(self.btn_clear_history)
        btn_row.addStretch()
        layout.addLayout(btn_row)

        self.history_table = QTableWidget()
        self.history_table.setColumnCount(7)
        self.history_table.setHorizontalHeaderLabels(
            ["Filename", "Category", "Size", "Status", "SHA256", "Completed", "URL"]
        )
        hdr = self.history_table.horizontalHeader()
        hdr.setSectionResizeMode(0, QHeaderView.ResizeToContents)
        hdr.setSectionResizeMode(1, QHeaderView.ResizeToContents)
        hdr.setSectionResizeMode(2, QHeaderView.ResizeToContents)
        hdr.setSectionResizeMode(3, QHeaderView.ResizeToContents)
        hdr.setSectionResizeMode(4, QHeaderView.ResizeToContents)
        hdr.setSectionResizeMode(5, QHeaderView.ResizeToContents)
        hdr.setSectionResizeMode(6, QHeaderView.Stretch)
        self.history_table.setSelectionBehavior(QTableWidget.SelectRows)
        self.history_table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.history_table.setAlternatingRowColors(True)
        layout.addWidget(self.history_table)

        return widget

    def _connect_signals(self):
        self.btn_load.clicked.connect(self._on_load_links)
        self.btn_add_url.clicked.connect(self._on_add_url)
        self.btn_sort.clicked.connect(self._on_sort)
        self.btn_start_all.clicked.connect(self._on_start_all)
        self.btn_pause_all.clicked.connect(self._on_pause_all)
        self.btn_resume_all.clicked.connect(self._on_resume_all)
        self.btn_settings.clicked.connect(self._on_settings)
        self.btn_clear_done.clicked.connect(self._on_clear_done)
        self.btn_refresh_history.clicked.connect(self._refresh_history)
        self.btn_clear_history.clicked.connect(self._on_clear_history)

        self.lbl_pending.clicked.connect(
            lambda: self._sort_status_first(DownloadStatus.PENDING, "Pending first")
        )
        self.lbl_downloading.clicked.connect(
            lambda: self._sort_status_first(DownloadStatus.DOWNLOADING, "Downloading first")
        )
        self.lbl_completed.clicked.connect(
            lambda: self._sort_status_first(DownloadStatus.COMPLETED, "Completed first")
        )
        self.lbl_failed.clicked.connect(
            lambda: self._sort_status_first(DownloadStatus.FAILED, "Failed first")
        )

        self.manager.item_added.connect(self._on_item_added)
        self.manager.item_updated.connect(self._on_item_updated)
        self.manager.item_removed.connect(self._on_item_removed)
        self.manager.queue_stats_changed.connect(self._on_stats_changed)

    @Slot()
    def _on_load_links(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "Open links file", "", "Link files (*.txt *.json);;All files (*)"
        )
        if not path:
            return
        try:
            urls = self.manager.load_links_file(path)
            added = self.manager.add_urls(urls)
            self.status_bar.showMessage(
                f"Loaded {added} new URL(s) from {Path(path).name}"
                + (f" ({len(urls) - added} skipped)" if len(urls) > added else "")
            )
        except Exception as e:
            QMessageBox.warning(self, "Error loading file", str(e))

    @Slot()
    def _on_add_url(self):
        dialog = AddUrlDialog(self)
        if dialog.exec() == QDialog.Accepted:
            urls = dialog.get_urls()
            added = self.manager.add_urls(urls)
            self.status_bar.showMessage(f"Added {added} new URL(s)")

    def _reorder_cards(self, items):
        for item in items:
            card = self.cards.get(item.id)
            if card:
                self.cards_layout.removeWidget(card)
                self.cards_layout.insertWidget(self.cards_layout.count() - 1, card)

    @Slot()
    def _on_sort(self):
        items = sorted(self.manager.items.values(), key=lambda x: x.filename.lower())
        self._reorder_cards(items)
        self.status_bar.showMessage("Sorted by name")

    def _sort_status_first(self, status: DownloadStatus, label: str):
        items = sorted(
            self.manager.items.values(),
            key=lambda x: (x.status != status, x.filename.lower()),
        )
        self._reorder_cards(items)
        self.status_bar.showMessage(f"Sorted: {label}, then by name")

    @Slot()
    def _on_start_all(self):
        self.manager.start_downloads()
        self.status_bar.showMessage("Downloads started")

    @Slot()
    def _on_pause_all(self):
        self.manager.pause_all()
        self.status_bar.showMessage("All downloads paused")

    @Slot()
    def _on_resume_all(self):
        self.manager.resume_all()
        self.status_bar.showMessage("Downloads resumed")

    @Slot()
    def _on_settings(self):
        dialog = SettingsDialog(self.manager.config, self)
        if dialog.exec() == QDialog.Accepted:
            self.manager.config.update(dialog.get_config())
            self.manager.save_config()
            self.manager._ensure_dirs()
            self.status_bar.showMessage("Settings saved")

    @Slot(object)
    def _on_item_added(self, item: DownloadItem):
        card = DownloadCard(item, self.manager)
        self.cards[item.id] = card
        self.cards_layout.insertWidget(self.cards_layout.count() - 1, card)
        self.lbl_empty.setVisible(False)
        self.scroll_area.setVisible(True)

    @Slot(object)
    def _on_item_updated(self, item: DownloadItem):
        card = self.cards.get(item.id)
        if card:
            card.update_item(item)

    @Slot(str)
    def _on_item_removed(self, item_id: str):
        card = self.cards.pop(item_id, None)
        if card:
            card.setParent(None)
            card.deleteLater()
        no_items = len(self.cards) == 0
        self.lbl_empty.setVisible(no_items)
        self.scroll_area.setVisible(not no_items)

    @Slot(int, int, int, int)
    def _on_stats_changed(self, pending: int, downloading: int, completed: int, failed: int):
        self.lbl_pending.setText(f"Pending: {pending}")
        self.lbl_downloading.setText(f"Downloading: {downloading}")
        self.lbl_completed.setText(f"Completed: {completed}")
        self.lbl_failed.setText(f"Failed: {failed}")
        total = pending + downloading + completed + failed
        self.status_bar.showMessage(
            f"{total} item(s)  ·  {downloading} downloading  ·  "
            f"{completed} completed  ·  {failed} failed"
        )

    @Slot(int)
    def _on_tab_changed(self, index: int):
        if index == 1:
            self._refresh_history()

    def _refresh_history(self):
        records = self.manager.db.get_all()
        self.history_table.setRowCount(len(records))
        for row, rec in enumerate(records):
            size = rec.get("size_total") or 0
            chk = rec.get("checksum_sha256") or ""
            chk_display = chk[:16] + "…" if len(chk) > 16 else chk
            completed = (rec.get("completed_at") or "")[:19].replace("T", " ")
            self.history_table.setItem(row, 0, QTableWidgetItem(rec.get("filename") or ""))
            self.history_table.setItem(row, 1, QTableWidgetItem(rec.get("category") or ""))
            self.history_table.setItem(row, 2, QTableWidgetItem(format_size(size) if size else "—"))
            self.history_table.setItem(row, 3, QTableWidgetItem(rec.get("status") or ""))
            self.history_table.setItem(row, 4, QTableWidgetItem(chk_display))
            self.history_table.setItem(row, 5, QTableWidgetItem(completed))
            self.history_table.setItem(row, 6, QTableWidgetItem(rec.get("url") or ""))

    @Slot()
    def _on_clear_done(self):
        ids = [
            item_id for item_id, item in self.manager.items.items()
            if item.status in (DownloadStatus.COMPLETED, DownloadStatus.FAILED, DownloadStatus.DUPLICATE)
        ]
        for item_id in ids:
            self.manager.remove_item(item_id)
        self.status_bar.showMessage(f"Cleared {len(ids)} finished item(s)")

    @Slot()
    def _on_clear_history(self):
        reply = QMessageBox.question(
            self, "Clear History",
            "Clear all download history? This won't delete the files.",
            QMessageBox.Yes | QMessageBox.No,
        )
        if reply == QMessageBox.Yes:
            self.manager.db.clear()
            self.history_table.setRowCount(0)
            self.status_bar.showMessage("History cleared")

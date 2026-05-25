import json
from pathlib import Path
from datetime import datetime
from typing import Optional

from PySide6.QtCore import QObject, Signal

from .models import DownloadItem, DownloadStatus
from .downloader import DownloadWorker
from .history import HistoryDB
from .classifier import classify_url, get_filename_from_url


DEFAULT_CONFIG: dict = {
    "max_concurrent": 3,
    "download_dir": "downloads",
    "retry_attempts": 3,
}


class DownloadManager(QObject):
    item_added = Signal(object)
    item_updated = Signal(object)
    item_removed = Signal(str)
    queue_stats_changed = Signal(int, int, int, int)  # pending, downloading, completed, failed

    def __init__(self, config_path: str = "config.json"):
        super().__init__()
        self.config_path = config_path
        self.config = self._load_config()
        self.db = HistoryDB()
        self.items: dict[str, DownloadItem] = {}
        self.workers: dict[str, DownloadWorker] = {}
        self._active_count = 0
        self._ensure_dirs()

    def _load_config(self) -> dict:
        path = Path(self.config_path)
        if path.exists():
            with open(path) as f:
                loaded = json.load(f)
            return {**DEFAULT_CONFIG, **loaded}
        with open(path, "w") as f:
            json.dump(DEFAULT_CONFIG, f, indent=2)
        return DEFAULT_CONFIG.copy()

    def save_config(self):
        with open(self.config_path, "w") as f:
            json.dump(self.config, f, indent=2)

    def _ensure_dirs(self):
        Path(self.config["download_dir"]).mkdir(parents=True, exist_ok=True)

    def load_links_file(self, filepath: str) -> list[str]:
        path = Path(filepath)
        if path.suffix == ".json":
            with open(path) as f:
                data = json.load(f)
            return data if isinstance(data, list) else data.get("links", [])
        with open(path, encoding="utf-8") as f:
            return [line.strip() for line in f if line.strip() and not line.startswith("#")]

    def add_urls(self, urls: list[str]) -> int:
        existing_urls = {item.url for item in self.items.values()}
        added = 0
        for url in urls:
            url = url.strip()
            if not url.startswith(("http://", "https://")):
                continue
            if url in existing_urls:
                continue
            item = DownloadItem(url=url)
            item.filename = get_filename_from_url(url) or url.split("/")[-1][:60]
            item.category = classify_url(url)
            if self.db.is_duplicate(url):
                item.status = DownloadStatus.DUPLICATE
            self.items[item.id] = item
            existing_urls.add(url)
            self.item_added.emit(item)
            added += 1
        self._emit_stats()
        return added

    def start_downloads(self):
        for item in list(self.items.values()):
            if item.status == DownloadStatus.PENDING:
                self._maybe_start_worker(item)

    def _maybe_start_worker(self, item: DownloadItem):
        if self._active_count >= self.config["max_concurrent"]:
            return
        if item.id in self.workers:
            return
        self._start_worker(item)

    def _start_worker(self, item: DownloadItem):
        worker = DownloadWorker(
            item=item,
            download_dir=self.config["download_dir"],
            max_retries=self.config["retry_attempts"],
        )
        worker.progress.connect(self._on_progress)
        worker.resolved.connect(self._on_resolved)
        worker.completed.connect(self._on_completed)
        worker.failed.connect(self._on_failed)
        worker.status_changed.connect(self._on_status_changed)
        worker.finished.connect(lambda: self._on_worker_finished(item.id))

        self.workers[item.id] = worker
        item.status = DownloadStatus.DOWNLOADING
        self._active_count += 1
        worker.start()
        self.item_updated.emit(item)
        self._emit_stats()

    def pause_all(self):
        for worker in self.workers.values():
            worker.pause()

    def resume_all(self):
        for item_id, worker in self.workers.items():
            item = self.items.get(item_id)
            if item and item.status == DownloadStatus.PAUSED:
                worker.resume()

    def pause_item(self, item_id: str):
        if item_id in self.workers:
            self.workers[item_id].pause()

    def resume_item(self, item_id: str):
        item = self.items.get(item_id)
        if not item:
            return
        if item_id in self.workers:
            self.workers[item_id].resume()
        elif item.status == DownloadStatus.PENDING:
            self._maybe_start_worker(item)

    def retry_item(self, item_id: str):
        item = self.items.get(item_id)
        if not item or item.status != DownloadStatus.FAILED:
            return
        item.status = DownloadStatus.PENDING
        item.size_downloaded = 0
        item.error_msg = ""
        item.retry_count = 0
        self.item_updated.emit(item)
        self._maybe_start_worker(item)
        self._emit_stats()

    def remove_item(self, item_id: str):
        if item_id in self.workers:
            self.workers[item_id].stop()
        self.items.pop(item_id, None)
        self.item_removed.emit(item_id)
        self._emit_stats()

    def _on_progress(self, item_id: str, downloaded: int, total: int, speed: float):
        item = self.items.get(item_id)
        if item:
            item.size_downloaded = downloaded
            item.size_total = total
            item.speed = speed
            self.item_updated.emit(item)

    def _on_resolved(self, item_id: str, filename: str, category: str):
        item = self.items.get(item_id)
        if item:
            item.filename = filename
            item.category = category
            self.item_updated.emit(item)

    def _on_completed(self, item_id: str, dest_path: str, checksum: str):
        item = self.items.get(item_id)
        if item:
            item.status = DownloadStatus.COMPLETED
            item.dest_path = dest_path
            item.checksum_sha256 = checksum
            item.completed_at = datetime.now()
            item.filename = Path(dest_path).name
            if item.size_total == 0:
                item.size_total = item.size_downloaded
            self.db.upsert(item)
            self.item_updated.emit(item)
            self._emit_stats()

    def _on_failed(self, item_id: str, error_msg: str):
        item = self.items.get(item_id)
        if item:
            item.status = DownloadStatus.FAILED
            item.error_msg = error_msg
            self.db.upsert(item)
            self.item_updated.emit(item)
            self._emit_stats()

    def _on_status_changed(self, item_id: str, status_value: str):
        item = self.items.get(item_id)
        if not item:
            return
        try:
            item.status = DownloadStatus(status_value)
            self.item_updated.emit(item)
        except ValueError:
            pass

    def _on_worker_finished(self, item_id: str):
        self.workers.pop(item_id, None)
        self._active_count = max(0, self._active_count - 1)
        for item in self.items.values():
            if item.status == DownloadStatus.PENDING:
                self._maybe_start_worker(item)
                break

    def _emit_stats(self):
        statuses = [i.status for i in self.items.values()]
        pending = statuses.count(DownloadStatus.PENDING)
        downloading = statuses.count(DownloadStatus.DOWNLOADING)
        completed = statuses.count(DownloadStatus.COMPLETED)
        failed = statuses.count(DownloadStatus.FAILED)
        self.queue_stats_changed.emit(pending, downloading, completed, failed)

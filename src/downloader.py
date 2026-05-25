import time
import hashlib
import threading
from pathlib import Path

import requests
from PySide6.QtCore import QThread, Signal

from .models import DownloadItem, DownloadStatus
from .classifier import (
    classify_url,
    classify_by_mimetype,
    get_filename_from_response,
)

CHUNK_SIZE = 65536  # 64 KB


class DownloadWorker(QThread):
    progress = Signal(str, int, int, float)    # id, downloaded, total, speed
    resolved = Signal(str, str, str)           # id, filename, category
    completed = Signal(str, str, str)          # id, dest_path, checksum
    failed = Signal(str, str)                  # id, error_msg
    status_changed = Signal(str, str)          # id, status_value

    def __init__(self, item: DownloadItem, download_dir: str, max_retries: int = 3):
        super().__init__()
        self.item = item
        self.download_dir = download_dir
        self.max_retries = max_retries
        self._pause_event = threading.Event()
        self._pause_event.set()
        self._stop_flag = False

    def pause(self):
        self._pause_event.clear()
        self.status_changed.emit(self.item.id, DownloadStatus.PAUSED.value)

    def resume(self):
        self._pause_event.set()
        self.status_changed.emit(self.item.id, DownloadStatus.DOWNLOADING.value)

    def stop(self):
        self._stop_flag = True
        self._pause_event.set()

    def run(self):
        for attempt in range(1, self.max_retries + 1):
            if self._stop_flag:
                return
            try:
                self._download()
                return
            except Exception as e:
                if self._stop_flag:
                    return
                if attempt < self.max_retries:
                    self.status_changed.emit(self.item.id, DownloadStatus.PENDING.value)
                    time.sleep(2 ** attempt)
                else:
                    self.failed.emit(self.item.id, str(e))

    def _download(self):
        url = self.item.url
        self.status_changed.emit(self.item.id, DownloadStatus.DOWNLOADING.value)

        response = requests.get(
            url,
            stream=True,
            timeout=30,
            headers={"User-Agent": "Mozilla/5.0 DownloadManager/1.0"},
        )
        response.raise_for_status()

        content_type = response.headers.get("content-type", "")
        category = classify_by_mimetype(content_type) or classify_url(url)
        filename = get_filename_from_response(dict(response.headers), url)
        if not filename:
            filename = f"file_{self.item.id}"

        self.resolved.emit(self.item.id, filename, category)

        dest_dir = Path(self.download_dir)
        dest_dir.mkdir(parents=True, exist_ok=True)

        dest_path = dest_dir / filename
        stem = Path(filename).stem
        suffix = Path(filename).suffix
        counter = 1
        while dest_path.exists():
            dest_path = dest_dir / f"{stem}_{counter}{suffix}"
            counter += 1

        size_total = int(response.headers.get("content-length", 0))
        self.progress.emit(self.item.id, 0, size_total, 0.0)

        hasher = hashlib.sha256()
        size_downloaded = 0
        last_time = time.monotonic()
        last_bytes = 0

        with open(dest_path, "wb") as f:
            for chunk in response.iter_content(chunk_size=CHUNK_SIZE):
                if self._stop_flag:
                    dest_path.unlink(missing_ok=True)
                    return

                self._pause_event.wait()

                if self._stop_flag:
                    dest_path.unlink(missing_ok=True)
                    return

                f.write(chunk)
                hasher.update(chunk)
                size_downloaded += len(chunk)

                now = time.monotonic()
                elapsed = now - last_time
                if elapsed >= 0.4:
                    speed = (size_downloaded - last_bytes) / elapsed
                    self.progress.emit(self.item.id, size_downloaded, size_total, speed)
                    last_time = now
                    last_bytes = size_downloaded

        self.completed.emit(self.item.id, str(dest_path), hasher.hexdigest())

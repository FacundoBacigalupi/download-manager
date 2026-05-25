from enum import Enum
from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional
import uuid


class DownloadStatus(Enum):
    PENDING = "pending"
    DOWNLOADING = "downloading"
    PAUSED = "paused"
    COMPLETED = "completed"
    FAILED = "failed"
    DUPLICATE = "duplicate"


def format_size(bytes_val: int) -> str:
    if bytes_val <= 0:
        return "0 B"
    val = float(bytes_val)
    for unit in ["B", "KB", "MB", "GB", "TB"]:
        if val < 1024:
            return f"{val:.1f} {unit}"
        val /= 1024
    return f"{val:.1f} PB"


def format_speed(bytes_per_sec: float) -> str:
    return format_size(int(bytes_per_sec)) + "/s"


@dataclass
class DownloadItem:
    url: str
    id: str = field(default_factory=lambda: str(uuid.uuid4())[:8])
    status: DownloadStatus = DownloadStatus.PENDING
    filename: str = ""
    dest_path: str = ""
    category: str = "others"
    size_total: int = 0
    size_downloaded: int = 0
    speed: float = 0.0
    retry_count: int = 0
    checksum_sha256: str = ""
    error_msg: str = ""
    created_at: datetime = field(default_factory=datetime.now)
    completed_at: Optional[datetime] = None

    @property
    def progress(self) -> float:
        if self.status == DownloadStatus.COMPLETED:
            return 100.0
        if self.size_total > 0:
            return self.size_downloaded / self.size_total * 100.0
        return 0.0

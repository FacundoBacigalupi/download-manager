import sqlite3
from datetime import datetime
from typing import Optional
from .models import DownloadItem, DownloadStatus


class HistoryDB:
    def __init__(self, db_path: str = "history.db"):
        self.db_path = db_path
        self._init_db()

    def _init_db(self):
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS downloads (
                    id TEXT PRIMARY KEY,
                    url TEXT NOT NULL,
                    filename TEXT,
                    dest_path TEXT,
                    category TEXT,
                    size_total INTEGER DEFAULT 0,
                    checksum_sha256 TEXT,
                    status TEXT,
                    error_msg TEXT,
                    retry_count INTEGER DEFAULT 0,
                    created_at TEXT,
                    completed_at TEXT
                )
            """)
            conn.commit()

    def upsert(self, item: DownloadItem):
        with sqlite3.connect(self.db_path) as conn:
            conn.execute(
                """
                INSERT OR REPLACE INTO downloads
                (id, url, filename, dest_path, category, size_total, checksum_sha256,
                 status, error_msg, retry_count, created_at, completed_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    item.id, item.url, item.filename, item.dest_path,
                    item.category, item.size_total, item.checksum_sha256,
                    item.status.value, item.error_msg, item.retry_count,
                    item.created_at.isoformat(),
                    item.completed_at.isoformat() if item.completed_at else None,
                ),
            )

    def is_duplicate(self, url: str) -> bool:
        with sqlite3.connect(self.db_path) as conn:
            row = conn.execute(
                "SELECT id FROM downloads WHERE url = ? AND status = 'completed'", (url,)
            ).fetchone()
            return row is not None

    def get_all(self) -> list[dict]:
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            rows = conn.execute(
                "SELECT * FROM downloads ORDER BY created_at DESC LIMIT 500"
            ).fetchall()
            return [dict(row) for row in rows]

    def clear(self):
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("DELETE FROM downloads")
            conn.commit()

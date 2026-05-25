# Download Manager

Desktop app to download files from a list of URLs. Built with Python and PySide6.

## Features

- Load URLs from `links.txt` or `.json`, or add them manually
- Concurrent downloads with configurable limit
- Pause, resume, and retry per download
- SHA256 checksum on completion
- Duplicate detection — skips URLs already downloaded
- Download history (SQLite)
- Sort queue by name or click a stat to bring that group to the top

## Setup

```bash
pip install -r requirements.txt
python main.py
```

Requires Python 3.10+.

## Usage

1. Edit `links.txt` — one URL per line, `#` for comments
2. Click **Load links.txt** (or **+ Add URL** for manual entry)
3. Click **Download All**

Downloaded files go to the `downloads/` folder. History is saved in `history.db`.

## Configuration

Saved to `config.json` on first run. Editable via **Settings**:

| Key | Default | Description |
|-----|---------|-------------|
| `max_concurrent` | 3 | Simultaneous downloads |
| `retry_attempts` | 3 | Retries on failure (exponential backoff) |
| `download_dir` | `downloads` | Output folder |

## Project structure

```
├── main.py               Entry point
├── links.txt             URL list
├── src/
│   ├── models.py         Data classes and enums
│   ├── classifier.py     File type detection and filename parsing
│   ├── history.py        SQLite persistence
│   ├── downloader.py     QThread worker (stream, pause/resume, checksum)
│   ├── manager.py        Queue and concurrency control
│   └── ui/
│       ├── main_window.py
│       ├── download_card.py
│       ├── add_url_dialog.py
│       └── settings_dialog.py
```

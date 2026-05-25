from pathlib import Path
import re

EXTENSION_CATEGORIES: dict[str, str] = {
    ".jpg": "images", ".jpeg": "images", ".png": "images", ".gif": "images",
    ".bmp": "images", ".webp": "images", ".svg": "images", ".ico": "images",
    ".tiff": "images", ".heic": "images",
    ".mp4": "videos", ".mkv": "videos", ".avi": "videos", ".mov": "videos",
    ".wmv": "videos", ".flv": "videos", ".webm": "videos", ".m4v": "videos",
    ".3gp": "videos", ".ts": "videos",
    ".mp3": "audio", ".wav": "audio", ".flac": "audio", ".aac": "audio",
    ".ogg": "audio", ".m4a": "audio", ".wma": "audio", ".opus": "audio",
    ".pdf": "pdfs",
    ".doc": "docs", ".docx": "docs", ".xls": "docs", ".xlsx": "docs",
    ".ppt": "docs", ".pptx": "docs", ".odt": "docs", ".txt": "docs",
    ".csv": "docs", ".md": "docs",
    ".zip": "zips", ".rar": "zips", ".7z": "zips", ".tar": "zips",
    ".gz": "zips", ".bz2": "zips", ".xz": "zips", ".iso": "zips",
    ".py": "code", ".js": "code", ".ts": "code", ".html": "code",
    ".css": "code", ".json": "code", ".xml": "code", ".yaml": "code",
}

MIME_CATEGORIES: dict[str, str] = {
    "image/": "images",
    "video/": "videos",
    "audio/": "audio",
    "application/pdf": "pdfs",
    "application/zip": "zips",
    "application/x-rar": "zips",
    "application/x-tar": "zips",
    "application/gzip": "zips",
    "text/": "docs",
}

CATEGORY_ICONS: dict[str, str] = {
    "images": "🖼",
    "videos": "🎬",
    "audio": "🎵",
    "pdfs": "📄",
    "docs": "📝",
    "zips": "📦",
    "code": "💻",
    "others": "📁",
}


def classify_url(url: str) -> str:
    path = Path(url.split("?")[0])
    ext = path.suffix.lower()
    return EXTENSION_CATEGORIES.get(ext, "others")


def classify_by_mimetype(content_type: str) -> str:
    ct = content_type.split(";")[0].strip().lower()
    for mime, category in MIME_CATEGORIES.items():
        if ct.startswith(mime):
            return category
    return ""


def get_filename_from_url(url: str) -> str:
    path = Path(url.split("?")[0])
    name = path.name
    if name and "." in name:
        return name
    return ""


def get_filename_from_response(headers: dict, url: str) -> str:
    content_disp = headers.get("content-disposition", "")
    if "filename=" in content_disp:
        match = re.search(r'filename=["\']?([^"\';\r\n]+)', content_disp)
        if match:
            name = match.group(1).strip().strip('"\'')
            if name:
                return name
    return get_filename_from_url(url)

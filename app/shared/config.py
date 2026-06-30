from __future__ import annotations

import os
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[2]
DATA_DIR = ROOT_DIR / "data"
UPLOAD_DIR = DATA_DIR / "uploads"
NORMALIZED_DIR = DATA_DIR / "normalized"
TRANSCRIPT_DIR = DATA_DIR / "transcripts"
META_SUFFIX = ".meta.json"

ALLOWED_EXTENSIONS = {".wav", ".mp3", ".m4a", ".flac", ".ogg", ".aac", ".mp4", ".webm"}

DEFAULT_MODEL = os.getenv("WHISPER_MODEL", "base")
CHUNK_SECONDS = int(os.getenv("WHISPER_CHUNK_SECONDS", "30"))
OVERLAP_SECONDS = int(os.getenv("WHISPER_OVERLAP_SECONDS", "2"))

for directory in (DATA_DIR, UPLOAD_DIR, NORMALIZED_DIR, TRANSCRIPT_DIR):
    directory.mkdir(parents=True, exist_ok=True)

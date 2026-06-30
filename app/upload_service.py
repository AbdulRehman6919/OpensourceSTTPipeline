from __future__ import annotations

import secrets
import string
from datetime import datetime, timezone
from pathlib import Path

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse

from app.shared.config import ALLOWED_EXTENSIONS, UPLOAD_DIR, META_SUFFIX
from app.shared.json_io import write_json

app = FastAPI(title="Upload Service", version="1.0.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/")
def index() -> FileResponse:
    return FileResponse(Path(__file__).resolve().parents[1] / "web" / "index.html")


def _generate_random_job_id(length: int = 8) -> str:
    alphabet = string.ascii_lowercase + string.digits
    for _ in range(10):
        candidate = "".join(secrets.choice(alphabet) for _ in range(length))
        existing_meta = UPLOAD_DIR / f"{candidate}{META_SUFFIX}"
        if not existing_meta.exists():
            return candidate
    raise HTTPException(status_code=500, detail="Could not allocate unique job_id")


def create_upload_job_from_bytes(filename: str | None, data: bytes) -> dict:
    suffix = Path(filename or "").suffix.lower()
    if suffix not in ALLOWED_EXTENSIONS:
        raise HTTPException(status_code=400, detail=f"Unsupported format: {suffix or 'unknown'}")
    if not data:
        raise HTTPException(status_code=400, detail="Uploaded file is empty")

    job_id = _generate_random_job_id()
    destination = UPLOAD_DIR / f"{job_id}{suffix}"
    destination.write_bytes(data)

    metadata_path = UPLOAD_DIR / f"{job_id}{META_SUFFIX}"
    metadata = {
        "job_id": job_id,
        "original_filename": filename,
        "uploaded_at": datetime.now(timezone.utc).isoformat(),
        "stored_path": str(destination),
        "suffix": suffix,
        "size_bytes": len(data),
        "status": "uploaded",
    }
    write_json(metadata_path, metadata)
    return metadata


@app.post("/upload")
async def upload_audio(file: UploadFile = File(...)) -> dict:
    data = await file.read()
    metadata = create_upload_job_from_bytes(file.filename, data)
    job_id = metadata["job_id"]

    return {
        "job_id": job_id,
        "message": "Audio accepted",
        "next": {
            "transcribe": f"/transcribe/{job_id}",
            "timestamps": f"/timestamps/{job_id}",
        },
    }

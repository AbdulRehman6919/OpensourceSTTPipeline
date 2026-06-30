from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI, File, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse

from app.timestamp_service import get_timestamp_payload
from app.transcription_service import transcribe_job
from app.upload_service import create_upload_job_from_bytes

app = FastAPI(title="Speech-to-Text Unified Service", version="2.0.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/")
def index() -> FileResponse:
    return FileResponse(Path(__file__).resolve().parents[1] / "web" / "index.html")

@app.post("/process")
async def process_audio(file: UploadFile = File(...)) -> dict:
    data = await file.read()
    upload_meta = create_upload_job_from_bytes(file.filename, data)
    payload = transcribe_job(upload_meta["job_id"])
    timestamp_payload = get_timestamp_payload(upload_meta["job_id"])
    payload["segments"] = timestamp_payload["segments"]
    return payload

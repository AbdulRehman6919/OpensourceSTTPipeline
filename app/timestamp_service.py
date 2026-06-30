from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from app.shared.config import TRANSCRIPT_DIR
from app.shared.json_io import read_json

app = FastAPI(title="Timestamp Service", version="1.0.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


def get_timestamp_payload(job_id: str) -> dict:
    transcript_path = TRANSCRIPT_DIR / f"{job_id}.json"
    if not transcript_path.exists():
        raise HTTPException(status_code=404, detail="Transcription not found. Call /transcribe/{job_id} first")

    transcript = read_json(transcript_path)

    return {
        "job_id": job_id,
        "text": transcript.get("text", ""),
        "segments": transcript.get("segments", []),
    }


@app.get("/timestamps/{job_id}")
def get_timestamps(job_id: str) -> dict:
    return get_timestamp_payload(job_id)

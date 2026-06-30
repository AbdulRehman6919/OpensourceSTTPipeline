from __future__ import annotations

import tempfile
import time
from pathlib import Path

import whisper
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydub import AudioSegment

from app.shared.config import (
    CHUNK_SECONDS,
    DEFAULT_MODEL,
    META_SUFFIX,
    NORMALIZED_DIR,
    OVERLAP_SECONDS,
    TRANSCRIPT_DIR,
    UPLOAD_DIR,
)
from app.shared.json_io import read_json, write_json

app = FastAPI(title="Transcription Service", version="1.0.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)
model = whisper.load_model(DEFAULT_MODEL)


def _normalize_audio(input_path: Path, output_path: Path) -> float:
    audio = AudioSegment.from_file(input_path)
    audio = audio.set_channels(1).set_frame_rate(16000)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    audio.export(output_path, format="wav")
    return len(audio) / 1000.0


def _transcribe_whole_file(wav_path: Path) -> dict:
    return model.transcribe(str(wav_path), verbose=False)


def _transcribe_in_chunks(wav_path: Path, total_seconds: float) -> dict:
    audio = AudioSegment.from_wav(wav_path)
    chunk_ms = CHUNK_SECONDS * 1000
    overlap_ms = OVERLAP_SECONDS * 1000

    all_segments: list[dict] = []
    text_parts: list[str] = []
    cursor = 0

    while cursor < len(audio):
        end = min(cursor + chunk_ms, len(audio))
        chunk = audio[cursor:end]

        with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tmp:
            tmp_path = Path(tmp.name)
        chunk.export(tmp_path, format="wav")

        try:
            result = model.transcribe(str(tmp_path), verbose=False)
        finally:
            if tmp_path.exists():
                tmp_path.unlink(missing_ok=True)

        shift_seconds = cursor / 1000.0

        for seg in result.get("segments", []):
            all_segments.append(
                {
                    "start": round(seg["start"] + shift_seconds, 3),
                    "end": round(seg["end"] + shift_seconds, 3),
                    "text": seg["text"].strip(),
                }
            )

        segment_text = result.get("text", "").strip()
        if segment_text:
            text_parts.append(segment_text)

        if end == len(audio):
            break

        cursor = max(end - overlap_ms, cursor + 1)

    return {
        "text": " ".join(text_parts).strip(),
        "segments": all_segments,
        "duration_seconds": round(total_seconds, 3),
    }


@app.post("/transcribe/{job_id}")
def transcribe_job(job_id: str) -> dict:
    metadata_path = UPLOAD_DIR / f"{job_id}{META_SUFFIX}"
    if not metadata_path.exists():
        raise HTTPException(status_code=404, detail="Unknown job_id")

    metadata = read_json(metadata_path)
    input_path = Path(metadata["stored_path"])
    if not input_path.exists():
        raise HTTPException(status_code=404, detail="Uploaded file missing")

    normalized_path = NORMALIZED_DIR / f"{job_id}.wav"
    start = time.perf_counter()
    duration_seconds = _normalize_audio(input_path, normalized_path)

    if duration_seconds > CHUNK_SECONDS:
        result = _transcribe_in_chunks(normalized_path, duration_seconds)
    else:
        whisper_result = _transcribe_whole_file(normalized_path)
        result = {
            "text": whisper_result.get("text", "").strip(),
            "segments": [
                {
                    "start": round(seg["start"], 3),
                    "end": round(seg["end"], 3),
                    "text": seg["text"].strip(),
                }
                for seg in whisper_result.get("segments", [])
            ],
            "duration_seconds": round(duration_seconds, 3),
            "language": whisper_result.get("language", "unknown"),
        }

    elapsed = round(time.perf_counter() - start, 3)
    payload = {
        "job_id": job_id,
        "model": DEFAULT_MODEL,
        "text": result["text"],
        "segments": result["segments"],
        "duration_seconds": result["duration_seconds"],
        "processing_seconds": elapsed,
        "language": result.get("language", "unknown"),
    }

    write_json(TRANSCRIPT_DIR / f"{job_id}.json", payload)
    metadata["status"] = "transcribed"
    metadata["transcript_path"] = str(TRANSCRIPT_DIR / f"{job_id}.json")
    write_json(metadata_path, metadata)

    return payload


@app.post("/transcribe/{job_id}")
def transcribe(job_id: str) -> dict:
    payload = transcribe_job(job_id)

    return {
        "job_id": job_id,
        "text": payload["text"],
        "language": payload["language"],
        "duration_seconds": payload["duration_seconds"],
        "processing_seconds": payload["processing_seconds"],
    }

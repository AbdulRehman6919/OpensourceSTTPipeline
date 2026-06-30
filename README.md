# Speech-to-Text Pipeline (Whisper + FastAPI)

This project is a simple, production-style speech-to-text pipeline built with `openai/whisper` and `FastAPI`.
It accepts an audio file, normalizes it, transcribes speech to text, and returns segment-level timestamps in a single API response.

The app also includes a small browser UI to make upload and transcription easy during demos.

## Architecture (Current)

- Single FastAPI service on one port (`8001`)
- Single endpoint: `POST /process`
- HTML frontend served at `GET /`
- File-based artifacts for uploads, normalized audio, and transcript JSON

## Project Hierarchy

```text
SpeectToText Piepline/
|-- app/
|   |-- main.py                    # Unified API + Whisper pipeline
|   |-- shared/
|   |   |-- config.py              # Paths, model, chunk settings
|   |   |-- json_io.py             # JSON read/write helpers
|   |-- upload_service.py          # Legacy split-service file 
|   |-- transcription_service.py   # Legacy split-service file 
|   |-- timestamp_service.py       # Legacy split-service file 
|-- web/
|   |-- index.html                 # Frontend UI
|-- data/
|   |-- uploads/                   # Original uploads + metadata
|   |-- normalized/                # Converted WAV files (16kHz mono)
|   |-- transcripts/               # Final transcription JSON output
|-- requirements.txt
|-- README.md
```

## Prerequisites

- Python 3.10+ (recommended)
- FFmpeg installed and available in PATH

Verify FFmpeg:

```bash
ffmpeg -version
```

If FFmpeg is not installed:

Windows (PowerShell/CMD):

```bash
winget install --id Gyan.FFmpeg -e
```

Ubuntu/Linux:

```bash
sudo apt update
sudo apt install -y ffmpeg
```

## Installation

### 1) Create and activate virtual environment (recommended)

```bash
python -m venv .venv
```

Windows (PowerShell):

```bash
.\.venv\Scripts\Activate.ps1
```

### 2) Install dependencies from requirements

```bash
pip install -r requirements.txt
```

### 3) Optional: install core libraries manually (if needed)

```bash
pip install fastapi uvicorn python-multipart openai-whisper pydub
```

## Run the Application

From project root:

```bash
uvicorn app.main:app --host 0.0.0.0 --port 8001 --reload
```

Open in browser:

- UI: `http://localhost:8001/`
- API docs: `http://localhost:8001/docs`

## API Usage

### Process audio (single call)

```bash
curl -X POST "http://localhost:8001/process" -F "file=@sample.mp3"
```

Response includes:

- `job_id`
- `text` (full transcript)
- `segments[]` with `start`, `end`, `text`
- `language`, `duration_seconds`, `processing_seconds`, `model`

## Configuration

Environment variables:

- `WHISPER_MODEL` (default: `base`)
- `WHISPER_CHUNK_SECONDS` (default: `30`)
- `WHISPER_OVERLAP_SECONDS` (default: `2`)

Example (PowerShell):

```bash
$env:WHISPER_MODEL="small"
$env:WHISPER_CHUNK_SECONDS="30"
uvicorn app.main:app --host 0.0.0.0 --port 8001 --reload
```

## Notes

- Internally, audio is normalized to mono 16kHz WAV before transcription.
- For long files, transcription runs in chunks and then merges timestamped segments.
- Segment entries are Whisper phrase-level outputs, not raw fixed chunk boundaries.

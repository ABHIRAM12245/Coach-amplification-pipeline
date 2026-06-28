# CoachClips Backend

The backend is a high-performance, asynchronous pipeline built with **FastAPI**. It handles heavy video processing, Whisper transcription, and multi-stage LLM coordination.

## Core Technologies
- **FastAPI**: API framework and background task orchestration.
- **SQLModel / SQLite**: Lightweight session state management.
- **faster-whisper**: High-speed, word-level audio transcription running natively on CPU/GPU.
- **FFmpeg**: Video extraction, slicing, rendering, and subtitle burn-in.
- **OpenAI SDK**: Used as the universal client for accessing OpenAI, OpenRouter, and Local Ollama APIs.

## Directory Structure
- `routes/`: API endpoints for uploading, polling, and downloading.
- `pipeline/`: The `orchestrator.py` which glues the entire 10-step process together.
- `conversation_analysis/`: Semantic chunking and local insight extraction.
- `story_engine/`: Global narrative generation.
- `highlight_selection/`: Mathematical fallback and timestamp validation.
- `clip_generation/`: FFmpeg video slicing.
- `subtitle_generation/`: `.ass` subtitle format generation.
- `storage/`: Ephemeral session storage (videos, audio, JSON states).

## Development
To run the backend locally with auto-reloading:
```bash
uvicorn backend.main:app --reload
```
API Documentation is automatically generated at `http://localhost:8000/docs`.

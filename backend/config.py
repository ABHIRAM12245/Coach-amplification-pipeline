"""
Application configuration.
All settings are loaded from environment variables — nothing is hardcoded.
Import this module everywhere you need a config value.
"""
import os
from pathlib import Path
from dotenv import load_dotenv

# Load .env from the project root (one level above backend/) and override environment to support uvicorn hot-reloading.
load_dotenv(Path(__file__).parent.parent / ".env", override=True)

# ── Paths ─────────────────────────────────────────────────────────────────────
BASE_DIR = Path(__file__).parent.parent
STORAGE_DIR = BASE_DIR / "storage" / "sessions"

# ── Provider Configuration ────────────────────────────────────────────────────
LLM_PROVIDER: str = os.getenv("LLM_PROVIDER", "openai").lower()

# ── OpenAI / OpenRouter / Ollama ──────────────────────────────────────────────
# OPENAI_BASE_URL: leave blank for OpenAI direct.
# For OpenRouter set it to: https://openrouter.ai/api/v1
OPENAI_API_KEY:  str = os.getenv("OPENAI_API_KEY",  "")
OPENAI_BASE_URL: str = os.getenv("OPENAI_BASE_URL", "")   # optional override
OPENAI_MODEL:    str = os.getenv("OPENAI_MODEL",    "gpt-4o-mini")
OPENAI_FALLBACK_MODELS: list[str] = [
    model.strip()
    for model in os.getenv("OPENAI_FALLBACK_MODELS", "").split(",")
    if model.strip()
]
LLM_RETRIES: int = int(os.getenv("LLM_RETRIES", "1"))
LLM_TIMEOUT_SECONDS: float = float(os.getenv("LLM_TIMEOUT_SECONDS", "60"))
LLM_TEMPERATURE: float = float(os.getenv("LLM_TEMPERATURE", "0.25"))

# ── Optional Vision / Body Language ──────────────────────────────────────────
# Body language is only supporting evidence. Keep it disabled unless a
# vision-capable model is configured, so text-only models still run cleanly.
BODY_LANGUAGE_ENABLED: bool = os.getenv("BODY_LANGUAGE_ENABLED", "false").lower() == "true"
VISION_MODEL: str = os.getenv("VISION_MODEL", "")

# ── Reasoning / Token Management ─────────────────────────────────────────────
TRANSCRIPT_CHUNK_MAX_CHARS: int = int(os.getenv("TRANSCRIPT_CHUNK_MAX_CHARS", "9000"))
TRANSCRIPT_CHUNK_OVERLAP_SEGMENTS: int = int(os.getenv("TRANSCRIPT_CHUNK_OVERLAP_SEGMENTS", "2"))

# ── Whisper ───────────────────────────────────────────────────────────────────
WHISPER_MODEL_SIZE: str = os.getenv("WHISPER_MODEL_SIZE", "base")
WHISPER_DEVICE: str = os.getenv("WHISPER_DEVICE", "cpu")
WHISPER_COMPUTE_TYPE: str = os.getenv("WHISPER_COMPUTE_TYPE", "int8")

# ── Highlight Rules ───────────────────────────────────────────────────────────
MAX_HIGHLIGHTS: int = int(os.getenv("MAX_HIGHLIGHTS", "8"))
MIN_HIGHLIGHT_DURATION: int = int(os.getenv("MIN_HIGHLIGHT_DURATION", "30"))   # seconds
MAX_HIGHLIGHT_DURATION: int = int(os.getenv("MAX_HIGHLIGHT_DURATION", "120"))  # seconds

# Highlight Reel constraints
REEL_MIN_SECONDS: int = int(os.getenv("REEL_MIN_SECONDS", "90"))
REEL_MAX_SECONDS: int = int(os.getenv("REEL_MAX_SECONDS", "300"))

# Video processing
VERTICAL_OUTPUT: bool = os.getenv("VERTICAL_OUTPUT", "true").lower() == "true"

# ── Upload ────────────────────────────────────────────────────────────────────
MAX_UPLOAD_SIZE_MB: int = int(os.getenv("MAX_UPLOAD_SIZE_MB", "2048"))
ALLOWED_VIDEO_FORMATS: list[str] = os.getenv(
    "ALLOWED_VIDEO_FORMATS", "mp4,mov,mkv,webm,avi"
).split(",")

# ── Server ────────────────────────────────────────────────────────────────────
API_HOST: str = os.getenv("API_HOST", "0.0.0.0")
API_PORT: int = int(os.getenv("API_PORT", "8000"))
FRONTEND_URL: str = os.getenv("FRONTEND_URL", "http://localhost:5173")

# ── Database ──────────────────────────────────────────────────────────────────
DATABASE_URL: str = os.getenv(
    "DATABASE_URL", f"sqlite:///{BASE_DIR}/coaching_highlights.db"
)

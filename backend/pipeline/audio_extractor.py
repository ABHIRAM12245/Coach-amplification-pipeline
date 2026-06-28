"""
Audio extraction step.

Uses FFmpeg (subprocess) to pull audio out of any video format and
convert it to 16 kHz mono WAV — the exact format faster-whisper expects.

Why subprocess instead of ffmpeg-python?
  subprocess gives us direct control over FFmpeg args and error output,
  which is easier to debug than ffmpeg-python's fluent API for this use case.
"""
import logging
import subprocess
from pathlib import Path

from ..storage.session_store import SessionStore

logger = logging.getLogger(__name__)


def extract_audio(store: SessionStore) -> Path:
    """
    Extract audio from the session's original video file.

    Output: 16 kHz, mono, signed 16-bit PCM WAV
    (optimal for Whisper without quality loss).

    Raises:
        FileNotFoundError: if the video file is missing
        RuntimeError:      if FFmpeg exits with a non-zero code
    """
    video_path = store.video_path
    audio_path = store.audio_path

    if not video_path.exists():
        raise FileNotFoundError(f"Video not found: {video_path}")

    logger.info(f"Extracting audio: {video_path.name} → {audio_path.name}")

    cmd = [
        "ffmpeg",
        "-y",                      # overwrite output without prompting
        "-i", str(video_path),     # input video
        "-vn",                     # strip video stream
        "-acodec", "pcm_s16le",    # WAV codec (16-bit signed little-endian)
        "-ar",     "16000",        # 16 kHz sample rate (Whisper optimum)
        "-ac",     "1",            # mono
        str(audio_path),
    ]

    result = subprocess.run(cmd, capture_output=True, text=True)

    if result.returncode != 0:
        raise RuntimeError(
            f"FFmpeg audio extraction failed (exit {result.returncode}):\n"
            f"{result.stderr[-2000:]}"   # last 2000 chars to avoid huge logs
        )

    if not audio_path.exists() or audio_path.stat().st_size == 0:
        raise RuntimeError("FFmpeg ran but produced no audio output")

    size_mb = audio_path.stat().st_size / (1024 * 1024)
    logger.info(f"Audio ready: {audio_path.name} ({size_mb:.1f} MB)")
    return audio_path

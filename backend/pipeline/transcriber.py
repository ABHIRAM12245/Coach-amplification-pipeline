"""
Transcription step using faster-whisper.

faster-whisper is a reimplementation of OpenAI Whisper using CTranslate2.
It's 4x faster than original Whisper on CPU with the same accuracy.

The model is loaded once and cached globally — subsequent sessions reuse it.
Word-level timestamps are enabled so the analyzer gets precise cut points.
"""
import json
import logging
from typing import Any, Dict

from ..config import WHISPER_COMPUTE_TYPE, WHISPER_DEVICE, WHISPER_MODEL_SIZE
from ..storage.session_store import SessionStore

logger = logging.getLogger(__name__)

# Module-level cache: loaded once, reused across all sessions
_model = None


def _get_model():
    """Lazy-load and cache the Whisper model."""
    global _model
    if _model is None:
        logger.info(
            f"Loading Whisper model '{WHISPER_MODEL_SIZE}' on {WHISPER_DEVICE} "
            f"(first run may download the model)…"
        )
        from faster_whisper import WhisperModel
        _model = WhisperModel(
            WHISPER_MODEL_SIZE,
            device=WHISPER_DEVICE,
            compute_type=WHISPER_COMPUTE_TYPE,
        )
        logger.info("Whisper model loaded and cached")
    return _model


def transcribe(store: SessionStore) -> Dict[str, Any]:
    """
    Transcribe the session's WAV audio file.

    Returns:
        {
            "full_text":        "The complete transcript as one string",
            "segments":         [{"start": 0.0, "end": 5.2, "text": "…"}],
            "duration_seconds": 3612.5,
            "language":         "en",
        }

    Raises:
        FileNotFoundError: if audio.wav is missing
        Exception:         propagates faster-whisper errors
    """
    audio_path = store.audio_path

    if not audio_path.exists():
        raise FileNotFoundError(f"Audio file not found: {audio_path}")

    logger.info(f"Starting transcription: {audio_path.name}")
    model = _get_model()

    segments_gen, info = model.transcribe(
        str(audio_path),
        word_timestamps=True,        # needed for accurate clip timestamps
        language=None,               # auto-detect language
        vad_filter=True,             # Voice Activity Detection: skip silence
        vad_parameters=dict(
            min_silence_duration_ms=500,
            speech_pad_ms=400,
        ),
    )

    # Materialise the generator — this is where the heavy work happens
    segments = []
    text_parts = []

    for seg in segments_gen:
        words_data = []
        if getattr(seg, 'words', None):
            for w in seg.words:
                words_data.append({
                    "start": round(w.start, 3),
                    "end": round(w.end, 3),
                    "word": w.word.strip()
                })
        
        segments.append({
            "start": round(seg.start, 3),
            "end":   round(seg.end, 3),
            "text":  seg.text.strip(),
            "words": words_data
        })
        text_parts.append(seg.text.strip())

    if not segments:
        raise RuntimeError("Transcription produced zero segments — is the audio silent?")

    full_text       = " ".join(text_parts)
    duration        = getattr(info, "duration", segments[-1]["end"])
    detected_lang   = getattr(info, "language", "en")

    result = {
        "full_text":        full_text,
        "segments":         segments,
        "duration_seconds": duration,
        "language":         detected_lang,
    }

    _save_transcript_files(store, result)

    logger.info(
        f"Transcription complete: {len(segments)} segments, "
        f"{duration:.0f}s, lang={detected_lang}"
    )
    return result


def _save_transcript_files(store: SessionStore, result: Dict[str, Any]) -> None:
    """Persist transcript as human-readable .txt and machine-readable .json."""

    # ── Plain text (human-readable, with timestamps) ──────────────────────────
    lines = []
    for seg in result["segments"]:
        start = _fmt_time(seg["start"])
        end   = _fmt_time(seg["end"])
        lines.append(f"[{start} → {end}]  {seg['text']}")

    store.transcript_txt_path.write_text(
        "\n".join(lines),
        encoding="utf-8",
    )

    # ── JSON (used by the analyzer) ───────────────────────────────────────────
    store.transcript_json_path.write_text(
        json.dumps(result, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )


def _fmt_time(seconds: float) -> str:
    s          = int(seconds)
    h, rest    = divmod(s, 3600)
    m, s       = divmod(rest, 60)
    return f"{h:02d}:{m:02d}:{s:02d}"

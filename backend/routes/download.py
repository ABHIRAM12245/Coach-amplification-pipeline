"""
GET /api/sessions/{session_id}/download/{file_type}

Streams processed output files for download.
file_type options: reel | transcript | summary | timestamps
"""
import logging

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse
from sqlmodel import Session as DBSession

from ..database import get_session
from ..models import Session, SessionStatus
from ..storage.session_store import SessionStore

logger = logging.getLogger(__name__)
router = APIRouter()

# Maps URL slug → (disk filename, MIME type)
FILE_TYPES = {
    "reel":       ("highlight_reel.mp4", "video/mp4"),
    "transcript": ("transcript.txt",     "text/plain; charset=utf-8"),
    "summary":    ("summary.txt",        "text/plain; charset=utf-8"),
    "timestamps": ("timestamps.txt",     "text/plain; charset=utf-8"),
}


@router.get("/sessions/{session_id}/download/{file_type}")
def download_file(
    session_id: str,
    file_type: str,
    db: DBSession = Depends(get_session),
):
    """Download a processed output file for a completed session."""
    # ── Guard checks ──────────────────────────────────────────────────────────
    session = db.get(Session, session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")

    if session.status != SessionStatus.COMPLETED:
        raise HTTPException(status_code=400, detail="Session processing is not yet complete")

    if file_type not in FILE_TYPES:
        raise HTTPException(
            status_code=400,
            detail=f"Unknown file type. Choose from: {list(FILE_TYPES.keys())}",
        )

    # ── Resolve file path ─────────────────────────────────────────────────────
    store    = SessionStore(session_id)
    filename, media_type = FILE_TYPES[file_type]

    path_map = {
        "reel":       store.highlight_reel_path,
        "transcript": store.transcript_txt_path,
        "summary":    store.summary_path,
        "timestamps": store.timestamps_path,
    }
    file_path = path_map[file_type]

    # ── Generate text files on first download if missing ──────────────────────
    if file_type == "summary" and not file_path.exists():
        _write_summary_file(session, store)

    if file_type == "timestamps" and not file_path.exists():
        _write_timestamps_file(session, store)

    if not file_path.exists():
        raise HTTPException(status_code=404, detail=f"Output file not found: {filename}")

    # ── Build a clean download filename ──────────────────────────────────────
    base_name  = session.original_filename.rsplit(".", 1)[0]
    ext        = filename.rsplit(".", 1)[1]
    dl_name    = f"{base_name}_{file_type}.{ext}"

    return FileResponse(
        path=str(file_path),
        filename=dl_name,
        media_type=media_type,
    )


# ── Text file generators ──────────────────────────────────────────────────────

def _write_summary_file(session: Session, store: SessionStore) -> None:
    lines = [
        "SESSION SUMMARY",
        "=" * 60,
        "",
        f"File:     {session.original_filename}",
    ]
    if session.duration_seconds:
        m, s = divmod(int(session.duration_seconds), 60)
        lines.append(f"Duration: {m}m {s}s")
    lines += ["", "=" * 60, "", "SUMMARY", ""]
    lines.append(session.summary_text or "No summary available.")

    themes = session.get_key_themes()
    if themes:
        lines += ["", "=" * 60, "", "KEY THEMES", ""]
        for i, theme in enumerate(themes, 1):
            lines.append(f"  {i}. {theme}")

    store.summary_path.write_text("\n".join(lines), encoding="utf-8")


def _write_timestamps_file(session: Session, store: SessionStore) -> None:
    highlights = session.get_highlights()
    lines = [
        "HIGHLIGHT TIMESTAMPS",
        "=" * 60,
        "",
        f"File:            {session.original_filename}",
        f"Total Highlights: {len(highlights)}",
        "",
        "=" * 60,
        "",
    ]
    for i, h in enumerate(highlights, 1):
        start = _fmt_time(h.get("start_seconds", 0))
        end   = _fmt_time(h.get("end_seconds", 0))
        reason = h.get("clip_explanation") or h.get("reason", "")
        lines += [
            f"HIGHLIGHT {i}: {h.get('title', 'Untitled')}",
            f"  Timecode:     {start} → {end}",
            f"  Story Role:   {h.get('narrative_role', 'N/A')}",
            f"  Impact Score: {h.get('impact_score', 'N/A')}/10",
            f"  Reason:       {reason}",
            "",
        ]
    store.timestamps_path.write_text("\n".join(lines), encoding="utf-8")


def _fmt_time(seconds: float) -> str:
    s = int(seconds)
    h, remainder = divmod(s, 3600)
    m, s         = divmod(remainder, 60)
    return f"{h:02d}:{m:02d}:{s:02d}"

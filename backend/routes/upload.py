"""
POST /api/upload

Accepts a multipart video file upload, creates a Session record,
saves the file to disk, and fires the processing pipeline as a
background task. Returns immediately with a session_id for polling.
"""
import logging
from pathlib import Path

from fastapi import APIRouter, BackgroundTasks, Depends, File, HTTPException, UploadFile
from sqlmodel import Session as DBSession

from ..config import ALLOWED_VIDEO_FORMATS, MAX_UPLOAD_SIZE_MB
from ..database import get_session
from ..models import Session, SessionStatus, UploadResponse
from ..pipeline.orchestrator import run_pipeline
from ..storage.session_store import SessionStore

logger = logging.getLogger(__name__)
router = APIRouter()


@router.post("/upload", response_model=UploadResponse, status_code=202)
async def upload_video(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    db: DBSession = Depends(get_session),
):
    """
    Upload a coaching session video for processing.

    Returns 202 Accepted immediately — processing happens in the background.
    Poll GET /api/sessions/{session_id} to track progress.
    """
    # ── Validate extension ────────────────────────────────────────────────────
    ext = Path(file.filename or "").suffix.lstrip(".").lower()
    if ext not in ALLOWED_VIDEO_FORMATS:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported format '.{ext}'. Allowed: {', '.join(ALLOWED_VIDEO_FORMATS)}",
        )

    # ── Create DB session record ──────────────────────────────────────────────
    session = Session(
        original_filename=file.filename or f"upload.{ext}",
        stored_filename=f"original.{ext}",
        status=SessionStatus.PENDING,
        progress_message="Upload received — streaming to disk",
    )
    db.add(session)
    db.commit()
    db.refresh(session)

    # ── Write file to disk and validate size via streaming ───────────────────
    store = SessionStore(session.id)
    store.ensure_dirs()
    video_path = store.video_path_for_ext(ext)
    
    bytes_written = 0
    max_bytes = MAX_UPLOAD_SIZE_MB * 1024 * 1024

    try:
        with open(video_path, "wb") as buffer:
            while chunk := await file.read(1024 * 1024 * 5): # 5MB chunks
                bytes_written += len(chunk)
                if bytes_written > max_bytes:
                    video_path.unlink()
                    raise HTTPException(
                        status_code=413,
                        detail=f"File too large. Maximum: {MAX_UPLOAD_SIZE_MB} MB",
                    )
                buffer.write(chunk)
    except Exception as e:
        logger.error(f"Failed to write file for session {session.id}: {e}")
        if not isinstance(e, HTTPException):
            raise HTTPException(status_code=500, detail="Failed to save uploaded file")
        raise
        
    size_mb = bytes_written / (1024 * 1024)

    logger.info(
        f"Session {session.id}: '{file.filename}' saved ({size_mb:.1f} MB). "
        f"Launching pipeline."
    )

    # ── Fire pipeline in background ───────────────────────────────────────────
    background_tasks.add_task(run_pipeline, session.id)

    return UploadResponse(
        session_id=session.id,
        message="Upload successful. Processing has started.",
        status=SessionStatus.PENDING,
    )

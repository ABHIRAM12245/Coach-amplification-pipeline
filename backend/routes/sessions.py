"""
GET /api/sessions/{session_id}   — poll status + get results
GET /api/sessions                — list recent sessions
"""
import logging

from fastapi import APIRouter, Depends, HTTPException
from sqlmodel import Session as DBSession, select

from ..database import get_session
from ..models import Session, SessionResponse

logger = logging.getLogger(__name__)
router = APIRouter()


@router.get("/sessions/{session_id}", response_model=SessionResponse)
def get_session_status(
    session_id: str,
    db: DBSession = Depends(get_session),
):
    """
    Poll this endpoint every 2–3 seconds while processing.
    Returns full session data including transcript, summary, and highlights
    once status == 'completed'.
    """
    session = db.get(Session, session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    return session


@router.get("/sessions", response_model=list[SessionResponse])
def list_sessions(db: DBSession = Depends(get_session)):
    """Return the 50 most recent sessions, newest first."""
    sessions = db.exec(
        select(Session).order_by(Session.created_at.desc()).limit(50)
    ).all()
    return sessions

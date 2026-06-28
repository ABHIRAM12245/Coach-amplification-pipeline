"""
Database models and API response schemas.

Key design decision: We use SQLModel which combines SQLAlchemy (ORM) and
Pydantic (validation) in one class. DB table models use `table=True`;
API response schemas don't (they're pure Pydantic).
"""
import json
from enum import Enum
from uuid import uuid4
from datetime import datetime
from typing import Optional, List
from sqlmodel import SQLModel, Field


# ── Enums ─────────────────────────────────────────────────────────────────────

class SessionStatus(str, Enum):
    PENDING          = "pending"
    PROCESSING       = "processing"       # audio extraction
    TRANSCRIBING     = "transcribing"     # whisper running
    ANALYZING        = "analyzing"        # GPT running
    GENERATING_CLIPS = "generating_clips" # ffmpeg cutting
    MERGING          = "merging"          # ffmpeg concat
    COMPLETED        = "completed"
    FAILED           = "failed"


# ── DB Models ─────────────────────────────────────────────────────────────────

class Session(SQLModel, table=True):
    """
    One row per uploaded coaching session.
    All pipeline state is tracked here — the frontend polls this record.
    """
    __tablename__ = "sessions"

    id: str = Field(
        primary_key=True,
        default_factory=lambda: str(uuid4())
    )
    original_filename: str
    stored_filename: str   # e.g. "original.mp4"

    # Processing state
    status: SessionStatus = Field(default=SessionStatus.PENDING)
    progress: int         = Field(default=0)    # 0-100
    progress_message: str = Field(default="Queued for processing")
    error_message: Optional[str] = Field(default=None)

    # Metadata
    duration_seconds: Optional[float] = Field(default=None)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)

    # Results (stored as strings / JSON strings in SQLite)
    transcript_text:  Optional[str] = Field(default=None)
    summary_text:     Optional[str] = Field(default=None)
    highlights_json:  Optional[str] = Field(default=None)  # JSON array
    key_themes_json:  Optional[str] = Field(default=None)  # JSON array
    timestamp_report_json: Optional[str] = Field(default=None) # JSON array
    highlights_count: int           = Field(default=0)

    # ── Convenience helpers ───────────────────────────────────────────────────

    def get_highlights(self) -> List[dict]:
        """Deserialize highlights JSON to a Python list."""
        if not self.highlights_json:
            return []
        return json.loads(self.highlights_json)

    def get_key_themes(self) -> List[str]:
        """Deserialize key themes JSON to a Python list."""
        if not self.key_themes_json:
            return []
        return json.loads(self.key_themes_json)

    def get_timestamp_report(self) -> List[dict]:
        """Deserialize timestamp report JSON to a Python list."""
        if not self.timestamp_report_json:
            return []
        return json.loads(self.timestamp_report_json)


# ── API Response Schemas ──────────────────────────────────────────────────────

class SessionResponse(SQLModel):
    """Full session data returned to the frontend."""
    id:                str
    original_filename: str
    status:            SessionStatus
    progress:          int
    progress_message:  str
    error_message:     Optional[str]
    duration_seconds:  Optional[float]
    created_at:        datetime
    updated_at:        datetime
    transcript_text:   Optional[str]
    summary_text:      Optional[str]
    highlights_json:   Optional[str]
    key_themes_json:   Optional[str]
    timestamp_report_json: Optional[str]
    highlights_count:  int


class UploadResponse(SQLModel):
    """Returned immediately after a successful file upload."""
    session_id: str
    message:    str
    status:     SessionStatus

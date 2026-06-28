"""
Pipeline orchestrator.

This is the "glue" module — it calls each pipeline step in order,
updates DB session state at every stage, and handles failures gracefully.
"""
import json
import logging
import traceback
import time
from datetime import datetime

from sqlmodel import Session as DBSession

from ..database import engine
from ..models import Session, SessionStatus
from ..storage.session_store import SessionStore

# Import the new decoupled modules
from . import audio_extractor, transcriber
from backend.body_language.analyzer import analyzer as bl_analyzer
from backend.conversation_analysis.chunker import chunker
from backend.conversation_analysis.insight_store import InsightStore
from backend.conversation_analysis.chunk_analyzer import chunk_analyzer
from backend.story_engine.engine import story_engine
from backend.highlight_selection.selector import selector as highlight_selector
from backend.subtitle_generation.generator import generator as sub_generator
from backend.clip_generation.clipper import cut_clips
from backend.output_generation.generator import merge_clips

logger = logging.getLogger(__name__)


# ── DB helper ─────────────────────────────────────────────────────────────────

def _update(session_id: str, **kwargs) -> None:
    kwargs["updated_at"] = datetime.utcnow()
    with DBSession(engine) as db:
        session = db.get(Session, session_id)
        if session:
            for k, v in kwargs.items():
                setattr(session, k, v)
            db.commit()


# ── Main runner ───────────────────────────────────────────────────────────────

def run_pipeline(session_id: str) -> None:
    logger.info(f"[{session_id[:8]}] ▶  Pipeline started")
    store = SessionStore(session_id)
    insight_store = InsightStore(store.session_dir)

    try:
        # ── Step 1: Audio extraction ──────────────────────────────────────────
        _update(session_id, status=SessionStatus.PROCESSING, progress=5, progress_message="Extracting audio from video…")
        audio_extractor.extract_audio(store)
        logger.info(f"[{session_id[:8]}] ✓ Audio extracted")

        # ── Step 2: Transcription ─────────────────────────────────────────────
        _update(session_id, status=SessionStatus.TRANSCRIBING, progress=15, progress_message="Transcribing audio…")
        transcript_data = transcriber.transcribe(store)
        duration = transcript_data.get("duration_seconds", 0)

        _update(session_id, progress=40, progress_message="Analyzing body language…", transcript_text=transcript_data["full_text"], duration_seconds=duration)
        
        # ── Step 3: Body Language ─────────────────────────────────────────────
        bl_data = bl_analyzer.analyze(store.video_path, store.session_dir)

        # ── Step 4: Semantic Chunking ─────────────────────────────────────────
        _update(session_id, status=SessionStatus.ANALYZING, progress=50, progress_message="Chunking transcript for deep analysis…")
        chunks = chunker.chunk_session(transcript_data.get("segments", []), bl_data, duration)

        # ── Step 5: Chunk Analysis ────────────────────────────────────────────
        _update(session_id, progress=50, progress_message=f"Analyzing {len(chunks)} transcript chunks…")
        all_insights = []
        for i, chunk_data in enumerate(chunks):
            start_time = time.time()
            pct = 50 + int((i / len(chunks)) * 15) # 50 to 65%
            _update(session_id, progress=pct, progress_message=f"Analyzing chunk {i+1} of {len(chunks)}...")
            
            # Check cache first
            cached = insight_store.load_chunk_insight(i)
            if cached:
                all_insights.append(cached)
                logger.info(f"[{session_id[:8]}] Chunk {i+1} Complete (Cache) in {time.time() - start_time:.2f}s")
            else:
                insight = chunk_analyzer.analyze_chunk(chunk_data)
                insight_store.save_chunk_insight(i, insight)
                all_insights.append(insight)
                logger.info(f"[{session_id[:8]}] Chunk {i+1} Complete in {time.time() - start_time:.2f}s")

        # ── Step 6: Story Engine ──────────────────────────────────────────────
        _update(session_id, progress=65, progress_message="Composing narrative arc and selecting highlights…")
        se_start = time.time()
        try:
            story_output = story_engine.compose_narrative(all_insights)
            logger.info(f"[{session_id[:8]}] Story Engine Complete in {time.time() - se_start:.2f}s")
        except Exception as e:
            logger.error(f"[{session_id[:8]}] Story Engine failed: {e}. Falling back to deterministic highlight selection.")
            fallback_highlights = []
            for chunk_insight in all_insights:
                for ins in chunk_insight.get("insights", []):
                    if isinstance(ins, dict) and "start_seconds" in ins and "end_seconds" in ins:
                        fallback_highlights.append(ins)
            
            fallback_highlights.sort(key=lambda x: float(x.get("impact_score", 0)), reverse=True)
            top_highlights = fallback_highlights[:8]
            top_highlights.sort(key=lambda x: float(x.get("start_seconds", 0)))
            
            story_output = {
                "highlights": top_highlights,
                "session_summary": "Auto-generated highlight reel. Narrative analysis failed due to provider timeout or schema error.",
                "key_themes": ["Fallback Extraction"],
                "narrative_arc": {"Fallback": "Selected highest impact moments deterministically."}
            }

        # ── Step 7: Highlight Selection Update ────────────────────────────────
        _update(session_id, progress=70, progress_message="Finalizing highlight timestamps…")
        final_story_output = highlight_selector.sanitize_story_highlights(story_output, duration)
        
        selected_highlights = final_story_output.get("highlights", [])
        
        _update(session_id,
            progress=73,
            progress_message=f"Composed a {len(selected_highlights)}-clip highlight reel.",
            summary_text=final_story_output.get("session_summary", ""),
            key_themes_json=json.dumps(final_story_output.get("key_themes", [])),
            # The timestamp report is essentially the chronological chunk summaries now, or the narrative arc
            timestamp_report_json=json.dumps(final_story_output.get("narrative_arc", {})),
            highlights_json=json.dumps(selected_highlights),
            highlights_count=len(selected_highlights),
        )

        # ── Step 8: Subtitle Generation ───────────────────────────────────────
        _update(session_id, progress=75, progress_message="Generating subtitles…")
        sub_path = store.session_dir / "subtitles.ass"
        sub_generator.generate_ass(transcript_data["segments"], sub_path)
        
        reel_sub_path = store.session_dir / "reel_subtitles.ass"
        sub_generator.generate_reel_srt(transcript_data["segments"], selected_highlights, reel_sub_path)

        # ── Step 9: Cut clips ─────────────────────────────────────────────────
        _update(session_id, status=SessionStatus.GENERATING_CLIPS, progress=80, progress_message="Cutting highlight clips from video…")
        clip_paths = cut_clips(store, selected_highlights)
        logger.info(f"[{session_id[:8]}] ✓ Clips cut: {len(clip_paths)}")

        # ── Step 10: Merge reel ───────────────────────────────────────────────
        _update(session_id, status=SessionStatus.MERGING, progress=90, progress_message="Merging clips into highlight reel…")
        reel_path = merge_clips(store, clip_paths, reel_sub_path)
        logger.info(f"[{session_id[:8]}] ✓ Highlight reel: {reel_path.name}")

        # ── Done ──────────────────────────────────────────────────────────────
        _update(session_id, status=SessionStatus.COMPLETED, progress=100, progress_message="✓ Processing complete! Your highlight reel is ready.")
        logger.info(f"[{session_id[:8]}] ■  Pipeline complete")

    except Exception as exc:
        error_msg = f"{type(exc).__name__}: {exc}"
        logger.error(f"[{session_id[:8]}] ✗  Pipeline failed: {error_msg}\n" + traceback.format_exc())
        _update(session_id, status=SessionStatus.FAILED, progress=0, progress_message="Processing failed — see error details", error_message=error_msg)

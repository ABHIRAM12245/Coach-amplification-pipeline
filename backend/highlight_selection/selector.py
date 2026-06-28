import logging
from typing import Dict, Any

from backend.config import MAX_HIGHLIGHTS, MIN_HIGHLIGHT_DURATION, MAX_HIGHLIGHT_DURATION, REEL_MAX_SECONDS

logger = logging.getLogger(__name__)

class HighlightSelector:
    """
    Sanitizes the highlights selected by the Story Engine to ensure they conform
    to duration boundaries and don't exceed video limits.
    """
    def sanitize_story_highlights(self, story_output: Dict[str, Any], duration: float) -> Dict[str, Any]:
        logger.info("Sanitizing highlights from Story Engine...")
        
        raw_highlights = story_output.get("selected_highlights", [])
        if not raw_highlights:
            logger.warning("No highlights found from Story Engine. Falling back.")
            raw_highlights = self._fallback_highlights(duration)
            
        clean = []
        for h in raw_highlights:
            # Map 'original_start' to 'start_seconds' for the clipper
            start_val = h.get("original_start", h.get("start_seconds", h.get("start_time", h.get("start", 0))))
            end_val = h.get("original_end", h.get("end_seconds", h.get("end_time", h.get("end", float(start_val) + MIN_HIGHLIGHT_DURATION))))
            
            start = max(0.0, float(start_val))
            end = min(float(end_val), duration)
            
            if (end - start) < MIN_HIGHLIGHT_DURATION:
                end = min(start + MIN_HIGHLIGHT_DURATION, duration)
            if (end - start) > MAX_HIGHLIGHT_DURATION:
                end = start + MAX_HIGHLIGHT_DURATION
                
            clean.append({
                "title": h.get("title", "Highlight"),
                "start_seconds": round(start, 1),
                "end_seconds": round(end, 1),
                "impact_score": h.get("impact_score", 5),
                "clip_explanation": h.get("clip_explanation", "")
            })
            
        story_output["highlights"] = clean
        return story_output

    def _fallback_highlights(self, duration: float) -> list:
        anchors = [duration * 0.25, duration * 0.5, duration * 0.75]
        target_count = max(1, min(3, MAX_HIGHLIGHTS))
        clip_duration = min(MAX_HIGHLIGHT_DURATION, max(MIN_HIGHLIGHT_DURATION, REEL_MAX_SECONDS / target_count))
        highlights = []

        for anchor in anchors:
            start = max(0.0, anchor - (clip_duration * 0.25))
            end = min(duration, start + clip_duration)
            highlights.append({
                "title": f"Conversation Moment {len(highlights) + 1}",
                "start_seconds": round(start, 1),
                "end_seconds": round(end, 1),
                "impact_score": 5,
                "clip_explanation": "Selected by fallback logic."
            })
            if len(highlights) >= target_count:
                break
        return highlights

selector = HighlightSelector()

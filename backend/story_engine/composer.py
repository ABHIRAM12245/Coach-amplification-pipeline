import json
import logging
from typing import Any, Dict, List, Optional

from backend.config import REEL_MAX_SECONDS, REEL_MIN_SECONDS
from backend.llm_provider.prompts import load_prompt
from backend.llm_provider.provider import provider

logger = logging.getLogger(__name__)


NARRATIVE_ORDER = {
    "problem": 1,
    "exploration": 2,
    "coach intervention": 3,
    "intervention": 3,
    "powerful question": 3,
    "reframe": 3,
    "breakthrough": 4,
    "insight": 4,
    "realization": 4,
    "resolution": 5,
    "commitment": 5,
}


class StoryComposer:
    """
    Turns ranked highlight candidates into an intentional reel plan.

    The selector finds valuable moments. This module decides which moments belong
    together, removes redundancy, orders them as a coaching transformation, and
    keeps the reel inside product duration constraints.
    """

    def __init__(self) -> None:
        self.system_prompt = load_prompt("coaching_reasoning.txt")
        self.story_prompt_template = load_prompt("story_composition.txt")
        self.insight_story_prompt_template = load_prompt("story_from_insights.txt")

    def compose_from_insights(
        self,
        session_duration: float,
        summary_analysis: Dict[str, Any],
        chunk_insights: List[Dict[str, Any]],
    ) -> Dict[str, Any]:
        candidates = self._candidates_from_insights(chunk_insights, session_duration)
        if not candidates:
            return self._empty_plan()

        llm_plan = self._compose_insight_story(session_duration, summary_analysis, chunk_insights, candidates)
        if llm_plan:
            return llm_plan

        logger.warning("Story Engine falling back to structured insight composition.")
        return self._fallback_compose(candidates)

    def compose(
        self,
        session_duration: float,
        conversation_analysis: Dict[str, Any],
        highlight_candidates: List[Dict[str, Any]],
    ) -> Dict[str, Any]:
        candidates = self._normalize_candidates(highlight_candidates, session_duration)
        if not candidates:
            return self._empty_plan()

        llm_plan = self._compose_with_llm(session_duration, conversation_analysis, candidates)
        if llm_plan:
            return llm_plan

        logger.warning("Story Engine falling back to deterministic composition.")
        return self._fallback_compose(candidates)

    def _compose_with_llm(
        self,
        session_duration: float,
        conversation_analysis: Dict[str, Any],
        candidates: List[Dict[str, Any]],
    ) -> Optional[Dict[str, Any]]:
        prompt = self.story_prompt_template.format(
            duration=f"{session_duration:.1f}s",
            reel_min=REEL_MIN_SECONDS,
            reel_max=REEL_MAX_SECONDS,
            summary=conversation_analysis.get("summary", ""),
            key_themes=json.dumps(conversation_analysis.get("key_themes", []), ensure_ascii=True),
            timestamp_report=json.dumps(conversation_analysis.get("timestamp_report", []), ensure_ascii=True),
            highlight_candidates=json.dumps(candidates, ensure_ascii=True),
        )
        result = provider.generate_json(self.system_prompt, prompt, max_tokens=4500, temperature=0.2)
        if not result:
            return None

        clips = self._resolve_selected_clips(result.get("selected_clips", []), candidates)
        clips = self._dedupe_and_bound_duration(clips)
        if not clips:
            return None

        return {
            "reel_title": result.get("reel_title", "Coaching Transformation Highlights"),
            "reel_summary": result.get("reel_summary", ""),
            "composition_strategy": result.get("composition_strategy", ""),
            "selected_clips": self._finalize_sequence(clips),
        }

    def _compose_insight_story(
        self,
        session_duration: float,
        summary_analysis: Dict[str, Any],
        chunk_insights: List[Dict[str, Any]],
        candidates: List[Dict[str, Any]],
    ) -> Optional[Dict[str, Any]]:
        prompt = self.insight_story_prompt_template.format(
            duration=f"{session_duration:.1f}s",
            reel_min=REEL_MIN_SECONDS,
            reel_max=REEL_MAX_SECONDS,
            summary=json.dumps(summary_analysis, ensure_ascii=False),
            insight_store=json.dumps(self._compact_story_insights(chunk_insights), ensure_ascii=False),
            clip_candidates=json.dumps(candidates, ensure_ascii=False),
        )
        result = provider.generate_json(
            self.system_prompt,
            prompt,
            max_tokens=4500,
            temperature=0.2,
            schema={"selected_clips": list},
        )
        if not result:
            return None

        clips = self._resolve_selected_clips(result.get("selected_clips", []), candidates)
        clips = self._dedupe_and_bound_duration(clips)
        if not clips:
            return None

        return {
            "reel_title": result.get("reel_title", "Coaching Transformation Highlights"),
            "reel_summary": result.get("reel_summary", ""),
            "composition_strategy": result.get("composition_strategy", ""),
            "selected_clips": self._finalize_sequence(clips),
        }

    def _fallback_compose(self, candidates: List[Dict[str, Any]]) -> Dict[str, Any]:
        sorted_candidates = sorted(
            candidates,
            key=lambda h: (
                self._role_rank(h.get("moment_type", "")),
                -float(h.get("impact_score", 0) or 0),
                float(h.get("start_seconds", 0) or 0),
            ),
        )
        clips = self._dedupe_and_bound_duration(sorted_candidates)
        return {
            "reel_title": "Coaching Transformation Highlights",
            "reel_summary": "A concise reel composed from the strongest coaching moments in the session.",
            "composition_strategy": "Ordered selected moments into a simple transformation arc.",
            "selected_clips": self._finalize_sequence(clips),
        }

    def _normalize_candidates(self, candidates: List[Dict[str, Any]], duration: float) -> List[Dict[str, Any]]:
        clean: List[Dict[str, Any]] = []
        for index, candidate in enumerate(candidates, start=1):
            try:
                start = max(0.0, float(candidate.get("start_seconds", 0)))
                end = min(float(candidate.get("end_seconds", start)), duration)
            except (TypeError, ValueError):
                continue

            if end <= start:
                continue

            item = dict(candidate)
            item["source_index"] = index
            item["start_seconds"] = round(start, 1)
            item["end_seconds"] = round(end, 1)
            item["duration_seconds"] = round(end - start, 1)
            item.setdefault("clip_explanation", item.get("reason", ""))
            clean.append(item)
        return clean

    def _candidates_from_insights(self, chunk_insights: List[Dict[str, Any]], duration: float) -> List[Dict[str, Any]]:
        candidates: List[Dict[str, Any]] = []
        for chunk in chunk_insights:
            for insight in chunk.get("insights", []):
                try:
                    start = max(0.0, float(insight.get("start_seconds", chunk.get("start_time", 0))))
                    end = min(float(insight.get("end_seconds", chunk.get("end_time", start))), duration)
                except (TypeError, ValueError):
                    continue

                if end <= start:
                    end = min(duration, start + 45)
                if end <= start:
                    continue

                source_index = len(candidates) + 1
                candidates.append({
                    "source_index": source_index,
                    "chunk_id": chunk.get("chunk_id"),
                    "title": insight.get("title") or f"Insight {source_index}",
                    "start_seconds": round(start, 1),
                    "end_seconds": round(end, 1),
                    "duration_seconds": round(end - start, 1),
                    "moment_type": insight.get("type", "Insight"),
                    "narrative_role": insight.get("narrative_role", "Exploration"),
                    "clip_explanation": insight.get("clip_explanation") or insight.get("evidence", ""),
                    "impact_score": int(float(insight.get("importance_score", 5) or 5)),
                    "confidence_score": float(insight.get("confidence_score", 0.5) or 0.5),
                    "evidence": insight.get("evidence", ""),
                })

        candidates.sort(
            key=lambda item: (
                self._role_rank(item.get("narrative_role", "")),
                -float(item.get("impact_score", 0)),
                -float(item.get("confidence_score", 0)),
                float(item.get("start_seconds", 0)),
            )
        )
        for index, candidate in enumerate(candidates, start=1):
            candidate["source_index"] = index
        return candidates

    def _compact_story_insights(self, chunk_insights: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        compact = []
        for chunk in chunk_insights:
            compact.append({
                "chunk_id": chunk.get("chunk_id"),
                "start_time": chunk.get("start_time"),
                "end_time": chunk.get("end_time"),
                "conversation_stage": chunk.get("conversation_stage"),
                "chunk_summary": chunk.get("chunk_summary"),
                "insights": chunk.get("insights", []),
            })
        return compact

    def _resolve_selected_clips(self, selected: List[Dict[str, Any]], candidates: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        by_index = {int(c["source_index"]): c for c in candidates}
        resolved: List[Dict[str, Any]] = []

        for item in selected:
            source = None
            try:
                source = by_index.get(int(item.get("source_index")))
            except (TypeError, ValueError):
                source = None

            if source is None:
                source = self._match_by_time(item, candidates)
            if source is None:
                continue

            clip = dict(source)
            for key in ("title", "moment_type", "clip_explanation", "narrative_role", "transition_note"):
                if item.get(key):
                    clip[key] = item[key]
            resolved.append(clip)

        return resolved

    def _match_by_time(self, item: Dict[str, Any], candidates: List[Dict[str, Any]]) -> Optional[Dict[str, Any]]:
        try:
            start = float(item.get("start_seconds"))
            end = float(item.get("end_seconds"))
        except (TypeError, ValueError):
            return None

        for candidate in candidates:
            if abs(candidate["start_seconds"] - start) <= 1.0 and abs(candidate["end_seconds"] - end) <= 1.0:
                return candidate
        return None

    def _dedupe_and_bound_duration(self, clips: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        ordered: List[Dict[str, Any]] = []
        total = 0.0

        for clip in clips:
            if self._overlaps_existing(clip, ordered):
                continue

            duration = float(clip["end_seconds"]) - float(clip["start_seconds"])
            if total >= REEL_MIN_SECONDS and total + duration > REEL_MAX_SECONDS:
                continue
            if total + duration > REEL_MAX_SECONDS:
                remaining = REEL_MAX_SECONDS - total
                if remaining < 10:
                    continue
                clip = dict(clip)
                clip["end_seconds"] = round(float(clip["start_seconds"]) + remaining, 1)
                clip["duration_seconds"] = round(remaining, 1)
                duration = remaining

            ordered.append(clip)
            total += duration
            if total >= REEL_MAX_SECONDS:
                break

        return ordered

    def _overlaps_existing(self, clip: Dict[str, Any], selected: List[Dict[str, Any]]) -> bool:
        start = float(clip["start_seconds"])
        end = float(clip["end_seconds"])
        for existing in selected:
            existing_start = float(existing["start_seconds"])
            existing_end = float(existing["end_seconds"])
            if start < existing_end and end > existing_start:
                return True
        return False

    def _finalize_sequence(self, clips: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        final = []
        for index, clip in enumerate(clips, start=1):
            item = dict(clip)
            role = item.get("narrative_role") or self._infer_role(item)
            item["sequence_index"] = index
            item["narrative_role"] = role
            item.setdefault("transition_note", self._default_transition(role, index))
            item["duration_seconds"] = round(float(item["end_seconds"]) - float(item["start_seconds"]), 1)
            final.append(item)
        return final

    def _infer_role(self, clip: Dict[str, Any]) -> str:
        moment_type = str(clip.get("moment_type", "")).lower()
        if "break" in moment_type or "realization" in moment_type:
            return "Breakthrough"
        if "question" in moment_type or "reframe" in moment_type or "intervention" in moment_type:
            return "Coach Intervention"
        if "resolution" in moment_type or "commit" in moment_type:
            return "Resolution"
        if "problem" in moment_type:
            return "Problem"
        return "Exploration"

    def _default_transition(self, role: str, index: int) -> str:
        if index == 1:
            return f"Opens the reel with the {role.lower()}."
        return f"Moves the story into {role.lower()}."

    def _role_rank(self, value: str) -> int:
        text = value.lower()
        for key, rank in NARRATIVE_ORDER.items():
            if key in text:
                return rank
        return 99

    def _empty_plan(self) -> Dict[str, Any]:
        return {
            "reel_title": "Coaching Transformation Highlights",
            "reel_summary": "",
            "composition_strategy": "No highlight candidates were available.",
            "selected_clips": [],
        }


composer = StoryComposer()

import logging
from typing import Dict, List, Any

from backend.llm_provider.provider import provider
from backend.llm_provider.prompts import load_prompt
from backend.config import MAX_HIGHLIGHTS

logger = logging.getLogger(__name__)

class StoryEngine:
    """
    The Story Engine consumes all structured insights from the chunk analysis phase
    and weaves them into a cohesive narrative arc, selecting the best moments for the reel.
    """
    def __init__(self):
        self.system_prompt = load_prompt("story_engine.txt").replace("{MAX_HIGHLIGHTS}", str(MAX_HIGHLIGHTS))

    def compose_narrative(self, all_insights: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Takes all chunk insights and generates the final narrative and highlight selection.
        """
        # Flatten all insights from all chunks into a chronological list
        flat_insights = []
        for chunk in all_insights:
            for insight in chunk.get("insights", []):
                # Ensure we have start/end seconds keys regardless of LLM hallucinations
                start = insight.get("start_seconds", insight.get("start_time", insight.get("start", 0)))
                end = insight.get("end_seconds", insight.get("end_time", insight.get("end", 0)))
                
                flat_insights.append({
                    "start": float(start),
                    "end": float(end),
                    "type": insight.get("type", "unknown"),
                    "description": insight.get("description", insight.get("text", "")),
                    "score": insight.get("impact_score", insight.get("score", 5))
                })
                
        # Sort chronologically just in case
        flat_insights.sort(key=lambda x: x["start"])
        
        # Format the insights for the LLM
        insights_text = "Chronological Session Insights:\n\n"
        for i, ins in enumerate(flat_insights):
            insights_text += f"Insight {i+1} [{ins['start']}s - {ins['end']}s] (Type: {ins['type']}, Score: {ins['score']}):\n"
            insights_text += f"{ins['description']}\n\n"
            
        user_prompt = f"Please analyze these insights and build the narrative arc and highlight reel:\n\n{insights_text}"
        
        schema = {
            "narrative_arc": dict,
            "selected_highlights": list,
            "session_summary": str,
            "key_themes": list
        }
        
        logger.info(f"Story Engine is processing {len(flat_insights)} insights...")
        
        result = provider.generate_json(
            system_prompt=self.system_prompt,
            user_prompt=user_prompt,
            schema=schema
        )
        
        if result:
            return result
            
        logger.error("Story Engine failed to generate narrative. Falling back to deterministic selection.")
        return self._deterministic_fallback(flat_insights)
        
    def _deterministic_fallback(self, flat_insights: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Graceful degradation: If the Story Engine LLM completely fails, we fall back to a deterministic 
        approach that simply selects the highest scoring insights.
        """
        # Sort by score descending
        sorted_by_score = sorted(flat_insights, key=lambda x: x["score"], reverse=True)
        top_insights = sorted_by_score[:MAX_HIGHLIGHTS]
        
        # Sort back chronologically for the reel
        top_insights.sort(key=lambda x: x["start"])
        
        selected = []
        for ins in top_insights:
            selected.append({
                "original_start": ins["start"],
                "original_end": ins["end"],
                "title": f"Key Moment ({ins['type']})",
                "impact_score": ins["score"],
                "clip_explanation": ins["description"]
            })
            
        return {
            "narrative_arc": {
                "problem": "Fallback mode: Narrative generation failed.",
                "exploration": "...",
                "intervention": "...",
                "breakthrough": "...",
                "resolution": "..."
            },
            "selected_highlights": selected,
            "session_summary": "Session processed using deterministic fallback due to an AI generation failure.",
            "key_themes": ["Fallback"]
        }

story_engine = StoryEngine()

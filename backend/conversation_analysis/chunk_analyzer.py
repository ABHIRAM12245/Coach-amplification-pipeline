import logging
from typing import Dict, Any

from backend.llm_provider.provider import provider
from backend.llm_provider.prompts import load_prompt

logger = logging.getLogger(__name__)

class ChunkAnalyzer:
    """
    Analyzes a single time-window chunk of a coaching session to extract
    structured insights (breakthroughs, reframes, etc.).
    """
    def __init__(self):
        self.system_prompt = load_prompt("chunk_analysis.txt")

    def analyze_chunk(self, chunk_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Runs the LLM on a specific chunk to extract insights.
        """
        # Format the chunk content
        transcript_text = "\n".join(
            f"[{s['start']:.1f} - {s['end']:.1f}] {s['text']}"
            for s in chunk_data.get("segments", [])
        )
        
        bl_text = ""
        bl_data = chunk_data.get("body_language", [])
        if bl_data:
            bl_text = "\nBody Language Observations:\n" + "\n".join(
                f"- At {b['timestamp']:.1f}s: {b['description']}" for b in bl_data
            )
            
        user_prompt = f"Transcript Chunk:\n{transcript_text}\n{bl_text}"
        
        # Schema definition for JSON robust parsing fallback
        schema = {
            "insights": list,
            "chunk_summary": str
        }
        
        logger.info(f"Analyzing chunk ({chunk_data.get('start_time')}s - {chunk_data.get('end_time')}s)...")
        
        result = provider.generate_json(
            system_prompt=self.system_prompt,
            user_prompt=user_prompt,
            schema=schema
        )
        
        if result:
            return result
            
        # Fallback if all retries fail
        logger.warning("Chunk analysis failed entirely. Returning empty insight structure.")
        return {
            "insights": [],
            "chunk_summary": "Failed to analyze this segment due to provider errors."
        }

chunk_analyzer = ChunkAnalyzer()

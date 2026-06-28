import logging
from typing import Dict, Any, List

from backend.llm_provider.provider import provider
from backend.llm_provider.prompts import load_prompt

logger = logging.getLogger(__name__)

class ConversationAnalyzer:
    def __init__(self):
        self.system_prompt = load_prompt("coaching_reasoning.txt")
        self.summary_prompt_template = load_prompt("summary_generation.txt")

    def analyze(self, transcript_data: Dict[str, Any], body_language_data: List[Dict[str, Any]]) -> Dict[str, Any]:
        duration = transcript_data.get("duration_seconds", 0)
        segments = transcript_data.get("segments", [])
        
        # Build combined transcript block
        transcript_block = self._build_transcript_block(segments, body_language_data)
        
        logger.info("Generating Session Summary and Timestamp Report...")
        summary_result = self._generate_summary(duration, transcript_block)
        
        return {
            "summary": summary_result.get("summary", "Summary unavailable."),
            "key_themes": summary_result.get("key_themes", []),
            "timestamp_report": summary_result.get("timestamp_report", []),
            "transcript_block": transcript_block # Passed to highlight selector
        }

    def _build_transcript_block(self, segments: List[Dict], bl_data: List[Dict]) -> str:
        # Simplify for MVP: interleave BL data into the transcript roughly by time
        lines = []
        bl_idx = 0
        
        for seg in segments:
            start = seg['start']
            
            # Check if there's a body language event around this time
            while bl_idx < len(bl_data) and bl_data[bl_idx]["timestamp"] <= start:
                lines.append(f"[BODY LANGUAGE] {bl_data[bl_idx]['description']}")
                bl_idx += 1
                
            start_str = self._fmt_time(start)
            lines.append(f"[{start:.1f}s | {start_str}] {seg['text']}")
            
        return "\n".join(lines)

    def _generate_summary(self, duration: float, transcript_block: str) -> Dict[str, Any]:
        prompt = self.summary_prompt_template.format(
            duration=f"{duration:.1f}s",
            transcript_block=self._truncate_for_llm(transcript_block)
        )
        return provider.generate_json(self.system_prompt, prompt, max_tokens=2000) or {}

    def _truncate_for_llm(self, text: str, max_chars: int = 25000) -> str:
        # Simple truncation for MVP context limits
        if len(text) > max_chars:
            logger.warning(f"Truncating transcript from {len(text)} to {max_chars} chars.")
            return text[:max_chars] + "\n...[TRUNCATED]"
        return text

    def _fmt_time(self, seconds: float) -> str:
        s = int(seconds)
        h, rest = divmod(s, 3600)
        m, s = divmod(rest, 60)
        return f"{h:02d}:{m:02d}:{s:02d}"

analyzer = ConversationAnalyzer()

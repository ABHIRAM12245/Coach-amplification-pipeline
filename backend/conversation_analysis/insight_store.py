import json
import logging
from pathlib import Path
from typing import Dict, List, Any, Optional

logger = logging.getLogger(__name__)

class InsightStore:
    """
    Local caching for chunk insights. Prevents redundant LLM calls if the pipeline is restarted
    or if error recovery requires falling back to cached reasoning.
    """
    def __init__(self, session_dir: Path):
        self.insights_dir = session_dir / "insights"
        self.insights_dir.mkdir(parents=True, exist_ok=True)

    def save_chunk_insight(self, chunk_index: int, insight_data: Dict[str, Any]):
        # Hardening: Do not cache failed insights
        if not insight_data.get("insights") and "Failed to analyze" in insight_data.get("chunk_summary", ""):
            logger.warning(f"Refusing to cache failed insight data for chunk {chunk_index}")
            return
            
        path = self.insights_dir / f"chunk_{chunk_index}.json"
        with open(path, "w", encoding="utf-8") as f:
            json.dump(insight_data, f, ensure_ascii=False, indent=2)

    def load_chunk_insight(self, chunk_index: int) -> Optional[Dict[str, Any]]:
        path = self.insights_dir / f"chunk_{chunk_index}.json"
        if path.exists():
            try:
                with open(path, "r", encoding="utf-8") as f:
                    return json.load(f)
            except Exception as e:
                logger.error(f"Failed to load insight for chunk {chunk_index}: {e}")
        return None

    def get_all_insights(self) -> List[Dict[str, Any]]:
        """Returns all cached insights ordered by chunk index."""
        insights = []
        # Sort by numerical chunk index, not string sorting (chunk_2 before chunk_10)
        def _get_idx(p: Path) -> int:
            try:
                return int(p.stem.split("_")[1])
            except:
                return -1
                
        paths = sorted(self.insights_dir.glob("chunk_*.json"), key=_get_idx)
        
        for path in paths:
            try:
                with open(path, "r", encoding="utf-8") as f:
                    insights.append(json.load(f))
            except Exception as e:
                logger.error(f"Failed to load {path.name}: {e}")
        return insights

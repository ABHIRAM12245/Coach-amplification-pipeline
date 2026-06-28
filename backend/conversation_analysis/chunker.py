import logging
from typing import Dict, List, Any

logger = logging.getLogger(__name__)

class SemanticChunker:
    """
    Splits transcript segments and body language events into overlapping time windows.
    Recommended: 5-minute chunks with 1-minute overlap to preserve context across boundaries.
    """
    def __init__(self, chunk_duration_sec: int = 300, overlap_sec: int = 60):
        self.chunk_duration = chunk_duration_sec
        self.overlap = overlap_sec

    def chunk_session(
        self, 
        segments: List[Dict[str, Any]], 
        bl_data: List[Dict[str, Any]],
        total_duration: float
    ) -> List[Dict[str, Any]]:
        chunks = []
        start_time = 0.0
        
        while start_time < total_duration:
            end_time = min(start_time + self.chunk_duration, total_duration)
            
            # Filter segments - include if any part of the segment falls in the window
            chunk_segs = [s for s in segments if s["start"] < end_time and s["end"] > start_time]
            
            # Filter body language
            chunk_bl = [b for b in bl_data if start_time <= b["timestamp"] <= end_time]
            
            if chunk_segs or chunk_bl:
                chunks.append({
                    "start_time": start_time,
                    "end_time": end_time,
                    "segments": chunk_segs,
                    "body_language": chunk_bl
                })
                
            start_time += (self.chunk_duration - self.overlap)
            
            # Break if we've processed everything
            if end_time >= total_duration:
                break
                
        logger.info(f"Chunked session into {len(chunks)} overlapping windows.")
        return chunks

chunker = SemanticChunker()

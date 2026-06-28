import logging
from pathlib import Path
from typing import Dict, List, Any

logger = logging.getLogger(__name__)

ASS_HEADER = """[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
WrapStyle: 1

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Default,Arial,80,&H0000FFFF,&H000000FF,&H00000000,&H80000000,-1,0,0,0,100,100,0,0,4,0,0,2,40,40,240,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""

class SubtitleGenerator:
    def generate_ass(self, segments: List[Dict[str, Any]], output_path: Path) -> Path:
        """Generates an ASS file from transcript segments, formatted for TikTok."""
        logger.info(f"Generating ASS subtitles at {output_path}")
        
        # 1. Chunk all segments into small fast-paced bites (max 4 words)
        chunks = []
        for seg in segments:
            words = seg.get("words", [])
            if words:
                # Use precise word timestamps
                for i in range(0, len(words), 4):
                    chunk_words = words[i:i+4]
                    chunks.append({
                        "start": chunk_words[0]["start"],
                        "end": chunk_words[-1]["end"],
                        "text": " ".join([w["word"] for w in chunk_words])
                    })
            else:
                # Fallback: mathematically slice by word count
                text_split = seg["text"].split()
                if not text_split:
                    continue
                duration = seg["end"] - seg["start"]
                for i in range(0, len(text_split), 4):
                    chunk_text = text_split[i:i+4]
                    ratio_start = i / len(text_split)
                    ratio_end = min(1.0, (i + 4) / len(text_split))
                    chunks.append({
                        "start": seg["start"] + (duration * ratio_start),
                        "end": seg["start"] + (duration * ratio_end),
                        "text": " ".join(chunk_text)
                    })

        # 2. Format lines
        lines = [ASS_HEADER]
        for chunk in chunks:
            start = self._format_ass_time(chunk["start"])
            end = self._format_ass_time(chunk["end"])
            text = chunk["text"].strip()
            # Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
            lines.append(f"Dialogue: 0,{start},{end},Default,,0,0,0,,{text}")
            
        with open(output_path, "w", encoding="utf-8") as f:
            f.write("\n".join(lines))
            
        return output_path

    def generate_reel_srt(self, segments: List[Dict[str, Any]], highlights: List[Dict[str, Any]], output_path: Path) -> Path:
        # Note: Keeping the function name for compatibility, but generating an ASS instead.
        # Actually it's cleaner to change the path suffix.
        if output_path.suffix == ".srt":
            output_path = output_path.with_suffix(".ass")
            
        logger.info(f"Generating Reel ASS at {output_path}")
        
        reel_segments = []
        current_reel_time = 0.0
        
        for h in highlights:
            h_start = float(h.get("start_seconds", 0))
            h_end = float(h.get("end_seconds", 0))
            duration = h_end - h_start
            
            if duration <= 0:
                continue
                
            for seg in segments:
                # Check if segment overlaps with highlight
                if seg["start"] < h_end and seg["end"] > h_start:
                    s_start = max(h_start, seg["start"])
                    s_end = min(h_end, seg["end"])
                    
                    if s_end > s_start:
                        # Map to reel timeline
                        reel_s_start = current_reel_time + (s_start - h_start)
                        reel_s_end = current_reel_time + (s_end - h_start)
                        
                        # We also need to map words into the new timeline
                        mapped_words = []
                        if seg.get("words"):
                            for w in seg["words"]:
                                if w["start"] < h_end and w["end"] > h_start:
                                    w_s_start = max(h_start, w["start"])
                                    w_s_end = min(h_end, w["end"])
                                    if w_s_end > w_s_start:
                                        mapped_words.append({
                                            "start": current_reel_time + (w_s_start - h_start),
                                            "end": current_reel_time + (w_s_end - h_start),
                                            "word": w["word"]
                                        })

                        reel_segments.append({
                            "start": reel_s_start,
                            "end": reel_s_end,
                            "text": seg["text"],
                            "words": mapped_words
                        })
            
            current_reel_time += duration
            
        return self.generate_ass(reel_segments, output_path)

    def _format_ass_time(self, seconds: float) -> str:
        # ASS Format: H:MM:SS.cs (centiseconds)
        h = int(seconds // 3600)
        m = int((seconds % 3600) // 60)
        s = int(seconds % 60)
        cs = int((seconds - int(seconds)) * 100)
        return f"{h}:{m:02d}:{s:02d}.{cs:02d}"

generator = SubtitleGenerator()

import logging
import base64
from pathlib import Path
from typing import List, Dict, Any
import subprocess

from backend.config import BODY_LANGUAGE_ENABLED, VISION_MODEL
from backend.llm_provider.provider import provider

logger = logging.getLogger(__name__)

class BodyLanguageAnalyzer:
    def __init__(self, interval_seconds: int = 30):
        self.interval_seconds = interval_seconds

    def analyze(self, video_path: Path, session_dir: Path) -> List[Dict[str, Any]]:
        if not BODY_LANGUAGE_ENABLED:
            logger.info("Body language analysis disabled. Continuing with transcript-only reasoning.")
            return []

        if not VISION_MODEL:
            logger.warning("BODY_LANGUAGE_ENABLED=true but VISION_MODEL is not set. Skipping body language analysis.")
            return []

        if not provider.client:
            logger.warning("No AI client configured. Skipping body language analysis.")
            return []

        frames_dir = session_dir / "frames"
        frames_dir.mkdir(parents=True, exist_ok=True)
        
        logger.info(f"Extracting frames from {video_path} every {self.interval_seconds}s...")
        frames = self._extract_frames(video_path, frames_dir)
        
        if not frames:
            logger.warning("No frames extracted. Skipping body language analysis.")
            return []

        logger.info(f"Extracted {len(frames)} frames. Sending sampled frames to vision model {VISION_MODEL}...")
        return self._analyze_frames_with_llm(frames)

    def _extract_frames(self, video_path: Path, output_dir: Path) -> List[Path]:
        pattern = str(output_dir / "frame_%04d.jpg")
        cmd = [
            "ffmpeg", "-y", "-i", str(video_path),
            "-vf", f"fps=1/{self.interval_seconds}",
            "-q:v", "2", # high quality jpeg
            pattern
        ]
        try:
            subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            return sorted(output_dir.glob("frame_*.jpg"))
        except subprocess.CalledProcessError as e:
            logger.error(f"Failed to extract frames: {e}")
            return []

    def _analyze_frames_with_llm(self, frames: List[Path]) -> List[Dict[str, Any]]:
        # For MVP, we will only take a subset to avoid massive API bills if the video is long
        # Let's take max 10 frames evenly spaced
        step = 1
        if len(frames) > 10:
            step = len(frames) // 10
            frames = frames[::step][:10]

        results = []
        for i, frame in enumerate(frames):
            frame_number = self._frame_number(frame)
            timestamp = (
                (frame_number - 1) * self.interval_seconds
                if frame_number is not None
                else i * self.interval_seconds * step
            )
            
            with open(frame, "rb") as image_file:
                base64_image = base64.b64encode(image_file.read()).decode('utf-8')
            
            try:
                desc = provider.generate_vision_text(
                    prompt="Describe the body language and engagement level of the people in this coaching session frame in one short sentence. Focus on eye contact, posture, and facial expressions.",
                    image_data_url=f"data:image/jpeg;base64,{base64_image}",
                    model=VISION_MODEL,
                    max_tokens=50,
                    temperature=0.2,
                )
                if not desc:
                    logger.warning("Vision analysis returned no text. Skipping remaining body language analysis.")
                    return []
                results.append({"timestamp": timestamp, "description": desc.strip()})
            except Exception as e:
                if self._is_unsupported_vision_error(e):
                    logger.warning(
                        "Vision model does not support image input through the configured provider. "
                        "Skipping body language analysis and continuing transcript-only."
                    )
                    return []
                logger.warning(f"Vision API failed for frame {frame}: {e}")
                
        return results

    def _frame_number(self, frame: Path) -> int | None:
        try:
            return int(frame.stem.rsplit("_", 1)[1])
        except (IndexError, ValueError):
            return None

    def _is_unsupported_vision_error(self, error: Exception) -> bool:
        message = str(error).lower()
        return (
            "support image input" in message
            or "unsupported image" in message
            or "invalid content type" in message
        )

analyzer = BodyLanguageAnalyzer()

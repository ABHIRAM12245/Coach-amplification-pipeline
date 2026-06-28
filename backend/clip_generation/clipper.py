"""
Clip cutting step.

Uses FFmpeg to cut highlight segments from the original video.
Each highlight becomes one clip file in storage/sessions/{id}/clips/.

Design notes:
- We re-encode clips to H.264 + AAC for maximum compatibility.
- We use -ss before -i (input seek) which is fast for large files.
- Failed clips are skipped (logged) rather than aborting the whole pipeline.
"""
import logging
import subprocess
from pathlib import Path
from typing import Dict, List

from ..config import VERTICAL_OUTPUT
from ..storage.session_store import SessionStore

logger = logging.getLogger(__name__)


def cut_clips(store: SessionStore, highlights: List[Dict]) -> List[Path]:
    """
    Cut one video clip per highlight segment.

    Args:
        store:      Session storage manager (knows all paths)
        highlights: List of dicts with start_seconds, end_seconds

    Returns:
        List of paths to successfully cut clips (may be shorter than highlights
        if some clips failed — the merger handles whatever it receives).

    Raises:
        FileNotFoundError: original video is missing
        RuntimeError:      no clips were successfully extracted
    """
    video_path = store.video_path

    if not video_path.exists():
        raise FileNotFoundError(f"Original video not found: {video_path}")

    if not highlights:
        raise ValueError("Highlights list is empty — nothing to cut")

    clip_paths: List[Path] = []

    for i, h in enumerate(highlights, start=1):
        start    = float(h.get("start_seconds", 0))
        end      = float(h.get("end_seconds",   0))
        duration = end - start

        if duration <= 0:
            logger.warning(f"Clip {i}: invalid duration ({duration:.1f}s) — skipping")
            continue

        clip_path = store.clips_dir / f"clip_{i:02d}.mp4"

        logger.info(f"Cutting clip {i}/{len(highlights)}: {start:.1f}s → {end:.1f}s ({duration:.1f}s)")

        # -ss before -i = fast input seek (keyframe-accurate for our purposes)
        cmd = [
            "ffmpeg",
            "-y",
            "-ss",     str(start),
            "-i",      str(video_path),
            "-t",      str(duration),
        ]

        if VERTICAL_OUTPUT:
            # Create a 1080x1920 blurred background, scale the foreground to 1080 width,
            # overlay it in the center, and force the aspect ratio to 9:16.
            filter_str = (
                "[0:v]scale=1080:1920,setsar=1,boxblur=40:40[bg];"
                "[0:v]scale=1080:-1,setsar=1[fg];"
                "[bg][fg]overlay=0:(H-h)/2"
            )
            cmd.extend(["-filter_complex", filter_str, "-aspect", "9:16"])

        cmd.extend([
            "-c:v",    "libx264",
            "-c:a",    "aac",
            "-preset", "fast",     # fast encode, acceptable file size
            "-crf",    "23",       # quality (18=best, 28=worst; 23=balanced)
            "-movflags", "+faststart",   # allows streaming before full download
            str(clip_path),
        ])

        result = subprocess.run(cmd, capture_output=True, text=True)

        if result.returncode != 0:
            logger.error(f"Clip {i} failed (FFmpeg exit {result.returncode}):\n{result.stderr[-1000:]}")
            continue   # skip and attempt remaining clips

        if clip_path.exists() and clip_path.stat().st_size > 1024:
            size_kb = clip_path.stat().st_size / 1024
            logger.info(f"  ✓ clip_{i:02d}.mp4  ({size_kb:.0f} KB)")
            clip_paths.append(clip_path)
        else:
            logger.warning(f"Clip {i}: output file empty or missing")

    if not clip_paths:
        raise RuntimeError(
            "No clips were successfully extracted. "
            "Check that the video file is valid and FFmpeg is installed."
        )

    return clip_paths

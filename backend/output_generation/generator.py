"""
Clip merging step.

Concatenates all highlight clips into a single highlight reel video using
FFmpeg's concat demuxer. This is fast because we use stream copy (no re-encode)
since all clips are already H.264/AAC from the clipper step.
"""
import logging
import subprocess
from pathlib import Path
from typing import List

from ..storage.session_store import SessionStore

logger = logging.getLogger(__name__)


def merge_clips(store: SessionStore, clip_paths: List[Path], reel_sub_path: Path) -> Path:
    """
    Merge clips into a single highlight_reel.mp4 and burn in subtitles.

    Uses the concat demuxer to merge clips, then runs a second pass
    to burn the subtitles onto the merged video with premium styling.

    Args:
        store:         Session storage manager
        clip_paths:    Ordered list of clip file paths (all must exist)
        reel_sub_path: Path to the synchronized reel subtitle file

    Returns:
        Path to the final merged highlight reel

    Raises:
        ValueError:  no clips provided
        RuntimeError: FFmpeg failed or produced empty output
    """
    if not clip_paths:
        raise ValueError("Cannot merge: no clips provided")

    reel_path = store.highlight_reel_path
    temp_concat_path = store.session_dir / "temp_concat.mp4"

    # ── 1. Multi-clip concat ─────────────────────────────────────────────────────
    if len(clip_paths) == 1:
        logger.info("Single clip — copying directly to temp file")
        cmd = [
            "ffmpeg", "-y",
            "-i",  str(clip_paths[0]),
            "-c",  "copy",
            str(temp_concat_path),
        ]
        _run_ffmpeg(cmd, "single-clip copy")
    else:
        concat_file = store.concat_list_path
        with open(concat_file, "w") as f:
            for clip in clip_paths:
                f.write(f"file '{clip.absolute()}'\n")

        logger.info(f"Merging {len(clip_paths)} clips...")
        cmd = [
            "ffmpeg", "-y",
            "-f",     "concat",
            "-safe",  "0",
            "-i",     str(concat_file),
            "-c",     "copy",
            str(temp_concat_path),
        ]
        _run_ffmpeg(cmd, "concat merge")

    # ── 2. Subtitle Burn-In ──────────────────────────────────────────────────────
    logger.info("Burning in subtitles...")
    
    escaped_sub_path = str(reel_sub_path.absolute()).replace(":", "\\:")
    
    cmd_sub = [
        "ffmpeg", "-y",
        "-i", str(temp_concat_path),
        "-vf", f"ass={escaped_sub_path}",
        "-c:a", "copy",
        "-c:v", "libx264",
        "-preset", "fast",
        "-crf", "23",
        "-movflags", "+faststart",
        str(reel_path)
    ]
    _run_ffmpeg(cmd_sub, "subtitle hard-sub burn-in")

    if not reel_path.exists() or reel_path.stat().st_size == 0:
        raise RuntimeError("FFmpeg produced an empty output file")

    # Cleanup temp
    if temp_concat_path.exists():
        temp_concat_path.unlink()

    size_mb = reel_path.stat().st_size / (1024 * 1024)
    logger.info(f"✓ Highlight reel ready: {reel_path.name} ({size_mb:.1f} MB)")
    return reel_path


def _run_ffmpeg(cmd: List[str], label: str) -> None:
    """Run an FFmpeg command and raise on failure."""
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        raise RuntimeError(
            f"FFmpeg {label} failed (exit {result.returncode}):\n"
            f"{result.stderr[-2000:]}"
        )

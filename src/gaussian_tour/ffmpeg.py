from __future__ import annotations

from pathlib import Path

from .process import CommandRunner


def build_extract_frames_command(
    video: Path,
    output_dir: Path,
    *,
    fps: float,
    max_frames: int,
) -> list[str]:
    return [
        "ffmpeg",
        "-hide_banner",
        "-y",
        "-i",
        str(video),
        "-vf",
        f"fps={fps:g}",
        "-frames:v",
        str(max_frames),
        str(output_dir / "frame_%06d.jpg"),
    ]


def extract_frames(
    video: Path,
    output_dir: Path,
    *,
    fps: float,
    max_frames: int,
    runner: CommandRunner,
    dry_run: bool = False,
) -> list[Path]:
    output_dir.mkdir(parents=True, exist_ok=True)
    command = build_extract_frames_command(video, output_dir, fps=fps, max_frames=max_frames)
    runner.run(command, dry_run=dry_run)
    return sorted(output_dir.glob("frame_*.jpg"))

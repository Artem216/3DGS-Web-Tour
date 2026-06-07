from __future__ import annotations

import shutil
from pathlib import Path

from .process import CommandRunner


def build_sog_convert_command(scene_ply: Path, scene_sog: Path) -> list[str]:
    return [
        "npx",
        "--yes",
        "@playcanvas/splat-transform",
        str(scene_ply),
        str(scene_sog),
    ]


def convert_ply_to_sog(
    scene_ply: Path,
    scene_sog: Path,
    *,
    runner: CommandRunner,
    dry_run: bool = False,
) -> None:
    scene_sog.parent.mkdir(parents=True, exist_ok=True)
    runner.run(build_sog_convert_command(scene_ply, scene_sog), dry_run=dry_run)
    if dry_run and not scene_sog.exists():
        shutil.copyfile(scene_ply, scene_sog)


def count_gaussians_from_ply(scene_ply: Path) -> int:
    if not scene_ply.exists():
        return 0
    with scene_ply.open("r", encoding="utf-8", errors="ignore") as handle:
        for line in handle:
            if line.startswith("element vertex "):
                try:
                    return int(line.split()[2])
                except (IndexError, ValueError):
                    return 0
            if line.strip() == "end_header":
                break
    return 0

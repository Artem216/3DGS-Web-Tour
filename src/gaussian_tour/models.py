from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class BuildConfig:
    video: Path
    tour_id: str
    storage_root: Path = Path("storage/tours")
    fps: float = 2.0
    max_frames: int = 250
    preset: str = "fast"
    title: str | None = None
    overwrite: bool = False
    dry_run: bool = False

    @property
    def tour_dir(self) -> Path:
        return self.storage_root / self.tour_id

    @property
    def display_title(self) -> str:
        return self.title or self.tour_id.replace("_", " ").replace("-", " ").title()


@dataclass(frozen=True)
class CommandResult:
    command: list[str]
    returncode: int
    stdout: str = ""
    stderr: str = ""


@dataclass(frozen=True)
class TourMetrics:
    frames: int = 0
    registered_frames: int = 0
    sparse_points: int = 0
    gaussians: int = 0

    def to_json(self) -> dict[str, int]:
        return {
            "frames": self.frames,
            "registered_frames": self.registered_frames,
            "sparse_points": self.sparse_points,
            "gaussians": self.gaussians,
        }

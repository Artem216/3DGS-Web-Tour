from __future__ import annotations

import shutil
import struct
from dataclasses import dataclass
from pathlib import Path

from .process import CommandRunner


@dataclass(frozen=True)
class TrainingPreset:
    iterations: int
    method: str


PRESETS: dict[str, TrainingPreset] = {
    "smoke": TrainingPreset(iterations=200, method="splatfacto"),
    "fast": TrainingPreset(iterations=7000, method="splatfacto"),
    "quality": TrainingPreset(iterations=30000, method="splatfacto-big"),
}


class SplatfactoGsplatBackend:
    """Runs Nerfstudio Splatfacto, which uses gsplat as its rasterization backend."""

    def __init__(self, runner: CommandRunner):
        self.runner = runner

    def train_and_export(
        self,
        *,
        data_dir: Path,
        training_dir: Path,
        export_dir: Path,
        scene_ply: Path,
        preset_name: str,
        dry_run: bool = False,
    ) -> None:
        preset = PRESETS.get(preset_name, PRESETS["fast"])
        training_dir.mkdir(parents=True, exist_ok=True)
        export_dir.mkdir(parents=True, exist_ok=True)
        downscale_factor = prepare_downscaled_images(data_dir, runner=self.runner, dry_run=dry_run)

        train_command = [
            "ns-train",
            preset.method,
            "--max-num-iterations",
            str(preset.iterations),
            "--steps-per-save",
            str(max(1, preset.iterations)),
            "--save-only-latest-checkpoint",
            "True",
            "--vis",
            "tensorboard",
            "--output-dir",
            str(training_dir),
            "colmap",
            "--data",
            str(data_dir),
            "--downscale-factor",
            str(downscale_factor),
        ]
        self.runner.run(train_command, dry_run=dry_run)

        config_path = find_latest_config(training_dir)
        if dry_run and config_path is None:
            config_path = training_dir / "dry-run-config.yml"
            config_path.write_text("dry_run: true\n", encoding="utf-8")
        if config_path is None:
            raise RuntimeError(f"Nerfstudio training finished but no config.yml was found in {training_dir}")

        export_command = [
            "ns-export",
            "gaussian-splat",
            "--load-config",
            str(config_path),
            "--output-dir",
            str(export_dir),
        ]
        self.runner.run(export_command, dry_run=dry_run)

        exported = find_exported_ply(export_dir)
        if dry_run and exported is None:
            exported = export_dir / "dry-run-scene.ply"
            exported.write_text(minimal_ply(), encoding="utf-8")
        if exported is None:
            raise RuntimeError(f"Nerfstudio export finished but no .ply file was found in {export_dir}")

        scene_ply.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(exported, scene_ply)


def find_latest_config(training_dir: Path) -> Path | None:
    configs = sorted(training_dir.rglob("config.yml"), key=lambda path: path.stat().st_mtime)
    return configs[-1] if configs else None


def find_exported_ply(export_dir: Path) -> Path | None:
    candidates = sorted(export_dir.rglob("*.ply"), key=lambda path: path.stat().st_mtime)
    return candidates[-1] if candidates else None


def prepare_downscaled_images(
    data_dir: Path,
    *,
    runner: CommandRunner,
    dry_run: bool = False,
    max_resolution: int = 1600,
) -> int:
    images_dir = data_dir / "images"
    images = sorted(
        path
        for path in images_dir.rglob("*")
        if path.is_file() and path.suffix.lower() in {".jpg", ".jpeg", ".png"}
    )
    if dry_run or not images:
        return 1

    width, height = read_image_size(images[0])
    factor = choose_downscale_factor(width, height, max_resolution=max_resolution)
    if factor <= 1:
        return 1

    target_root = data_dir / f"images_{factor}"
    for image in images:
        target = target_root / image.relative_to(images_dir)
        if target.exists():
            continue
        target.parent.mkdir(parents=True, exist_ok=True)
        runner.run(
            [
                "ffmpeg",
                "-hide_banner",
                "-y",
                "-i",
                str(image),
                "-vf",
                f"scale=iw/{factor}:ih/{factor}",
                str(target),
            ],
            dry_run=dry_run,
        )
    return factor


def choose_downscale_factor(width: int, height: int, *, max_resolution: int = 1600) -> int:
    factor = 1
    max_dimension = max(width, height)
    while max_dimension / factor > max_resolution:
        factor *= 2
    return factor


def read_image_size(path: Path) -> tuple[int, int]:
    with path.open("rb") as handle:
        header = handle.read(24)
        if header.startswith(b"\x89PNG\r\n\x1a\n"):
            return struct.unpack(">II", header[16:24])

        handle.seek(0)
        if handle.read(2) != b"\xff\xd8":
            raise ValueError(f"Unsupported image format: {path}")

        while True:
            marker_prefix = handle.read(1)
            if marker_prefix != b"\xff":
                raise ValueError(f"Invalid JPEG marker in {path}")
            marker = handle.read(1)
            while marker == b"\xff":
                marker = handle.read(1)
            if marker in {b"\xc0", b"\xc1", b"\xc2", b"\xc3", b"\xc5", b"\xc6", b"\xc7"}:
                segment = handle.read(7)
                height, width = struct.unpack(">HH", segment[1:5])
                return width, height
            length_bytes = handle.read(2)
            if len(length_bytes) != 2:
                raise ValueError(f"Invalid JPEG segment in {path}")
            length = struct.unpack(">H", length_bytes)[0]
            handle.seek(length - 2, 1)


def minimal_ply() -> str:
    return "\n".join(
        [
            "ply",
            "format ascii 1.0",
            "element vertex 0",
            "property float x",
            "property float y",
            "property float z",
            "end_header",
            "",
        ]
    )

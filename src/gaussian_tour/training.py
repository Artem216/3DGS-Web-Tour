from __future__ import annotations

import shutil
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

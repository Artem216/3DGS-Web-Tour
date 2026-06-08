from __future__ import annotations

import shutil
from pathlib import Path

from .colmap import make_colmap_paths, parse_colmap_text_counts, run_colmap
from .convert import convert_ply_to_sog, count_gaussians_from_ply
from .env import collect_build_tool_checks, format_env_report, required_failures
from .ffmpeg import extract_frames
from .manifest import build_manifest, write_manifest
from .models import BuildConfig, TourMetrics
from .process import CommandRunner
from .settings import generate_settings, write_settings
from .training import SplatfactoGsplatBackend


class TourBuilder:
    def __init__(
        self,
        *,
        runner: CommandRunner | None = None,
        trainer: SplatfactoGsplatBackend | None = None,
    ) -> None:
        self.runner = runner or CommandRunner()
        self.trainer = trainer or SplatfactoGsplatBackend(self.runner)

    def build(self, config: BuildConfig) -> dict[str, object]:
        validate_config(config)
        tour_dir = config.tour_dir
        work_dir = tour_dir / "work"
        frames_dir = work_dir / "frames"
        scene_ply = tour_dir / "scene.ply"
        scene_sog = tour_dir / "scene.sog"
        settings_path = tour_dir / "settings.json"
        manifest_path = tour_dir / "manifest.json"
        poster_path = tour_dir / "poster.jpg"

        if tour_dir.exists():
            if not config.overwrite:
                raise FileExistsError(f"{tour_dir} already exists. Re-run with --overwrite to replace it.")
            shutil.rmtree(tour_dir)

        tour_dir.mkdir(parents=True, exist_ok=True)
        metrics = TourMetrics()
        try:
            ensure_build_tools_available(config)
            frames = extract_frames(
                config.video,
                frames_dir,
                fps=config.fps,
                max_frames=config.max_frames,
                runner=self.runner,
                dry_run=config.dry_run,
            )
            if config.dry_run and not frames:
                frames = create_dry_run_frames(frames_dir, count=min(config.max_frames, 3))
            metrics = TourMetrics(frames=len(frames))

            colmap_paths = make_colmap_paths(work_dir)
            run_colmap(frames_dir, colmap_paths, runner=self.runner, dry_run=config.dry_run)
            if config.dry_run:
                create_dry_run_colmap_text(colmap_paths.sparse_text, frames)
            registered_frames, sparse_points = parse_colmap_text_counts(colmap_paths.sparse_text)
            metrics = TourMetrics(
                frames=len(frames),
                registered_frames=registered_frames,
                sparse_points=sparse_points,
            )

            self.trainer.train_and_export(
                data_dir=colmap_paths.undistorted,
                training_dir=tour_dir / "training",
                export_dir=tour_dir / "export",
                scene_ply=scene_ply,
                preset_name=config.preset,
                dry_run=config.dry_run,
            )
            convert_ply_to_sog(scene_ply, scene_sog, runner=self.runner, dry_run=config.dry_run)

            gaussians = count_gaussians_from_ply(scene_ply)
            metrics = TourMetrics(
                frames=len(frames),
                registered_frames=registered_frames,
                sparse_points=sparse_points,
                gaussians=gaussians,
            )

            if frames:
                shutil.copyfile(frames[0], poster_path)
            settings = generate_settings(colmap_paths.sparse_text / "images.txt", title=config.display_title)
            write_settings(settings_path, settings)
            manifest = build_manifest(
                config,
                status="ready",
                metrics=metrics,
                has_poster=poster_path.exists(),
            )
            write_manifest(manifest_path, manifest)
            return manifest
        except Exception as exc:
            manifest = build_manifest(
                config,
                status="failed",
                metrics=metrics,
                has_poster=poster_path.exists(),
                error=str(exc),
            )
            write_manifest(manifest_path, manifest)
            raise


def validate_config(config: BuildConfig) -> None:
    if config.fps <= 0:
        raise ValueError("--fps must be greater than 0")
    if config.max_frames <= 0:
        raise ValueError("--max-frames must be greater than 0")
    if config.preset not in {"smoke", "fast", "quality"}:
        raise ValueError("--preset must be one of: smoke, fast, quality")
    if not config.video.exists() and not config.dry_run:
        raise FileNotFoundError(config.video)
    if "/" in config.tour_id or "\\" in config.tour_id or not config.tour_id.strip():
        raise ValueError("--tour-id must be a simple directory name")


def ensure_build_tools_available(config: BuildConfig) -> None:
    if config.dry_run:
        return

    checks = collect_build_tool_checks()
    if not required_failures(checks):
        return

    raise RuntimeError(
        "Missing required build tools for gaussian-tour build:\n"
        f"{format_env_report(checks)}"
    )


def create_dry_run_frames(frames_dir: Path, *, count: int) -> list[Path]:
    frames_dir.mkdir(parents=True, exist_ok=True)
    paths = []
    for index in range(1, count + 1):
        path = frames_dir / f"frame_{index:06d}.jpg"
        path.write_bytes(b"\xff\xd8\xff\xd9")
        paths.append(path)
    return paths


def create_dry_run_colmap_text(model_dir: Path, frames: list[Path]) -> None:
    model_dir.mkdir(parents=True, exist_ok=True)
    image_lines = ["# Image list with two lines of data per image"]
    for index, frame in enumerate(frames, start=1):
        image_lines.append(f"{index} 1 0 0 0 {index * 0.1:.3f} 0 0 1 {frame.name}")
        image_lines.append("")
    (model_dir / "images.txt").write_text("\n".join(image_lines), encoding="utf-8")

    point_lines = ["# 3D point list"]
    for index in range(max(1, len(frames) * 5)):
        point_lines.append(f"{index + 1} {index * 0.01:.3f} 0 0 255 255 255 1.0")
    (model_dir / "points3D.txt").write_text("\n".join(point_lines), encoding="utf-8")

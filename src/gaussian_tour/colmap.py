from __future__ import annotations

import math
import shutil
from dataclasses import dataclass
from pathlib import Path

from .process import CommandRunner


@dataclass(frozen=True)
class ColmapPaths:
    workspace: Path
    database: Path
    sparse: Path
    sparse_model: Path
    sparse_text: Path
    undistorted: Path


@dataclass(frozen=True)
class CameraPose:
    name: str
    position: tuple[float, float, float]


def make_colmap_paths(work_dir: Path) -> ColmapPaths:
    workspace = work_dir / "colmap"
    sparse = workspace / "sparse"
    return ColmapPaths(
        workspace=workspace,
        database=workspace / "database.db",
        sparse=sparse,
        sparse_model=sparse / "0",
        sparse_text=workspace / "sparse_text",
        undistorted=workspace / "undistorted",
    )


def build_colmap_commands(image_dir: Path, paths: ColmapPaths) -> list[list[str]]:
    return [
        [
            "colmap",
            "feature_extractor",
            "--database_path",
            str(paths.database),
            "--image_path",
            str(image_dir),
            "--ImageReader.single_camera",
            "1",
            "--SiftExtraction.use_gpu",
            "1",
        ],
        [
            "colmap",
            "sequential_matcher",
            "--database_path",
            str(paths.database),
            "--SiftMatching.use_gpu",
            "1",
        ],
        [
            "colmap",
            "mapper",
            "--database_path",
            str(paths.database),
            "--image_path",
            str(image_dir),
            "--output_path",
            str(paths.sparse),
            "--Mapper.ba_global_function_tolerance",
            "0.000001",
        ],
        [
            "colmap",
            "image_undistorter",
            "--image_path",
            str(image_dir),
            "--input_path",
            str(paths.sparse_model),
            "--output_path",
            str(paths.undistorted),
            "--output_type",
            "COLMAP",
        ],
        [
            "colmap",
            "model_converter",
            "--input_path",
            str(paths.sparse_model),
            "--output_path",
            str(paths.sparse_text),
            "--output_type",
            "TXT",
        ],
    ]


def run_colmap(
    image_dir: Path,
    paths: ColmapPaths,
    *,
    runner: CommandRunner,
    dry_run: bool = False,
) -> None:
    paths.workspace.mkdir(parents=True, exist_ok=True)
    paths.sparse.mkdir(parents=True, exist_ok=True)
    paths.sparse_text.mkdir(parents=True, exist_ok=True)
    commands = build_colmap_commands(image_dir, paths)
    for command in commands[:3]:
        runner.run(command, dry_run=dry_run)

    sparse_model = select_sparse_model(paths)
    undistort_command = commands[3].copy()
    undistort_command[undistort_command.index("--input_path") + 1] = str(sparse_model)
    runner.run(undistort_command, dry_run=dry_run)
    if not dry_run:
        prepare_nerfstudio_colmap_layout(paths.undistorted)

    convert_command = commands[4].copy()
    convert_command[convert_command.index("--input_path") + 1] = str(sparse_model)
    runner.run(convert_command, dry_run=dry_run)


def select_sparse_model(paths: ColmapPaths) -> Path:
    candidates = [
        path
        for path in paths.sparse.iterdir()
        if path.is_dir() and (path / "images.bin").exists()
    ]
    if not candidates:
        return paths.sparse_model
    return max(
        candidates,
        key=lambda path: (
            (path / "images.bin").stat().st_size,
            (path / "points3D.bin").stat().st_size if (path / "points3D.bin").exists() else 0,
        ),
    )


def prepare_nerfstudio_colmap_layout(undistorted_dir: Path) -> None:
    sparse_dir = undistorted_dir / "sparse"
    target_dir = undistorted_dir / "colmap" / "sparse" / "0"
    if not sparse_dir.exists():
        return
    if target_dir.exists():
        shutil.rmtree(target_dir)
    target_dir.parent.mkdir(parents=True, exist_ok=True)
    shutil.copytree(sparse_dir, target_dir)


def parse_colmap_text_counts(model_dir: Path) -> tuple[int, int]:
    images_file = model_dir / "images.txt"
    points_file = model_dir / "points3D.txt"
    registered_frames = 0
    sparse_points = 0

    if images_file.exists():
        registered_frames = len(read_colmap_image_records(images_file))

    if points_file.exists():
        sparse_points = sum(
            1
            for line in points_file.read_text(encoding="utf-8").splitlines()
            if line.strip() and not line.startswith("#")
        )

    return registered_frames, sparse_points


def parse_camera_poses(images_file: Path) -> list[CameraPose]:
    if not images_file.exists():
        return []

    records = read_colmap_image_records(images_file)
    poses: list[CameraPose] = []
    for record in records:
        parts = record.split()
        qw, qx, qy, qz = (float(value) for value in parts[1:5])
        tx, ty, tz = (float(value) for value in parts[5:8])
        name = parts[9]
        rotation = quaternion_to_rotation_matrix(qw, qx, qy, qz)
        # COLMAP stores world-to-camera transform. Camera center is -R^T t.
        position = tuple(
            -sum(rotation[row][col] * (tx, ty, tz)[row] for row in range(3))
            for col in range(3)
        )
        poses.append(CameraPose(name=name, position=position))
    return poses


def read_colmap_image_records(images_file: Path) -> list[str]:
    image_extensions = {".jpg", ".jpeg", ".png", ".tif", ".tiff", ".bmp", ".webp"}
    records = []
    for line in images_file.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        parts = line.split()
        if len(parts) >= 10 and Path(parts[9]).suffix.lower() in image_extensions:
            records.append(line)
    return records


def quaternion_to_rotation_matrix(
    qw: float, qx: float, qy: float, qz: float
) -> tuple[tuple[float, float, float], tuple[float, float, float], tuple[float, float, float]]:
    norm = math.sqrt(qw * qw + qx * qx + qy * qy + qz * qz)
    if norm == 0:
        return ((1.0, 0.0, 0.0), (0.0, 1.0, 0.0), (0.0, 0.0, 1.0))
    qw, qx, qy, qz = (qw / norm, qx / norm, qy / norm, qz / norm)
    return (
        (
            1 - 2 * (qy * qy + qz * qz),
            2 * (qx * qy - qz * qw),
            2 * (qx * qz + qy * qw),
        ),
        (
            2 * (qx * qy + qz * qw),
            1 - 2 * (qx * qx + qz * qz),
            2 * (qy * qz - qx * qw),
        ),
        (
            2 * (qx * qz - qy * qw),
            2 * (qy * qz + qx * qw),
            1 - 2 * (qx * qx + qy * qy),
        ),
    )

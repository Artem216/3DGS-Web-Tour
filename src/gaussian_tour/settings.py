from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from .colmap import CameraPose, parse_camera_poses


def generate_settings(images_txt: Path, *, title: str) -> dict[str, Any]:
    poses = parse_camera_poses(images_txt)
    waypoints = select_waypoints(poses)
    target = average_position(poses) if poses else (0.0, 0.0, 0.0)
    initial_position = waypoints[0].position if waypoints else (0.0, 1.0, -1.0)

    return {
        "version": 2,
        "tonemapping": "neutral",
        "highPrecisionRendering": False,
        "background": {"color": [0.02, 0.025, 0.03]},
        "postEffectSettings": {
            "sharpness": {"enabled": True, "amount": 0.15},
            "bloom": {"enabled": False, "intensity": 1, "blurLevel": 2},
            "grading": {
                "enabled": False,
                "brightness": 0,
                "contrast": 1,
                "saturation": 1,
                "tint": [1, 1, 1],
            },
            "vignette": {"enabled": False, "intensity": 0.5, "inner": 0.3, "outer": 0.75, "curvature": 1},
            "fringing": {"enabled": False, "intensity": 0.5},
        },
        "animTracks": [],
        "cameras": [
            {
                "initial": {
                    "position": list(round_vector(initial_position)),
                    "target": list(round_vector(target)),
                    "fov": 60,
                }
            }
        ],
        "annotations": [
            {
                "position": list(round_vector(pose.position)),
                "title": f"Waypoint {index + 1}",
                "text": title,
                "camera": {
                    "initial": {
                        "position": list(round_vector(pose.position)),
                        "target": list(round_vector(target)),
                        "fov": 60,
                    }
                },
            }
            for index, pose in enumerate(waypoints)
        ],
        "startMode": "default",
    }


def write_settings(path: Path, settings: dict[str, Any]) -> None:
    path.write_text(json.dumps(settings, indent=2), encoding="utf-8")


def select_waypoints(poses: list[CameraPose], *, count: int = 5) -> list[CameraPose]:
    if len(poses) <= count:
        return poses
    if count <= 1:
        return [poses[0]]
    last_index = len(poses) - 1
    selected_indices = sorted({round(i * last_index / (count - 1)) for i in range(count)})
    return [poses[index] for index in selected_indices]


def average_position(poses: list[CameraPose]) -> tuple[float, float, float]:
    if not poses:
        return (0.0, 0.0, 0.0)
    return tuple(sum(pose.position[axis] for pose in poses) / len(poses) for axis in range(3))


def round_vector(vector: tuple[float, float, float]) -> tuple[float, float, float]:
    return tuple(round(value, 4) for value in vector)

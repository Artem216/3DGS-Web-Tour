from pathlib import Path

from gaussian_tour.manifest import build_manifest
from gaussian_tour.models import BuildConfig, TourMetrics
from gaussian_tour.settings import generate_settings


FIXTURE = Path(__file__).parent / "fixtures" / "colmap_text"


def test_generate_settings_with_waypoints() -> None:
    settings = generate_settings(FIXTURE / "images.txt", title="Room Demo")

    assert settings["version"] == 2
    assert settings["cameras"][0]["initial"]["fov"] == 60
    assert len(settings["annotations"]) == 3
    assert settings["annotations"][0]["title"] == "Waypoint 1"


def test_build_manifest_contract() -> None:
    config = BuildConfig(video=Path("data/input/room.mp4"), tour_id="room_demo")
    manifest = build_manifest(
        config,
        status="ready",
        metrics=TourMetrics(frames=10, registered_frames=9, sparse_points=100, gaussians=1000),
        has_poster=True,
    )

    assert manifest["id"] == "room_demo"
    assert manifest["source"] == {"type": "video", "path": "data/input/room.mp4"}
    assert manifest["assets"]["scene"] == "scene.sog"
    assert manifest["assets"]["settings"] == "settings.json"
    assert manifest["assets"]["poster"] == "poster.jpg"
    assert manifest["metrics"]["gaussians"] == 1000

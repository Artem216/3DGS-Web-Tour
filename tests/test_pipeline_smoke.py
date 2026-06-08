import json
from pathlib import Path

import pytest

from gaussian_tour.models import BuildConfig
from gaussian_tour.pipeline import TourBuilder


def test_pipeline_dry_run_creates_output_contract(tmp_path: Path) -> None:
    config = BuildConfig(
        video=tmp_path / "room.mp4",
        tour_id="room_demo",
        storage_root=tmp_path / "storage" / "tours",
        fps=2,
        max_frames=3,
        preset="smoke",
        dry_run=True,
    )

    manifest = TourBuilder().build(config)
    tour_dir = config.tour_dir

    assert manifest["status"] == "ready"
    assert (tour_dir / "scene.ply").exists()
    assert (tour_dir / "scene.sog").exists()
    assert (tour_dir / "settings.json").exists()
    assert (tour_dir / "manifest.json").exists()
    assert manifest["metrics"]["frames"] == 3
    assert manifest["metrics"]["registered_frames"] == 3


def test_pipeline_preflight_reports_missing_build_tools(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    video = tmp_path / "room.mp4"
    video.write_bytes(b"placeholder")
    monkeypatch.setenv("PATH", "")
    config = BuildConfig(
        video=video,
        tour_id="room_demo",
        storage_root=tmp_path / "storage" / "tours",
        fps=2,
        max_frames=3,
        preset="smoke",
    )

    with pytest.raises(RuntimeError, match="Missing required build tools"):
        TourBuilder().build(config)

    tour_dir = config.tour_dir
    manifest = json.loads((tour_dir / "manifest.json").read_text(encoding="utf-8"))

    assert manifest["status"] == "failed"
    assert "ffmpeg" in manifest["error"]
    assert not (tour_dir / "work" / "frames").exists()

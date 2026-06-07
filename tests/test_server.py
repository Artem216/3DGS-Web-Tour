import json
from pathlib import Path

from fastapi.testclient import TestClient

from gaussian_tour.server import create_app


def test_api_lists_and_reads_tours(tmp_path: Path) -> None:
    storage = tmp_path / "storage" / "tours"
    tour = storage / "room_demo"
    tour.mkdir(parents=True)
    (tour / "manifest.json").write_text(
        json.dumps(
            {
                "id": "room_demo",
                "title": "Room Demo",
                "status": "ready",
                "created_at": "2026-05-22T00:00:00+00:00",
                "source": {"type": "video", "path": "data/input/room.mp4"},
                "assets": {"scene": "scene.sog", "settings": "settings.json"},
                "metrics": {
                    "frames": 1,
                    "registered_frames": 1,
                    "sparse_points": 1,
                    "gaussians": 1,
                },
            }
        ),
        encoding="utf-8",
    )

    client = TestClient(create_app(storage_root=storage, frontend_dist=tmp_path / "dist"))

    response = client.get("/api/tours")
    assert response.status_code == 200
    assert response.json()[0]["asset_urls"]["scene"] == "/tours/room_demo/scene.sog"

    response = client.get("/api/tours/room_demo")
    assert response.status_code == 200
    assert response.json()["id"] == "room_demo"

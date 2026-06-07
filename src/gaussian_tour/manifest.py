from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .models import BuildConfig, TourMetrics


def build_manifest(
    config: BuildConfig,
    *,
    status: str,
    metrics: TourMetrics,
    has_poster: bool = False,
    error: str | None = None,
) -> dict[str, Any]:
    assets: dict[str, str] = {
        "scene": "scene.sog",
        "settings": "settings.json",
    }
    if has_poster:
        assets["poster"] = "poster.jpg"

    manifest: dict[str, Any] = {
        "id": config.tour_id,
        "title": config.display_title,
        "status": status,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "source": {
            "type": "video",
            "path": str(config.video),
        },
        "assets": assets,
        "metrics": metrics.to_json(),
    }
    if error:
        manifest["error"] = error
    return manifest


def write_manifest(path: Path, manifest: dict[str, Any]) -> None:
    path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")


def read_manifest(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))

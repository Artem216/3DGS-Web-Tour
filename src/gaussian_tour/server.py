from __future__ import annotations

from pathlib import Path
from typing import Any

import uvicorn
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from .manifest import read_manifest


def create_app(
    *,
    storage_root: Path = Path("storage/tours"),
    frontend_dist: Path = Path("web/dist"),
) -> FastAPI:
    app = FastAPI(title="Gaussian Tour API")
    storage_root = storage_root.resolve()
    frontend_dist = frontend_dist.resolve()

    @app.get("/api/tours")
    def list_tours() -> list[dict[str, Any]]:
        if not storage_root.exists():
            return []
        manifests = []
        for manifest_path in sorted(storage_root.glob("*/manifest.json")):
            manifest = add_asset_urls(read_manifest(manifest_path))
            manifests.append(manifest)
        return manifests

    @app.get("/api/tours/{tour_id}")
    def get_tour(tour_id: str) -> dict[str, Any]:
        manifest_path = manifest_path_for(storage_root, tour_id)
        if not manifest_path.exists():
            raise HTTPException(status_code=404, detail="Tour not found")
        return add_asset_urls(read_manifest(manifest_path))

    if storage_root.exists():
        app.mount("/tours", StaticFiles(directory=storage_root), name="tours")

    assets_dir = frontend_dist / "assets"
    if assets_dir.exists():
        app.mount("/assets", StaticFiles(directory=assets_dir), name="assets")

    @app.get("/")
    def index() -> FileResponse:
        return frontend_file(frontend_dist, "index.html")

    @app.get("/{path:path}")
    def spa_fallback(path: str) -> FileResponse:
        candidate = (frontend_dist / path).resolve()
        if frontend_dist in candidate.parents and candidate.exists() and candidate.is_file():
            return FileResponse(candidate)
        return frontend_file(frontend_dist, "index.html")

    return app


def run_server(
    *,
    host: str,
    port: int,
    storage_root: Path,
    frontend_dist: Path,
) -> None:
    app = create_app(storage_root=storage_root, frontend_dist=frontend_dist)
    uvicorn.run(app, host=host, port=port)


def manifest_path_for(storage_root: Path, tour_id: str) -> Path:
    if "/" in tour_id or "\\" in tour_id or not tour_id.strip():
        raise HTTPException(status_code=400, detail="Invalid tour id")
    return storage_root / tour_id / "manifest.json"


def add_asset_urls(manifest: dict[str, Any]) -> dict[str, Any]:
    tour_id = manifest["id"]
    assets = manifest.get("assets", {})
    manifest = dict(manifest)
    manifest["asset_urls"] = {
        name: f"/tours/{tour_id}/{path}" for name, path in assets.items() if isinstance(path, str)
    }
    return manifest


def frontend_file(frontend_dist: Path, filename: str) -> FileResponse:
    path = frontend_dist / filename
    if not path.exists():
        raise HTTPException(
            status_code=503,
            detail=f"Frontend build not found at {frontend_dist}. Run `npm run build` in web/.",
        )
    return FileResponse(path)

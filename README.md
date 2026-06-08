# 3DGS Web Tour Prototype

Minimal prototype for an article workflow: build a 3D Gaussian Splatting room tour from an
RGB video through a Python CLI, then inspect the exported tour in a web viewer.

## Local Setup

```bash
uv sync --extra dev
cd web
npm install
```

The full reconstruction pipeline also needs external tools in `PATH`: `ffmpeg`, `colmap`,
`cmake`, `nvcc`, `nvidia-smi`, `ns-train`, `ns-export`, `node`, `npm`, and `npx`.

Check the environment:

```bash
uv run gaussian-tour validate-env
```

## Sample Data

This repository includes one ready-to-view sample tour:

- `storage/tours/toy_cat_demo/scene.sog`
- `storage/tours/toy_cat_demo/settings.json`
- `storage/tours/toy_cat_demo/manifest.json`

The sample uses the public PlayCanvas `toy-cat.sog` asset:

```bash
curl -L --fail \
  --output storage/tours/toy_cat_demo/scene.sog \
  https://developer.playcanvas.com/assets/toy-cat.sog
```

Use it when you only need to demonstrate the frontend and SuperSplat viewer.

For training through this project's full pipeline, use an RGB video of one mostly-static scene with smooth camera motion, good overlap, and little motion blur. Good sources:

- Self-captured phone video of a room or object, saved as `data/input/room.mp4`.
- Tanks and Temples videos, especially smaller training scenes such as `Ignatius` or `Meetingroom`. Their downloader supports raw video downloads:

```bash
python download_t2_dataset.py --modality video --group training
```

Check the Tanks and Temples license before using it outside experiments or coursework.

For a quick web-only result, any downloadable SuperSplat `.sog` or `.ply` can be used. Put a bundled `.sog` at `storage/tours/<tour_id>/scene.sog`, then add `settings.json` and `manifest.json` with the same asset contract as `toy_cat_demo`.

Build a tour from video:

```bash
uv run gaussian-tour build --video data/input/room.mp4 --tour-id room_demo --fps 2 --max-frames 250 --preset fast
```

For a small training smoke test, start with fewer frames:

```bash
uv run gaussian-tour build --video data/input/room.mp4 --tour-id room_smoke --fps 1 --max-frames 80 --preset smoke
```

## Docker GPU Pipeline

The easiest way to avoid local COLMAP/Nerfstudio/CUDA setup is to run the pipeline in Docker.
The root `Dockerfile` uses the official Nerfstudio GPU image for `colmap`, `ns-train`, and
`ns-export`, then runs this project's CLI from `src/`.

Requirements:

- Docker Compose v2.
- A local Node/npm installation for `.ply` to `.sog` conversion. The compose file mounts
  `/home/artem216/.nvm/versions/node/v22.22.1` by default; override it with `HOST_NODE_DIR`
  if your Node path changes.
- NVIDIA GPU support in Docker. Check it with:

```bash
docker run --rm --gpus all nvidia/cuda:12.4.1-base-ubuntu22.04 nvidia-smi
```

Build the image:

```bash
docker compose build gaussian-tour
```

Check tools inside the container:

```bash
./scripts/gaussian-tour-docker validate-env
```

Build a tour from the video in `storage/tours/test_video/`:

```bash
./scripts/gaussian-tour-docker build \
  --video storage/tours/test_video/IMG_0337.MOV \
  --tour-id test_video_smoke \
  --fps 1 \
  --max-frames 80 \
  --preset smoke \
  --overwrite
```

The container mounts local `storage/` and `data/`, so outputs appear on the host under
`storage/tours/<tour_id>/`.

Serve the API and built frontend:

```bash
uv run gaussian-tour serve --host 127.0.0.1 --port 8000
```

Frontend development:

```bash
cd web
npm run dev
```

## Output Contract

Each finished tour is written to `storage/tours/<tour_id>/`:

- `scene.ply`
- `scene.sog`
- `settings.json`
- `manifest.json`
- `poster.jpg` when a source frame is available

The API exposes:

- `GET /api/tours`
- `GET /api/tours/{id}`
- `GET /tours/{id}/scene.sog`
- `GET /tours/{id}/settings.json`

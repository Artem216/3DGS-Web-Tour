from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .env import collect_env_checks, env_report_json, format_env_report, required_failures
from .models import BuildConfig
from .pipeline import TourBuilder


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.command == "validate-env":
        return validate_env_command(args)
    if args.command == "build":
        return build_command(args)
    if args.command == "serve":
        return serve_command(args)

    parser.print_help()
    return 1


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="gaussian-tour")
    subparsers = parser.add_subparsers(dest="command")

    validate = subparsers.add_parser("validate-env", help="Check external 3DGS pipeline tools.")
    validate.add_argument("--json", action="store_true", help="Print machine-readable JSON.")

    build = subparsers.add_parser("build", help="Build a 3DGS tour from an RGB video.")
    build.add_argument("--video", required=True, type=Path)
    build.add_argument("--tour-id", required=True)
    build.add_argument("--storage-root", type=Path, default=Path("storage/tours"))
    build.add_argument("--fps", type=float, default=2.0)
    build.add_argument("--max-frames", type=int, default=250)
    build.add_argument("--preset", choices=["smoke", "fast", "quality"], default="fast")
    build.add_argument("--title")
    build.add_argument("--overwrite", action="store_true")
    build.add_argument("--dry-run", action="store_true")

    serve = subparsers.add_parser("serve", help="Serve API, tour assets, and built frontend.")
    serve.add_argument("--host", default="127.0.0.1")
    serve.add_argument("--port", type=int, default=8000)
    serve.add_argument("--storage-root", type=Path, default=Path("storage/tours"))
    serve.add_argument("--frontend-dist", type=Path, default=Path("web/dist"))

    return parser


def validate_env_command(args: argparse.Namespace) -> int:
    checks = collect_env_checks()
    if args.json:
        print(env_report_json(checks))
    else:
        print(format_env_report(checks))
    return 1 if required_failures(checks) else 0


def build_command(args: argparse.Namespace) -> int:
    config = BuildConfig(
        video=args.video,
        tour_id=args.tour_id,
        storage_root=args.storage_root,
        fps=args.fps,
        max_frames=args.max_frames,
        preset=args.preset,
        title=args.title,
        overwrite=args.overwrite,
        dry_run=args.dry_run,
    )
    try:
        manifest = TourBuilder().build(config)
    except Exception as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    print(json.dumps(manifest, indent=2))
    return 0


def serve_command(args: argparse.Namespace) -> int:
    from .server import run_server

    run_server(
        host=args.host,
        port=args.port,
        storage_root=args.storage_root,
        frontend_dist=args.frontend_dist,
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())

from __future__ import annotations

import importlib.util
import json
import shutil
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class EnvCheck:
    name: str
    ok: bool
    detail: str
    required: bool = True

    def to_json(self) -> dict[str, object]:
        return {
            "name": self.name,
            "ok": self.ok,
            "detail": self.detail,
            "required": self.required,
        }


def executable_check(name: str, *, required: bool = True) -> EnvCheck:
    path = shutil.which(name)
    return EnvCheck(
        name=name,
        ok=path is not None,
        detail=path or "not found in PATH",
        required=required,
    )


def python_package_check(name: str, *, required: bool = False) -> EnvCheck:
    spec = importlib.util.find_spec(name)
    return EnvCheck(
        name=f"python:{name}",
        ok=spec is not None,
        detail="importable" if spec else "not importable in the active Python environment",
        required=required,
    )


def collect_env_checks() -> list[EnvCheck]:
    return [
        executable_check("uv", required=False),
        executable_check("ffmpeg"),
        executable_check("colmap"),
        executable_check("node"),
        executable_check("npm"),
        executable_check("npx"),
        executable_check("cmake", required=False),
        executable_check("nvcc", required=False),
        executable_check("nvidia-smi"),
        executable_check("ns-train"),
        executable_check("ns-export"),
        python_package_check("gsplat", required=False),
    ]


def collect_build_tool_checks() -> list[EnvCheck]:
    return [
        executable_check("ffmpeg"),
        executable_check("colmap"),
        executable_check("ns-train"),
        executable_check("ns-export"),
        executable_check("npx"),
    ]


def env_report_json(checks: list[EnvCheck]) -> str:
    return json.dumps([check.to_json() for check in checks], indent=2)


def format_env_report(checks: list[EnvCheck]) -> str:
    name_width = max(len(check.name) for check in checks)
    lines = []
    for check in checks:
        status = "OK" if check.ok else "MISSING"
        marker = "required" if check.required else "optional"
        lines.append(f"{check.name:<{name_width}}  {status:<7}  {marker:<8}  {check.detail}")
    return "\n".join(lines)


def required_failures(checks: list[EnvCheck]) -> list[EnvCheck]:
    return [check for check in checks if check.required and not check.ok]


def ensure_file_parent(path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)

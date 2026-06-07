from pathlib import Path

from gaussian_tour.convert import build_sog_convert_command, count_gaussians_from_ply


def test_build_sog_convert_command() -> None:
    command = build_sog_convert_command(Path("scene.ply"), Path("scene.sog"))

    assert command == [
        "npx",
        "--yes",
        "@playcanvas/splat-transform",
        "scene.ply",
        "scene.sog",
    ]


def test_count_gaussians_from_ply(tmp_path: Path) -> None:
    ply = tmp_path / "scene.ply"
    ply.write_text(
        "\n".join(
            [
                "ply",
                "format ascii 1.0",
                "element vertex 42",
                "property float x",
                "end_header",
            ]
        ),
        encoding="utf-8",
    )

    assert count_gaussians_from_ply(ply) == 42

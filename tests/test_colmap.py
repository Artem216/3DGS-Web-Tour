from pathlib import Path

from gaussian_tour.colmap import (
    build_colmap_commands,
    make_colmap_paths,
    parse_camera_poses,
    parse_colmap_text_counts,
    prepare_nerfstudio_colmap_layout,
    select_sparse_model,
)


FIXTURE = Path(__file__).parent / "fixtures" / "colmap_text"


def test_colmap_command_shape() -> None:
    paths = make_colmap_paths(Path("work"))
    commands = build_colmap_commands(Path("work/frames"), paths)

    assert commands[0][:2] == ["colmap", "feature_extractor"]
    assert commands[1][:2] == ["colmap", "sequential_matcher"]
    assert commands[2][:2] == ["colmap", "mapper"]
    assert commands[3][:2] == ["colmap", "image_undistorter"]
    assert commands[4][:2] == ["colmap", "model_converter"]


def test_parse_colmap_text_counts() -> None:
    registered_frames, sparse_points = parse_colmap_text_counts(FIXTURE)

    assert registered_frames == 3
    assert sparse_points == 3


def test_parse_colmap_text_counts_ignores_points2d_lines(tmp_path: Path) -> None:
    model = tmp_path / "model"
    model.mkdir()
    (model / "images.txt").write_text(
        "\n".join(
            [
                "# Image list",
                "1 1 0 0 0 0 0 0 1 frame_000001.jpg",
                "10.0 20.0 1 30.0 40.0 2",
                "2 1 0 0 0 1 0 0 1 frame_000002.jpg",
                "12.0 22.0 3 32.0 42.0 4",
            ]
        ),
        encoding="utf-8",
    )
    (model / "points3D.txt").write_text("", encoding="utf-8")

    registered_frames, sparse_points = parse_colmap_text_counts(model)

    assert registered_frames == 2
    assert sparse_points == 0


def test_parse_camera_poses() -> None:
    poses = parse_camera_poses(FIXTURE / "images.txt")

    assert [pose.name for pose in poses] == [
        "frame_000001.jpg",
        "frame_000002.jpg",
        "frame_000003.jpg",
    ]
    assert poses[0].position == (-0.0, -0.0, -0.0)
    assert poses[1].position == (-1.0, -0.0, -0.0)


def test_select_sparse_model_uses_largest_images_bin(tmp_path: Path) -> None:
    paths = make_colmap_paths(tmp_path / "work")
    small = paths.sparse / "0"
    large = paths.sparse / "1"
    small.mkdir(parents=True)
    large.mkdir(parents=True)
    (small / "images.bin").write_bytes(b"1")
    (large / "images.bin").write_bytes(b"123")

    assert select_sparse_model(paths) == large


def test_prepare_nerfstudio_colmap_layout(tmp_path: Path) -> None:
    undistorted = tmp_path / "undistorted"
    sparse = undistorted / "sparse"
    sparse.mkdir(parents=True)
    (sparse / "cameras.bin").write_bytes(b"camera")
    (sparse / "images.bin").write_bytes(b"images")
    (sparse / "points3D.bin").write_bytes(b"points")

    prepare_nerfstudio_colmap_layout(undistorted)

    assert (undistorted / "colmap" / "sparse" / "0" / "cameras.bin").read_bytes() == b"camera"
    assert (undistorted / "colmap" / "sparse" / "0" / "images.bin").read_bytes() == b"images"

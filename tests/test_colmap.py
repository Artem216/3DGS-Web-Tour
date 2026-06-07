from pathlib import Path

from gaussian_tour.colmap import build_colmap_commands, make_colmap_paths, parse_camera_poses, parse_colmap_text_counts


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


def test_parse_camera_poses() -> None:
    poses = parse_camera_poses(FIXTURE / "images.txt")

    assert [pose.name for pose in poses] == [
        "frame_000001.jpg",
        "frame_000002.jpg",
        "frame_000003.jpg",
    ]
    assert poses[0].position == (-0.0, -0.0, -0.0)
    assert poses[1].position == (-1.0, -0.0, -0.0)

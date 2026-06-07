from pathlib import Path

from gaussian_tour.ffmpeg import build_extract_frames_command


def test_build_extract_frames_command() -> None:
    command = build_extract_frames_command(
        Path("data/input/room.mp4"),
        Path("work/frames"),
        fps=2,
        max_frames=250,
    )

    assert command == [
        "ffmpeg",
        "-hide_banner",
        "-y",
        "-i",
        "data/input/room.mp4",
        "-vf",
        "fps=2",
        "-frames:v",
        "250",
        "work/frames/frame_%06d.jpg",
    ]

import struct
from pathlib import Path

from gaussian_tour.training import choose_downscale_factor, read_image_size


def test_choose_downscale_factor() -> None:
    assert choose_downscale_factor(3840, 2160) == 4
    assert choose_downscale_factor(1600, 900) == 1


def test_read_png_size(tmp_path: Path) -> None:
    image = tmp_path / "image.png"
    image.write_bytes(b"\x89PNG\r\n\x1a\n" + b"\x00\x00\x00\rIHDR" + struct.pack(">II", 320, 240))

    assert read_image_size(image) == (320, 240)

"""Smoke tests: run with `python -m pytest tests/` or plain python."""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from PIL import Image

from pixel_pipeline import downsample as ds
from pixel_pipeline import gates, palette as pal, sprite as spr


def solid(w, h, color):
    return Image.new("RGB", (w, h), color)


def test_box_downsample_size():
    out = ds.box_downsample(solid(300, 200, (10, 20, 30)), 30, 20)
    assert out.size == (30, 20)


def test_mode_downsample_picks_majority():
    im = solid(10, 10, (255, 0, 0))
    for x in range(3):
        for y in range(10):
            im.putpixel((x, y), (0, 0, 255))
    out = ds.mode_downsample(im, 1, 1)
    assert out.getpixel((0, 0)) == (255, 0, 0)


def test_shared_palette_limits_colors():
    refs = [solid(20, 20, (200, 50, 50)), solid(20, 20, (50, 50, 200))]
    palette_img = pal.build_palette(refs, colors=8)
    assert len(pal.palette_colors(palette_img)) <= 8
    noisy = Image.new("RGB", (20, 20))
    for x in range(20):
        for y in range(20):
            noisy.putpixel((x, y), (x * 12 % 256, y * 12 % 256, 128))
    out = pal.apply_palette(noisy, palette_img)
    assert gates.check_palette_size(out, 8)


def test_sprite_keying_and_gates():
    im = Image.new("RGB", (100, 100), (255, 0, 255))
    for x in range(30, 70):
        for y in range(20, 90):
            im.putpixel((x, y), (250, 200, 90))
    keyed = spr.key_hue_band(im, 290, 330)
    small = spr.downsample_rgba(keyed, target_h=35)
    assert small.height == 35
    canvas = spr.place_on_canvas(small, 64, 64, baseline_y=60, center_x=32)
    result = gates.run_gates(canvas, baseline_y=60, target_h=35)
    assert result["binary_alpha"]
    assert result["baseline"]
    assert result["height_band"]


def test_shift_region_breath():
    im = Image.new("RGBA", (10, 10), (0, 0, 0, 0))
    for x in range(3, 7):
        for y in range(2, 9):
            im.putpixel((x, y), (255, 255, 255, 255))
    moved = spr.shift_region(im, 0, 5, 0, -1)
    assert moved.getpixel((4, 1))[3] == 255      # upper body rose
    assert moved.getpixel((4, 5))[3] == 255      # seam filled, no gap


if __name__ == "__main__":
    for name, fn in sorted(globals().items()):
        if name.startswith("test_"):
            fn()
            print("PASS", name)

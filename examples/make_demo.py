"""Generate a synthetic demo scene and run the full pipeline on it.

No external assets needed: the "source art" is drawn programmatically
(a gradient sky, hills, a house, a tree, and a simple character blob on a
magenta backdrop), then processed exactly like real production input:

1. background -> logical-pixel downsample + shared palette + NEAREST upscale
2. character  -> hue-band keying + fringe-free downsample + palette + gates
3. a before/after contact sheet for eyeballing

Usage: python examples/make_demo.py [output-dir]
"""
import os
import random
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from PIL import Image, ImageDraw, ImageFilter

from pixel_pipeline import downsample as ds
from pixel_pipeline import gates, palette as pal, sprite as spr
from pixel_pipeline.contact import contact_sheet


def make_background(w=800, h=600):
    im = Image.new("RGB", (w, h))
    d = ImageDraw.Draw(im)
    for y in range(h):  # sky gradient
        t = y / h
        d.line([(0, y), (w, y)], fill=(int(135 + 90 * t), int(190 + 40 * t), int(235 - 60 * t)))
    d.ellipse([w * 0.62, h * 0.06, w * 0.82, h * 0.20], fill=(255, 230, 140))  # sun
    d.ellipse([-w * 0.3, h * 0.55, w * 0.7, h * 1.05], fill=(120, 190, 110))   # hill L
    d.ellipse([w * 0.35, h * 0.62, w * 1.3, h * 1.1], fill=(95, 170, 95))      # hill R
    d.rectangle([w * 0.38, h * 0.52, w * 0.62, h * 0.72], fill=(240, 225, 200))  # house
    d.polygon([(w * 0.34, h * 0.52), (w * 0.5, h * 0.40), (w * 0.66, h * 0.52)], fill=(180, 90, 70))
    d.rectangle([w * 0.46, h * 0.60, w * 0.54, h * 0.72], fill=(120, 80, 50))
    d.rectangle([w * 0.14, h * 0.58, w * 0.19, h * 0.74], fill=(110, 75, 45))   # tree trunk
    d.ellipse([w * 0.04, h * 0.42, w * 0.30, h * 0.62], fill=(70, 150, 80))
    rng = random.Random(7)
    for _ in range(900):  # grass speckle so downsampling has texture to chew on
        x, y = rng.randrange(w), rng.randrange(int(h * 0.68), h)
        d.point((x, y), fill=(rng.randrange(60, 130), rng.randrange(140, 200), rng.randrange(60, 110)))
    return im.filter(ImageFilter.GaussianBlur(1.2))  # soften edges like a render


def make_character(w=600, h=600):
    im = Image.new("RGB", (w, h), (255, 0, 255))  # magenta backdrop
    d = ImageDraw.Draw(im)
    d.ellipse([w * 0.25, h * 0.18, w * 0.75, h * 0.62], fill=(250, 200, 90))   # round body
    d.ellipse([w * 0.38, h * 0.34, w * 0.47, h * 0.46], fill=(40, 35, 30))     # eye L
    d.ellipse([w * 0.53, h * 0.34, w * 0.62, h * 0.46], fill=(40, 35, 30))     # eye R
    d.polygon([(w * 0.47, h * 0.47), (w * 0.53, h * 0.47), (w * 0.5, h * 0.53)], fill=(240, 140, 60))
    d.ellipse([w * 0.30, h * 0.58, w * 0.45, h * 0.68], fill=(235, 120, 60))   # foot L
    d.ellipse([w * 0.55, h * 0.58, w * 0.70, h * 0.68], fill=(235, 120, 60))   # foot R
    return im.filter(ImageFilter.GaussianBlur(1.0))


def main(out_dir):
    os.makedirs(out_dir, exist_ok=True)
    bg_src = make_background()
    char_src = make_character()
    bg_src.save(os.path.join(out_dir, "bg-source.png"))
    char_src.save(os.path.join(out_dir, "char-source.png"))

    # 1) background: logical downsample (mode keeps flat regions crisp)
    logical = ds.to_logical(os.path.join(out_dir, "bg-source.png"), 160, 120, method="mode")
    # 2) character: hue-key the magenta, downsample to 48px tall
    keyed = spr.key_hue_band(char_src, 290, 330)
    char_small = spr.downsample_rgba(keyed, target_h=48)

    # 3) one shared palette for both, character weighted x2 (identity colors)
    flat_char = Image.new("RGB", char_small.size, (128, 128, 128))
    flat_char.paste(char_small, (0, 0), char_small)
    palette_img = pal.build_palette(
        [logical, flat_char.resize(logical.size, Image.NEAREST)],
        colors=32, weights=[1, 2])
    palette_img.save(os.path.join(out_dir, "palette.png"))

    bg_final = pal.apply_palette(logical, palette_img)
    bg_big = ds.upscale_nearest(bg_final, 640, 480)
    bg_big.save(os.path.join(out_dir, "bg-pixel.png"))

    char_final = pal.apply_palette(char_small, palette_img)
    char_final = spr.place_on_canvas(char_final, 64, 64, baseline_y=60, center_x=32)
    char_final.save(os.path.join(out_dir, "char-pixel.png"))
    print("gates:", gates.run_gates(char_final, baseline_y=60, target_h=48, max_colors=32))

    # 4) composite + contact sheet
    comp = bg_big.convert("RGBA")
    c = char_final.resize((char_final.width * 4, char_final.height * 4), Image.NEAREST)
    comp.alpha_composite(c, (320 - c.width // 2, 440 - c.height))
    comp.convert("RGB").save(os.path.join(out_dir, "composite.png"))

    sheet = contact_sheet([
        ("source", [os.path.join(out_dir, "bg-source.png")]),
        ("pixel", [os.path.join(out_dir, "composite.png")]),
    ], cell_w=320, cell_h=240)
    sheet.save(os.path.join(out_dir, "contact-sheet.png"))
    print(f"demo written to {out_dir}")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "demo-out")

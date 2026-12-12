"""Regenerate docs/social-preview.png (1280x640) and docs/demo.png.

Both images are 100% procedurally synthesized with PIL: the scene and the
character come from examples/make_demo.py (gradient sky, hills, a house, a
tree, a round blob character on a magenta backdrop) and are processed by
this package's own pipeline. No external or third-party artwork is used.

Usage: python scripts/make_social_preview.py
"""
import os
import sys

ROOT = os.path.join(os.path.dirname(__file__), "..")
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "examples"))

from PIL import Image, ImageDraw, ImageFont

import make_demo
from pixel_pipeline import downsample as ds
from pixel_pipeline import palette as pal, sprite as spr
from pixel_pipeline.contact import contact_sheet


def build_assets():
    """Run the demo pipeline in memory; return (source, composite)."""
    bg_src = make_demo.make_background()          # 800x600 synthetic scene
    char_src = make_demo.make_character()          # blob on magenta
    logical = ds.mode_downsample(bg_src, 160, 120)
    keyed = spr.key_hue_band(char_src, 290, 330)
    char_small = spr.downsample_rgba(keyed, target_h=48)
    flat_char = Image.new("RGB", char_small.size, (128, 128, 128))
    flat_char.paste(char_small, (0, 0), char_small)
    palette_img = pal.build_palette(
        [logical, flat_char.resize(logical.size, Image.NEAREST)],
        colors=32, weights=[1, 2])
    bg_big = ds.upscale_nearest(pal.apply_palette(logical, palette_img), 640, 480)
    char_final = pal.apply_palette(char_small, palette_img)
    char_final = spr.place_on_canvas(char_final, 64, 64, baseline_y=60, center_x=32)
    comp = bg_big.convert("RGBA")
    c = char_final.resize((char_final.width * 4, char_final.height * 4), Image.NEAREST)
    comp.alpha_composite(c, (320 - c.width // 2, 440 - c.height))
    return bg_src, comp.convert("RGB")


def font(size):
    for path in ("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
                 "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"):
        if os.path.exists(path):
            return ImageFont.truetype(path, size)
    return ImageFont.load_default()


def main():
    docs = os.path.join(ROOT, "docs")
    os.makedirs(docs, exist_ok=True)
    source, composite = build_assets()

    # docs/demo.png: labeled before/after contact sheet
    tmp_src = os.path.join(docs, ".demo-source-tmp.png")
    tmp_comp = os.path.join(docs, ".demo-composite-tmp.png")
    source.save(tmp_src)
    composite.save(tmp_comp)
    sheet = contact_sheet([("source  ->  pixel-pipeline", [tmp_src, tmp_comp])],
                          cell_w=360, cell_h=270)
    sheet.save(os.path.join(docs, "demo.png"))
    os.remove(tmp_src)
    os.remove(tmp_comp)

    # docs/social-preview.png: 1280x640, dark card + composite on the right
    card = Image.new("RGB", (1280, 640), (22, 24, 30))
    d = ImageDraw.Draw(card)
    d.text((80, 200), "pixel-pipeline", font=font(72), fill=(240, 240, 240))
    d.text((84, 310), "AI art -> clean pixel assets", font=font(34), fill=(170, 180, 200))
    d.text((84, 370), "downsample - shared palette", font=font(26), fill=(140, 150, 170))
    d.text((84, 412), "fringe-free sprites - gates", font=font(26), fill=(140, 150, 170))
    art = composite.resize((480, 360), Image.NEAREST)
    card.paste(art, (720, 140))
    card.save(os.path.join(docs, "social-preview.png"))
    print("wrote docs/demo.png and docs/social-preview.png (synthetic, no external assets)")


if __name__ == "__main__":
    main()

"""Sprite processing: alpha keying, fringe-free downsampling, canvas placement.

The core trick for clean pixel sprites from high-res (often AI-generated)
sources:

1. Key out the background (corner-color keying, or hue-band keying when the
   background color also appears inside the subject).
2. Downsample with premultiplied-style compositing over mid-grey, so edge
   colors bleed inward instead of producing a white fringe.
3. Binarize alpha at a threshold, so every pixel is either fully opaque or
   fully transparent — no semi-transparent halo.
4. Place on a fixed logical canvas with a locked feet baseline, so frames
   in an animation set never drift.
"""
import colorsys

from PIL import Image


def key_corner_color(im, tolerance=60):
    """Make pixels close to the top-left corner color transparent."""
    if im.mode == "RGBA" and im.getchannel("A").getextrema()[0] < 250:
        return im
    im = im.convert("RGB")
    corner = im.getpixel((2, 2))
    px = im.load()
    w, h = im.size
    out = Image.new("RGBA", (w, h))
    op = out.load()
    for y in range(h):
        for x in range(w):
            r, g, b = px[x, y]
            d = abs(r - corner[0]) + abs(g - corner[1]) + abs(b - corner[2])
            op[x, y] = (r, g, b, 0 if d < tolerance else 255)
    return out


def key_hue_band(im, hue_min, hue_max, min_saturation=0.25):
    """Make pixels whose hue falls in [hue_min, hue_max] (degrees) transparent.

    Useful when the background is a saturated color (e.g. a magenta backdrop,
    hue ~300) that also appears in desaturated form inside the subject.
    The band may wrap around 360 (e.g. hue_min=340, hue_max=20).
    """
    im = im.convert("RGBA")
    px = im.load()
    w, h = im.size
    out = Image.new("RGBA", (w, h))
    op = out.load()
    for y in range(h):
        for x in range(w):
            r, g, b, a = px[x, y]
            hue, sat, _ = colorsys.rgb_to_hsv(r / 255, g / 255, b / 255)
            deg = hue * 360
            in_band = (hue_min <= deg <= hue_max) if hue_min <= hue_max else (deg >= hue_min or deg <= hue_max)
            op[x, y] = (r, g, b, 0 if (in_band and sat >= min_saturation) else a)
    return out


def downsample_rgba(im, scale=None, target_h=None, alpha_threshold=110):
    """Fringe-free RGBA downsample: grey-composite + BOX + binary alpha.

    Give either ``scale`` (0..1) or ``target_h`` (desired logical height).
    """
    bb = im.getbbox()
    if not bb:
        raise ValueError("empty image (no opaque pixels)")
    im = im.crop(bb)
    if target_h:
        w = max(1, round(im.width * target_h / im.height))
        h = target_h
    else:
        scale = scale or 0.25
        w = max(1, round(im.width * scale))
        h = max(1, round(im.height * scale))
    bg = Image.new("RGBA", im.size, (128, 128, 128, 255))
    bg.alpha_composite(im)
    rgb = bg.convert("RGB").resize((w, h), Image.BOX)
    al = im.split()[3].resize((w, h), Image.BOX).point(
        lambda v: 255 if v >= alpha_threshold else 0)
    out = rgb.convert("RGBA")
    out.putalpha(al)
    return out.crop(out.getbbox())


def place_on_canvas(sprite, canvas_w, canvas_h, baseline_y, center_x):
    """Place ``sprite`` so its feet sit on ``baseline_y`` and center on ``center_x``."""
    canvas = Image.new("RGBA", (canvas_w, canvas_h), (0, 0, 0, 0))
    x = center_x - sprite.width // 2
    y = baseline_y - sprite.height + 1
    canvas.alpha_composite(sprite, (x, y))
    return canvas


def shift_region(im, y0, y1, dx, dy):
    """Move the horizontal band [y0, y1) by (dx, dy); vacated area is cleared.

    A cheap procedural-animation helper: shifting the upper body band by
    (0, -1) makes a breathing frame; shifting it by (1, 0) makes a walk sway.
    When shifting up, the seam rows are filled from the row just below the
    band so no transparent gap opens at the joint.
    """
    w, h = im.size
    band = im.crop((0, y0, w, y1))
    out = im.copy()
    out.paste(Image.new("RGBA", (w, y1 - y0), (0, 0, 0, 0)), (0, y0))
    out.alpha_composite(band, (dx, y0 + dy))
    if dy < 0 and y1 < h:
        row = im.crop((0, y1, w, y1 + 1))
        for gy in range(y1 + dy, y1):
            out.alpha_composite(row, (0, gy))
    return out

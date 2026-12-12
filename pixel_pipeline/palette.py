"""Shared-palette quantization.

Build one median-cut palette from a set of reference images and apply it to
every asset in a batch, so backgrounds and sprites share the same color
language instead of drifting apart.

References can be weighted: repeating an image in the strip makes its colors
more likely to survive quantization. Weight identity-critical sprites (a
character's signature colors) higher than backgrounds.
"""
from PIL import Image


def build_palette(images, colors=128, weights=None):
    """Build a median-cut palette image from reference images.

    ``images`` are PIL images (any size; they are normalized to the first
    image's size). ``weights`` optionally repeats images in the sampling
    strip. Returns a palette-mode PIL image usable with
    ``Image.quantize(palette=...)``.
    """
    if not images:
        raise ValueError("need at least one reference image")
    weights = weights or [1] * len(images)
    ref_w, ref_h = images[0].size
    parts = []
    for im, wgt in zip(images, weights):
        rgb = im.convert("RGB")
        if rgb.size != (ref_w, ref_h):
            rgb = rgb.resize((ref_w, ref_h), Image.BOX)
        parts.extend([rgb] * max(1, int(wgt)))
    strip = Image.new("RGB", (ref_w * len(parts), ref_h))
    for i, p in enumerate(parts):
        strip.paste(p, (ref_w * i, 0))
    return strip.quantize(colors=colors, method=Image.MEDIANCUT)


def apply_palette(im, palette_img, dither=False):
    """Quantize ``im`` to ``palette_img``. Alpha channel is preserved."""
    dither_mode = Image.FLOYDSTEINBERG if dither else Image.NONE
    if im.mode == "RGBA":
        alpha = im.getchannel("A")
        q = im.convert("RGB").quantize(palette=palette_img, dither=dither_mode)
        out = q.convert("RGBA")
        out.putalpha(alpha)
        return out
    return im.convert("RGB").quantize(palette=palette_img, dither=dither_mode).convert("RGB")


def palette_colors(palette_img):
    """Return the list of (r, g, b) colors actually present in a palette image."""
    raw = palette_img.getpalette()
    used = {idx for idx in palette_img.getdata()}
    return [tuple(raw[i * 3:i * 3 + 3]) for i in sorted(used)]

"""Logical-pixel downsampling: turn a high-res image into a clean pixel grid.

Two strategies are provided:

- ``box_downsample``: area-average (BOX) resize followed by an optional
  median de-speckle pass that removes isolated anti-aliasing noise pixels.
  Fast and smooth; good for backgrounds.
- ``mode_downsample``: each output pixel takes the most common color in its
  source block. Slower, but preserves flat color regions and hard edges;
  good for sprites and AI-generated "fake pixel art" that needs its grid
  recovered.
"""
from collections import Counter

from PIL import Image, ImageFilter


def fit_aspect(im, target_w, target_h):
    """Center-crop ``im`` to the target aspect ratio, then resize to target."""
    w, h = im.size
    scale = max(target_w / w, target_h / h)
    im = im.resize((round(w * scale), round(h * scale)), Image.LANCZOS)
    x = (im.width - target_w) // 2
    y = (im.height - target_h) // 2
    return im.crop((x, y, x + target_w, y + target_h))


def box_downsample(im, logical_w, logical_h, despeckle=True):
    """Area-average downsample to the logical pixel grid."""
    logical = im.resize((logical_w, logical_h), Image.BOX)
    if despeckle:
        logical = logical.filter(ImageFilter.MedianFilter(3))
    return logical


def mode_downsample(im, logical_w, logical_h):
    """Most-common-color downsample to the logical pixel grid.

    Works on RGB or RGBA images. For RGBA, fully transparent pixels are
    ignored when voting unless the whole block is transparent.
    """
    im = im.convert("RGBA") if im.mode == "RGBA" else im.convert("RGB")
    w, h = im.size
    px = im.load()
    out = Image.new(im.mode, (logical_w, logical_h))
    op = out.load()
    for oy in range(logical_h):
        y0 = oy * h // logical_h
        y1 = max(y0 + 1, (oy + 1) * h // logical_h)
        for ox in range(logical_w):
            x0 = ox * w // logical_w
            x1 = max(x0 + 1, (ox + 1) * w // logical_w)
            votes = Counter()
            for y in range(y0, y1):
                for x in range(x0, x1):
                    c = px[x, y]
                    if im.mode == "RGBA" and c[3] == 0:
                        continue
                    votes[c] += 1
            if votes:
                op[ox, oy] = votes.most_common(1)[0][0]
            else:
                op[ox, oy] = (0, 0, 0, 0) if im.mode == "RGBA" else (0, 0, 0)
    return out


def upscale_nearest(im, target_w, target_h):
    """Upscale a logical-pixel image with nearest-neighbor (keeps hard pixels)."""
    return im.resize((target_w, target_h), Image.NEAREST)


def to_logical(path, logical_w, logical_h, target=None, method="box", despeckle=True):
    """Load an image and reduce it to the logical pixel grid.

    ``target`` is an optional (w, h) display size: the image is first
    center-cropped/resized to that aspect, then downsampled.
    """
    im = Image.open(path).convert("RGB")
    if target:
        im = fit_aspect(im, target[0], target[1])
    if method == "mode":
        return mode_downsample(im, logical_w, logical_h)
    return box_downsample(im, logical_w, logical_h, despeckle=despeckle)

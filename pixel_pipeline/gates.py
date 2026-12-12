"""Quality gates for pixel assets.

Small, mechanical checks that catch the defects eyeballs miss at 3 a.m.:
feet drifting off the baseline, semi-transparent fringe pixels, a sprite
that came out 2 px taller than its siblings, palette drift.
"""
from PIL import Image


def alpha_bbox(im):
    return im.getchannel("A").getbbox()


def check_baseline(im, baseline_y):
    """True when the lowest opaque row sits exactly on ``baseline_y``."""
    bb = alpha_bbox(im)
    return bool(bb) and bb[3] - 1 == baseline_y


def check_binary_alpha(im):
    """True when alpha contains only 0 and 255 (no fringe)."""
    return sorted(set(im.getchannel("A").getdata())) == [0, 255]


def check_height_band(im, target_h, tolerance=2, side_slack=3):
    """Height gate: center column must reach the band, sides may fall short.

    A character's head top is usually near the horizontal center; props or
    hair at the sides legitimately sit a few pixels lower. So the center
    third of columns must reach ``target_h ± tolerance``, while side
    columns are allowed ``side_slack`` extra pixels of shortfall.
    """
    bb = alpha_bbox(im)
    if not bb:
        return False
    height = bb[3] - bb[1]
    if abs(height - target_h) > tolerance + side_slack:
        return False
    alpha = im.getchannel("A")
    w = im.width
    cx0, cx1 = w // 3, 2 * w // 3
    center_top = None
    for x in range(cx0, cx1):
        col = alpha.crop((x, 0, x + 1, im.height))
        cbb = col.getbbox()
        if cbb:
            center_top = cbb[1] if center_top is None else min(center_top, cbb[1])
    if center_top is None:
        return False
    center_height = bb[3] - center_top
    return abs(center_height - target_h) <= tolerance


def check_palette_size(im, max_colors):
    """True when the image uses at most ``max_colors`` distinct RGB colors."""
    colors = im.convert("RGB").getcolors(maxcolors=max_colors + 1)
    return colors is not None and len(colors) <= max_colors


def run_gates(im, baseline_y=None, target_h=None, max_colors=None):
    """Run the configured gates; returns a dict of gate name -> bool."""
    results = {"binary_alpha": check_binary_alpha(im)}
    if baseline_y is not None:
        results["baseline"] = check_baseline(im, baseline_y)
    if target_h is not None:
        results["height_band"] = check_height_band(im, target_h)
    if max_colors is not None:
        results["palette_size"] = check_palette_size(im, max_colors)
    results["all_pass"] = all(results.values())
    return results

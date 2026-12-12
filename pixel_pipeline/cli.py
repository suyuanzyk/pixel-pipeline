"""Command-line interface: python -m pixel_pipeline <command> ..."""
import argparse
import json
import os
import sys

from PIL import Image

from . import downsample as ds
from . import gates
from . import palette as pal
from . import sprite as spr


def cmd_downsample(args):
    logical = ds.to_logical(args.input, args.width, args.height,
                            target=(args.target_w, args.target_h) if args.target_w else None,
                            method=args.method, despeckle=not args.no_despeckle)
    logical.save(args.output)
    print(f"{args.output}: {logical.width}x{logical.height}")
    if args.upscale:
        big = ds.upscale_nearest(logical, args.upscale[0], args.upscale[1])
        root, ext = os.path.splitext(args.output)
        big_path = f"{root}-x{args.upscale[0] // args.width}{ext}"
        big.save(big_path)
        print(f"{big_path}: {big.width}x{big.height}")


def cmd_palette(args):
    refs = [Image.open(p) for p in args.refs]
    palette_img = pal.build_palette(refs, colors=args.colors, weights=args.weights)
    palette_img.save(args.palette_out)
    print(f"palette: {len(pal.palette_colors(palette_img))} colors -> {args.palette_out}")
    for path in args.apply or []:
        im = Image.open(path)
        out = pal.apply_palette(im, palette_img, dither=args.dither)
        root, ext = os.path.splitext(path)
        out_path = f"{root}-pal{ext}"
        out.save(out_path)
        print(f"{out_path}")


def cmd_sprite(args):
    im = Image.open(args.input)
    if args.hue_key:
        im = spr.key_hue_band(im, args.hue_key[0], args.hue_key[1])
    else:
        im = spr.key_corner_color(im, tolerance=args.tolerance)
    small = spr.downsample_rgba(im, scale=args.scale, target_h=args.height,
                                alpha_threshold=args.alpha_threshold)
    if args.palette:
        palette_img = Image.open(args.palette)
        small = pal.apply_palette(small, palette_img)
    if args.canvas:
        cw, ch, baseline, cx = args.canvas
        small = spr.place_on_canvas(small, cw, ch, baseline, cx)
    small.save(args.output, optimize=True)
    report = gates.run_gates(
        small,
        baseline_y=args.canvas[2] if args.canvas else None,
        target_h=args.height,
        max_colors=args.max_colors,
    )
    report.update({"output": args.output, "bbox": gates.alpha_bbox(small)})
    print(json.dumps(report, ensure_ascii=False))
    if not report["all_pass"]:
        sys.exit(1)


def main(argv=None):
    parser = argparse.ArgumentParser(prog="pixel-pipeline")
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("downsample", help="reduce an image to a logical pixel grid")
    p.add_argument("input")
    p.add_argument("output")
    p.add_argument("--width", type=int, required=True)
    p.add_argument("--height", type=int, required=True)
    p.add_argument("--method", choices=["box", "mode"], default="box")
    p.add_argument("--no-despeckle", action="store_true")
    p.add_argument("--target-w", type=int)
    p.add_argument("--target-h", type=int)
    p.add_argument("--upscale", type=int, nargs=2, metavar=("W", "H"))
    p.set_defaults(func=cmd_downsample)

    p = sub.add_parser("palette", help="build a shared palette and optionally apply it")
    p.add_argument("refs", nargs="+")
    p.add_argument("--colors", type=int, default=128)
    p.add_argument("--weights", type=int, nargs="*")
    p.add_argument("--palette-out", default="palette.png")
    p.add_argument("--apply", nargs="*")
    p.add_argument("--dither", action="store_true")
    p.set_defaults(func=cmd_palette)

    p = sub.add_parser("sprite", help="key, downsample, place and gate-check a sprite")
    p.add_argument("input")
    p.add_argument("output")
    p.add_argument("--scale", type=float)
    p.add_argument("--height", type=int, help="target logical height")
    p.add_argument("--tolerance", type=int, default=60)
    p.add_argument("--hue-key", type=float, nargs=2, metavar=("MIN", "MAX"))
    p.add_argument("--alpha-threshold", type=int, default=110)
    p.add_argument("--palette")
    p.add_argument("--canvas", type=int, nargs=4, metavar=("W", "H", "BASELINE", "CX"))
    p.add_argument("--max-colors", type=int)
    p.set_defaults(func=cmd_sprite)

    args = parser.parse_args(argv)
    args.func(args)


if __name__ == "__main__":
    main()

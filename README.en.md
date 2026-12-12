# pixel-pipeline

**Turn high-res (especially AI-generated) artwork into clean pixel assets.**

[中文 README](README.md)

AI-generated "pixel art" is usually fake pixels: misaligned grids, anti-aliasing noise on every edge, a different palette per image, and a white fringe around every cut-out character. pixel-pipeline is a small set of production-tested tools that clean such images into assets you can ship:

- **Logical-pixel downsampling** — BOX area-average with median de-speckle, or majority-vote (mode) downsampling that preserves flat regions and hard edges
- **Shared palettes** — median-cut quantization over a strip of reference images, so backgrounds and sprites share one color language; identity-critical sprites can be weighted so their signature colors survive
- **Fringe-free sprites** — corner-color or hue-band keying, grey-composited downsampling, binary alpha: no white halo, no semi-transparent edges
- **Baseline-locked canvases** — feet pinned to a fixed baseline, center-aligned, so animation frames never drift
- **Mechanical gates** — baseline, height band, binary alpha, palette size; JSON output, non-zero exit on failure, CI-friendly
- **Contact sheets** — labeled side-by-side grids for visual review

![demo](docs/demo.png)

## Quick start

```bash
pip install Pillow
git clone https://github.com/suyuanzyk/pixel-pipeline.git
cd pixel-pipeline
python examples/make_demo.py demo-out   # synthetic art through the full pipeline
```

Process your own assets:

```bash
# Background: reduce to a 160x120 logical grid, plus an upscale preview
python -m pixel_pipeline.cli downsample bg.png bg-logical.png --width 160 --height 120 --method mode --upscale 640 480

# Shared palette: build 32 colors from references and apply to a batch
python -m pixel_pipeline.cli palette ref1.png ref2.png --colors 32 --apply a.png b.png

# Sprite: hue-key a magenta backdrop, 48px tall, baseline-locked, gate-checked
python -m pixel_pipeline.cli sprite char.png char-pixel.png --hue-key 290 330 --height 48 --canvas 64 64 60 32
```

## Why not a pixelate filter?

A pixelate filter does one thing: blur, then upscale. It does not solve the problems that actually hurt in production:

| Problem | Filter | pixel-pipeline |
|---|---|---|
| Fake pixel grids in AI art | keeps the noise | mode downsampling rebuilds the grid |
| Palette drift across a batch | per-image quantization | one shared palette, weighted references |
| White fringe / fuzzy alpha | untouched | grey compositing + binary alpha |
| Feet drifting between frames | untouched | baseline locking + gate assertions |
| Review by eyeball only | eyeball only | gate JSON + contact sheets |

## Modules

1. `downsample` — logical-pixel downsampling (BOX / mode) and nearest-neighbor upscale
2. `palette` — shared median-cut palette building (weighted) and application
3. `sprite` — corner/hue keying, fringe-free downsampling, canvas placement, band-shift animation helper
4. `gates` — baseline / height-band / binary-alpha / palette-size checks
5. `contact` — labeled comparison sheets
6. `cli` — command-line entry for all of the above

## Example

`examples/make_demo.py` needs no external assets: it synthesizes a scene and a character (on a magenta backdrop), runs the full pipeline, and writes the source, pixel version, composite, and a contact sheet. Run it first — 30 seconds to understand the whole tool.

## Tests

```bash
python tests/test_pipeline.py
```

## License

MIT. The procedurally generated demo images may be used freely; this repository contains no third-party artwork.

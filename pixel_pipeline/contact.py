"""Contact sheets: side-by-side comparison grids for visual review."""
from PIL import Image, ImageDraw


def contact_sheet(rows, cell_w=360, cell_h=640, label_h=34, pad=12,
                  bg=(245, 240, 230), fg=(60, 45, 30), font=None):
    """Build a labeled grid from ``rows``.

    ``rows`` is a list of (row_label, [image paths]) and column titles come
    from the first row's file stems unless ``titles`` are passed via the
    module-level helper below. Images are nearest-neighbor scaled into
    cells so pixel structure stays readable.
    """
    cols = max(len(paths) for _, paths in rows)
    width = pad + cols * (cell_w + pad)
    height = pad + len(rows) * (cell_h + label_h + pad)
    sheet = Image.new("RGB", (width, height), bg)
    draw = ImageDraw.Draw(sheet)
    for r, (label, paths) in enumerate(rows):
        y0 = pad + r * (cell_h + label_h + pad)
        for i, p in enumerate(paths):
            x = pad + i * (cell_w + pad)
            im = Image.open(p).convert("RGB").resize((cell_w, cell_h), Image.NEAREST)
            sheet.paste(im, (x, y0))
            draw.text((x + cell_w // 2, y0 + cell_h + label_h // 2), label,
                      fill=fg, font=font, anchor="mm")
    return sheet

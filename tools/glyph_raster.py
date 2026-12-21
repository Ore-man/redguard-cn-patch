#!/usr/bin/env python3
"""Render a single glyph cell in the Redguard UI font format.

This is the generic rasterizer extracted from the UI build workflow.  It
contains no translation data.  Glyph maps and font files are inputs supplied
by the caller.
"""
from __future__ import annotations

from PIL import Image, ImageDraw, ImageFont, ImageChops


def render_glyph_cell(ch, ramp, base_size, cell_w, cell_h, outline_idx=None,
                      stroke=1, font_path=None):
    """Render *ch* into one indexed-palette cell.

    ramp is the four-level fill palette (darkest to lightest) and
    outline_idx (if not None) is the palette index used for a 1-px outline.
    """
    if font_path is None:
        raise ValueError("font_path is required")
    font = ImageFont.truetype(str(font_path), base_size)
    canvas_size = max(80, base_size * 2 + 30)
    fill = Image.new("L", (canvas_size, canvas_size), 0)
    ImageDraw.Draw(fill).text((10, 10), ch, font=font, fill=255)
    outline = None
    if outline_idx is not None:
        outline = Image.new("L", (canvas_size, canvas_size), 0)
        ImageDraw.Draw(outline).text(
            (10, 10), ch, font=font, fill=0, stroke_width=stroke, stroke_fill=255
        )
    union = ImageChops.lighter(fill, outline) if outline is not None else fill
    bbox = union.getbbox()
    if not bbox:
        return bytes(cell_w * cell_h)
    gw, gh = bbox[2] - bbox[0], bbox[3] - bbox[1]
    fill_cell = Image.new("L", (cell_w, cell_h), 0)
    out_cell = Image.new("L", (cell_w, cell_h), 0) if outline is not None else None
    ox = (cell_w - gw) // 2
    oy = (cell_h - gh) // 2
    fill_cell.paste(fill.crop(bbox), (ox, oy))
    if out_cell is not None:
        out_cell.paste(outline.crop(bbox), (ox, oy))
    fpx = fill_cell.load()
    opx = out_cell.load() if out_cell is not None else None
    out = bytearray(cell_w * cell_h)
    for y in range(cell_h):
        for x in range(cell_w):
            a = fpx[x, y]
            if a >= 190:
                v = ramp[0]
            elif a >= 120:
                v = ramp[1]
            elif a >= 60:
                v = ramp[2]
            elif a >= 20:
                v = ramp[3]
            else:
                v = 0
            if v == 0 and opx is not None and opx[x, y] >= 20:
                v = outline_idx
            out[y * cell_w + x] = v
    return bytes(out)

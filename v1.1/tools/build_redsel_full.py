# -*- coding: utf-8 -*-
"""Build v1.1 REDSEL.FNT with the full-text charset.

The only missing glyph in Ma Shan Zheng is U+00B7 MIDDLE DOT.  The v1.0
builder produced a tofu box for it; v1.1 renders it using the font's own
U+2022 bullet glyph (a small centred dot) while keeping the source text at
U+00B7.  No third-party font is mixed in.
"""
from __future__ import annotations

import json
import struct
import sys
import argparse
from pathlib import Path

from _workspace import FONT_DIR, OUT, UI

import fnt_rw as R
from glyph_raster import render_glyph_cell

SRC = UI / "backup" / "before_rtx_ui" / "fonts" / "REDSEL.FNT"
TTF = FONT_DIR / "MaShanZheng-Regular.ttf"
TOP, RAMP, BASE_SIZE, CW, CH, OUTLINE = 5, [81, 112, 116, 119], 18, 20, 21, 195
GLYPH_SUBSTITUTE = {"\u00b7": "\u2022"}  # middle dot -> same font's small bullet


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--charset", type=Path, default=OUT / "full_charset_v1.1.json")
    ap.add_argument("--output", type=Path, default=OUT / "REDSEL.FNT")
    args = ap.parse_args()
    charset = json.loads(args.charset.read_text(encoding="utf-8"))
    DST = args.output
    N = int(charset["N"])
    DISABLED = int(charset["disabled_id"])
    new_ids = {ch: int(v) for ch, v in charset["new_ids"].items()}
    if len(new_ids) != int(charset["new_count"]):
        raise SystemExit("new char map count mismatch")
    _raw, secs = R.load(str(SRC))
    secs = [list(s) for s in secs]
    fh = bytearray(secs[0][1])
    start = struct.unpack_from("<H", fh, 46)[0]
    count = struct.unpack_from("<H", fh, 48)[0]
    print("source count", count, "start", start, "target", N)
    if start != 32:
        raise SystemExit("unexpected character_start")
    gs, used = R.parse_glyphs(secs[2][1], count)
    if len(gs) != count:
        raise SystemExit("FBMP glyph count mismatch")
    while len(gs) < N:
        gs.append([0, 0, 0, 1, 1, b"\x00"])
    used_slots = set()
    for ch, idx in new_ids.items():
        if idx < 224 or idx >= DISABLED:
            raise SystemExit("new slot out of range %r %d" % (ch, idx))
        if idx in used_slots:
            raise SystemExit("duplicate new slot %d" % idx)
        used_slots.add(idx)
        render_ch = GLYPH_SUBSTITUTE.get(ch, ch)
        px = render_glyph_cell(render_ch, RAMP, BASE_SIZE, CW, CH, OUTLINE,
                               font_path=TTF)
        if ch == "\u00b7":
            print("middle-dot glyph rendered using bullet:", idx, "nonzero", sum(1 for b in px if b))
        gs[idx] = [1, 0, TOP, CW, CH, px]
    gs[DISABLED] = [0, 0, 0, 1, 1, b"\x00"]
    holes = [i for i in range(224, DISABLED) if i not in used_slots]
    if holes:
        raise SystemExit("holes in glyph range: %s" % holes[:30])
    struct.pack_into("<H", fh, 48, N)
    secs[0][1] = bytes(fh)
    secs[2] = [b"FBMP", R.build_glyphs(gs)]
    data = R.build_sections([(s[0], s[1]) for s in secs])
    DST.write_bytes(data)
    print("wrote", DST, "size", len(data), "glyphs", len(gs), "chars", len(new_ids),
          "disabled", DISABLED)


if __name__ == "__main__":
    main()

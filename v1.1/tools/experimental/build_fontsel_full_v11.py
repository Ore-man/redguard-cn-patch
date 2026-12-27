# -*- coding: utf-8 -*-
"""Expand a legacy UI/movie font from 224 to the full 2547 glyphs.

Runtime clue: the English movie subtitle line is 456 logical pixels wide and
20 pixels tall.  That matches FONTSEL (FONTNORM has the same width but 18px
height), and FONTSEL is the first of the movie/UI four-font array.
The existing 224 v1.0 glyph slots are preserved byte-for-byte; the 2322 new
glyphs use the same Ma Shan Zheng raster settings as the selected v1.0 font.
"""
from __future__ import annotations

import json
import struct
import sys
import argparse
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from _workspace import FONT_DIR, OUT, UI  # noqa: E402

import fnt_rw as R  # noqa: E402
from glyph_raster import render_glyph_cell  # noqa: E402

TTF = FONT_DIR / "MaShanZheng-Regular.ttf"
CHARSET = OUT / "full_charset_v1.1.json"

# specs from v1.0 build_ui_fonts.py
FONT_SPECS = {
    "FONTSEL.FNT": (4, [114, 116, 119, 121], 18, 20, 21, 122),
    "FONTNORM.FNT": (5, [137, 135, 133, 131], 19, 19, 19, None),
    "FONTSELS.FNT": (1, [114, 116, 119, 121], 12, 14, 15, 122),
    "FONTNORS.FNT": (2, [137, 135, 133, 131], 11, 11, 11, None),
}
GLYPH_SUBSTITUTE = {"\u00b7": "\u2022"}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--font", choices=list(FONT_SPECS), default="FONTSEL.FNT")
    args = ap.parse_args()
    TOP, RAMP, BASE_SIZE, CW, CH, OUTLINE = FONT_SPECS[args.font]
    SRC = UI / "final_assets" / "fonts" / args.font
    DST = OUT / args.font
    charset = json.loads(CHARSET.read_text(encoding="utf-8"))
    N = int(charset["N"])
    DISABLED = int(charset["disabled_id"])
    new_ids = {ch: int(v) for ch, v in charset["new_ids"].items()}
    _raw, secs = R.load(str(SRC))
    secs = [list(s) for s in secs]
    fh = bytearray(secs[0][1])
    count = struct.unpack_from("<H", fh, 48)[0]
    start = struct.unpack_from("<H", fh, 46)[0]
    print("source count", count, "start", start, "target", N)
    if count != 224 or start != 32:
        raise SystemExit("unexpected v1.0 FONTSEL header")
    gs, _used = R.parse_glyphs(secs[2][1], count)
    if len(gs) != count:
        raise SystemExit("FBMP glyph count mismatch")
    while len(gs) < N:
        gs.append([0, 0, 0, 1, 1, b"\x00"])
    for ch, idx in new_ids.items():
        if idx < 224 or idx >= DISABLED:
            raise SystemExit("new slot out of range")
        px = render_glyph_cell(GLYPH_SUBSTITUTE.get(ch, ch), RAMP, BASE_SIZE, CW, CH,
                               OUTLINE, font_path=TTF)
        gs[idx] = [1, 0, TOP, CW, CH, px]
    gs[DISABLED] = [0, 0, 0, 1, 1, b"\x00"]
    struct.pack_into("<H", fh, 48, N)
    secs[0][1] = bytes(fh)
    secs[2] = [b"FBMP", R.build_glyphs(gs)]
    data = R.build_sections([(s[0], s[1]) for s in secs])
    DST.write_bytes(data)
    import hashlib
    print("wrote", DST, "size", len(data), "glyphs", len(gs),
          "sha256", hashlib.sha256(data).hexdigest())


if __name__ == "__main__":
    main()

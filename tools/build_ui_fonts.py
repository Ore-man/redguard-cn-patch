#!/usr/bin/env python3
"""Rebuild the four legacy one-byte UI fonts from a charset mapping.

Inputs:
  --source-dir  directory with the original FONTSEL/FONTNORM/FONTSELS/FONTNORS
  --charset     charset JSON with ``legacy_ids`` (character -> glyph index)
  --ttf         TrueType font used to rasterize the glyphs
  --out-dir     directory for the rebuilt FNT files

The charset mapping is produced by the upstream text-encoding stage and is
not included in this repository.  This tool contains no translation text.
Requires Pillow.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import struct
from pathlib import Path

import fnt_rw as R
from glyph_raster import render_glyph_cell

# top, colour ramp, base TTF size, cell width, cell height, outline palette index
FONT_SPECS = {
    "FONTSEL.FNT": (4, [114, 116, 119, 121], 18, 20, 21, 122),
    "FONTNORM.FNT": (5, [137, 135, 133, 131], 19, 19, 19, None),
    "FONTSELS.FNT": (1, [114, 116, 119, 121], 12, 14, 15, 122),
    "FONTNORS.FNT": (2, [137, 135, 133, 131], 11, 11, 11, None),
}
GLYPH_COUNT = 224


def build_one(source_path: Path, charset: dict, ttf_path: Path, font_name: str,
              spec) -> bytes:
    top, ramp, base_size, cell_w, cell_h, outline = spec
    _raw, secs = R.load(str(source_path))
    secs = [list(s) for s in secs]
    fh = bytearray(secs[0][1])
    start = struct.unpack_from("<H", fh, 46)[0]
    count = struct.unpack_from("<H", fh, 48)[0]
    if count != GLYPH_COUNT:
        raise SystemExit("%s: unexpected glyph count %d" % (font_name, count))
    gs, _ = R.parse_glyphs(secs[2][1], count)
    while len(gs) < GLYPH_COUNT:
        gs.append([0, 0, 0, 1, 1, b"\x00"])
    legacy_ids = {ch: int(v) for ch, v in charset["legacy_ids"].items()}
    for ch, idx in legacy_ids.items():
        if idx < 0 or idx >= len(gs):
            raise SystemExit("%s: glyph slot out of range %r %d" % (font_name, ch, idx))
        px = render_glyph_cell(ch, ramp, base_size, cell_w, cell_h, outline,
                               font_path=ttf_path)
        gs[idx] = [1, 0, top, cell_w, cell_h, px]
    struct.pack_into("<H", fh, 48, GLYPH_COUNT)
    secs[0][1] = bytes(fh)
    secs[2] = [b"FBMP", R.build_glyphs(gs)]
    return R.build_sections([(s[0], s[1]) for s in secs])


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--source-dir", type=Path, required=True)
    ap.add_argument("--charset", type=Path, required=True)
    ap.add_argument("--ttf", type=Path, required=True)
    ap.add_argument("--out-dir", type=Path, required=True)
    ap.add_argument("--manifest", type=Path)
    args = ap.parse_args()
    charset = json.loads(args.charset.read_text(encoding="utf-8-sig"))
    args.out_dir.mkdir(parents=True, exist_ok=True)
    manifest = []
    for font_name, spec in FONT_SPECS.items():
        source_path = args.source_dir / font_name
        data = build_one(source_path, charset, args.ttf, font_name, spec)
        out_path = args.out_dir / font_name
        out_path.write_bytes(data)
        manifest.append(dict(
            name=font_name,
            size=len(data),
            sha256=hashlib.sha256(data).hexdigest(),
            glyphs=GLYPH_COUNT,
            chars=len(charset["legacy_ids"]),
        ))
        print("built", font_name, len(data))
    if args.manifest:
        args.manifest.write_text(json.dumps(manifest, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()

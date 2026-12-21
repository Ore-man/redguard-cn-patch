#!/usr/bin/env python3
"""Build the expanded REDSEL.FNT glyph range from a charset mapping.

This is a translation-agnostic version of the REDSEL font builder.  The
charset JSON is produced by the upstream text-encoding stage and is not
included in the repository.  Expected fields include ``N``, ``disabled_id``
and ``new_ids`` (character -> glyph index).

Example (inputs are not part of this repository):
    python tools/build_rtx_font.py --source REDSEL.FNT --charset charset.json \
        --ttf MaShanZheng-Regular.ttf --output REDSEL.new.FNT

Requires Pillow.  Use tools/fnt_rw.py to inspect FNT containers.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import struct
from pathlib import Path

import fnt_rw as R
from glyph_raster import render_glyph_cell


def build(source_path: Path, charset_path: Path, ttf_path: Path, *,
          top: int = 5, ramp=(81, 112, 116, 119), base_size: int = 18,
          cell_w: int = 20, cell_h: int = 21, outline: int | None = 195):
    charset = json.loads(charset_path.read_text(encoding="utf-8-sig"))
    N = int(charset["N"])
    disabled_id = int(charset["disabled_id"])
    new_ids = {ch: int(v) for ch, v in charset["new_ids"].items()}
    if len(new_ids) != int(charset.get("new_count", len(new_ids))):
        raise SystemExit("new char map count mismatch")

    _raw, secs = R.load(str(source_path))
    secs = [list(s) for s in secs]
    fh = bytearray(secs[0][1])
    start = struct.unpack_from("<H", fh, 46)[0]
    count = struct.unpack_from("<H", fh, 48)[0]
    print("source count", count, "start", start, "target", N)
    if start != 32:
        raise SystemExit("unexpected character_start")
    gs, used = R.parse_glyphs(secs[2][1], count)
    print("parsed glyphs", len(gs), "used", used, "fbmp", len(secs[2][1]))
    if len(gs) != count:
        raise SystemExit("FBMP glyph count mismatch")
    while len(gs) < N:
        gs.append([0, 0, 0, 1, 1, b"\x00"])

    used_slots = set()
    for ch, idx in new_ids.items():
        if idx < 224 or idx >= disabled_id:
            raise SystemExit("new slot out of range %s %d" % (ch, idx))
        if idx in used_slots:
            raise SystemExit("duplicate new slot %d" % idx)
        used_slots.add(idx)
        px = render_glyph_cell(ch, ramp, base_size, cell_w, cell_h, outline,
                               font_path=ttf_path)
        gs[idx] = [1, 0, top, cell_w, cell_h, px]
    gs[disabled_id] = [0, 0, 0, 1, 1, b"\x00"]
    holes = [i for i in range(224, disabled_id) if i not in used_slots]
    if holes:
        print("WARNING holes in glyph 224..%d: %s" % (disabled_id - 1, holes[:20]))

    struct.pack_into("<H", fh, 48, N)
    secs[0][1] = bytes(fh)
    secs[2] = [b"FBMP", R.build_glyphs(gs)]
    data = R.build_sections([(s[0], s[1]) for s in secs])
    summary = dict(
        source=str(source_path),
        source_sha256=hashlib.sha256(source_path.read_bytes()).hexdigest(),
        glyph_count=len(gs),
        new_chars=len(new_ids),
        disabled_id=disabled_id,
        output_size=len(data),
        output_sha256=hashlib.sha256(data).hexdigest(),
    )
    return data, summary


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--source", type=Path, required=True, help="original REDSEL.FNT")
    ap.add_argument("--charset", type=Path, required=True, help="upstream charset JSON (not included)")
    ap.add_argument("--ttf", type=Path, required=True, help="TrueType font used for glyphs")
    ap.add_argument("--output", type=Path, required=True)
    ap.add_argument("--manifest", type=Path)
    ap.add_argument("--top", type=int, default=5)
    ap.add_argument("--ramp", type=int, nargs=4, default=(81, 112, 116, 119))
    ap.add_argument("--base-size", type=int, default=18)
    ap.add_argument("--cell-width", type=int, default=20)
    ap.add_argument("--cell-height", type=int, default=21)
    ap.add_argument("--outline", type=int, default=195)
    args = ap.parse_args()
    data, summary = build(args.source, args.charset, args.ttf, top=args.top,
                          ramp=args.ramp, base_size=args.base_size,
                          cell_w=args.cell_width, cell_h=args.cell_height,
                          outline=args.outline)
    args.output.write_bytes(data)
    if args.manifest:
        args.manifest.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()

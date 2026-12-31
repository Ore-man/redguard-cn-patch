#!/usr/bin/env python3
"""Derive Steam RG.EXE UI-string byte slots from the GOG v1.0 binary diff.

No translated text is stored in this source file.  The caller supplies a
legally obtained GOG original RGFX.EXE, the GOG v1.0 patched payload and the
Steam original RG.EXE.  The output (private, not committed) contains the
translated byte slots consumed by patch_rg_steam.py --ui-targets.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BUILDDEPS = os.environ.get("REDGUARD_BUILDDEPS")
if BUILDDEPS:
    sys.path.insert(0, BUILDDEPS)
sys.path.insert(0, str(ROOT / "tools"))
import le_parse as le  # noqa: E402

GOG_ORIGINAL_SHA256 = "5cae667f7b780f1f3b32af0ac2c59c26d526091c7dab1f089ef3e4a0ee7c07d2"
GOG_V10_SHA256 = "34bfed6526b851651be592030aee0857979c3025e408fc43cba81a6d24672417"
STEAM_ORIGINAL_SHA256 = "43450fb0fa82091fe4e4e9ad73e16fc35586c1091a25f11cec07d18078255097"


def object_image(path: Path, index0: int):
    data = path.read_bytes()
    img = le.LEImage(data)
    flat, lo, objs, _relocs = img.build()
    o = objs[index0]
    return o["base"], bytes(flat[o["base"] - lo:o["base"] - lo + o["vsize"]])


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--gog-original", type=Path, required=True)
    ap.add_argument("--gog-v10", type=Path, required=True)
    ap.add_argument("--steam-original", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    args = ap.parse_args()
    for path, expected, label in [
        (args.gog_original, GOG_ORIGINAL_SHA256, "GOG original RGFX.EXE"),
        (args.gog_v10, GOG_V10_SHA256, "GOG v1.0 RGFX.EXE"),
        (args.steam_original, STEAM_ORIGINAL_SHA256, "Steam original RG.EXE"),
    ]:
        if hashlib.sha256(path.read_bytes()).hexdigest() != expected:
            raise SystemExit("%s hash mismatch: %s" % (label, path))

    _gb, _gorig = object_image(args.gog_original, 5)
    vb, v10 = object_image(args.gog_v10, 5)
    sb, steam = object_image(args.steam_original, 2)
    entries = []

    def gog_new(va: int, n: int | None = None) -> bytes:
        off = va - vb
        if n is None:
            end = v10.index(0, off)
            return v10[off:end]
        return v10[off:off + n]

    def add(steam_va: int, old: bytes, new: bytes, note: str):
        if len(old) != len(new):
            raise SystemExit("length mismatch for %s: %d vs %d" % (note, len(old), len(new)))
        off = steam_va - sb
        if steam[off:off + len(old)] != old:
            raise SystemExit("old bytes mismatch for %s at %#x" % (note, steam_va))
        entries.append({"address": steam_va, "old_hex": old.hex(),
                        "new_hex": new.hex(), "note": note})

    def find_all(needle: bytes):
        return [sb + m.start() for m in re.finditer(re.escape(needle), steam)]

    # Exact slots: English text bytes are identical in GOG original and Steam.
    exact = [
        (b"Load Last Game?\n", 0x171916, 16, "load-last-game prompt", 1),
        (b"Redguard AutoSave", 0x17DD98, 17, "autosave slot", 2),
        (b"Game Saved.", 0x17DDFB, 11, "game saved message", 1),
        (b"Quick Save Game", 0x17DE07, 15, "quick save", 1),
        (b"Game Description", 0x193908, 16, "game description", 2),
        (b"UNKN %d", 0x193CE3, 7, "unknown-key label", 1),
    ]
    for needle, gva, n, note, expected in exact:
        hits = find_all(needle)
        if len(hits) != expected:
            raise SystemExit("%s: expected %d hits, got %d" % (note, expected, len(hits)))
        new = gog_new(gva, n)
        for va in hits:
            add(va, needle, new, note)

    # The two mnumain.c dialog blocks contain No/Yes labels.
    blocks = find_all(b"main.c\x00No\x00Yes\x00")
    if len(blocks) != 2:
        raise SystemExit("dialog blocks: expected 2, got %d" % len(blocks))
    for base in blocks:
        add(base + 7, b"No", gog_new(0x17192E, 2), "dialog No")
        add(base + 10, b"Yes", gog_new(0x171931, 3), "dialog Yes")

    # Two version banners; the second carries a "/C" prefix.
    banner = b"Redguard v%s\nBuild %s\nSaveGame v%s\nConsole v%s"
    hits = find_all(banner)
    if len(hits) != 2:
        raise SystemExit("version banners: expected 2, got %d" % len(hits))
    prefixed = [va for va in hits if va >= sb + 2 and steam[va - sb - 2:va - sb] == b"/C"]
    plain = [va for va in hits if va not in prefixed]
    if len(prefixed) != 1 or len(plain) != 1:
        raise SystemExit("could not classify version banners")
    p = plain[0]
    add(p, banner, gog_new(0x17FC2C, 46), "version banner")
    add(p + 47, b"OK", gog_new(0x17FC5B, 2), "version banner OK")
    q = prefixed[0] - 2
    add(q, b"/C" + banner, gog_new(0x193DFD, 48), "/C version banner")
    add(q + 49, b"OK", gog_new(0x193E2E, 2), "/C version banner OK")

    # Steam spells out two strings that GOG stored with legacy glyph IDs.
    # Reuse the GOG v1.0 byte contents and zero-pad each Steam slot.
    for needle, gva, gog_len, note in [
        (b"DELETE GAME?\n", 0x193734, 6, "delete game prompt"),
        (b"<NEW SAVE GAME>", 0x193B23, 6, "new save tag"),
    ]:
        hits = find_all(needle)
        if len(hits) != 1:
            raise SystemExit("%s: expected 1, got %d" % (note, len(hits)))
        new = gog_new(gva, gog_len)
        add(hits[0], needle, new + b"\x00" * (len(needle) - len(new)), note)

    entries.sort(key=lambda e: e["address"])
    spans = sorted((e["address"], e["address"] + len(bytes.fromhex(e["old_hex"])))
                   for e in entries)
    for (a, b), (c, d) in zip(spans, spans[1:]):
        if b > c:
            raise SystemExit("overlapping edits %#x..%#x and %#x..%#x" % (a, b, c, d))
    doc = {
        "format": "redguard-steam-ui-targets-v1",
        "source_steam_sha256": STEAM_ORIGINAL_SHA256,
        "source_gog_v10_sha256": GOG_V10_SHA256,
        "entries": entries,
    }
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(doc, ensure_ascii=False, indent=2) + "\n",
                        encoding="utf-8")
    print("wrote %s (%d entries, %d bytes)" %
          (args.out, len(entries),
           sum(len(bytes.fromhex(e["new_hex"])) for e in entries)))


if __name__ == "__main__":
    main()

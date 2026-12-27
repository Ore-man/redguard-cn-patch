#!/usr/bin/env python3
"""Relocate the Redguard GX glyph cache to an enlarged last-object BSS area.

The v1.1 full-text font has 2,547 glyphs, so the v1.0 0x1400 temporary
cache limit is too small for a worst-case load.  This variant raises the
limit to 0x2000 (8,192) entries and the object-7 BSS to 0x100000 bytes.

The original cache lives in object 6 at flat 0x2ca2c8, has 0xd48 (3400)
0x7c-byte entries, and is full in the Chinese UI once a save is loaded
before the in-game book is opened.  This patch:

  * enlarges the final data object (object 7) to 0x110000 bytes,
  * places a 0x2000-entry cache at object-7 offset 0x1000,
  * remaps every LE fixup (and its on-disk source operand) that referenced
    the old object-6 cache array to the new object-7 array, and
  * raises the hardcoded 0xd48 capacity check at 0x000e6820 to 0x2000.

The count word (flat 0x2ca2c4) stays where it is.  The new object-7 memory
is append-only BSS: the existing 0xedc bytes of object 7 and all existing
object-6 heap/stack bounds are untouched.  Unicode glyph-cache entries are
initialised when allocated, so the new region does not need pre-zeroing.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import struct
import sys
from pathlib import Path

from _workspace import TOOLS  # noqa: E402

import le_parse as le  # noqa: E402

OLD_OBJ = 6
OLD_ARRAY_FLAT = 0x2CA2C8
OLD_ARRAY_OFF = 0x15A2C8          # OLD_ARRAY_FLAT - object 6 base (0x170000)
OLD_ARRAY_ENTRIES = 0xD48
ENTRY_SIZE = 0x7C
OLD_ARRAY_END_OFF = OLD_ARRAY_OFF + OLD_ARRAY_ENTRIES * ENTRY_SIZE
NEW_OBJ = 7
NEW_ARRAY_OFF = 0x1000             # leave object 7's existing 0xedc bytes alone
NEW_CAPACITY = 0x2000
NEW_OBJ7_VSIZE = 0x110000          # cache ends 0xf9000; 0x100000+ is OpenFont scratch
CAP_VA = 0xE6820


def object_file_offset(img, obj, off):
    """Map an offset inside a loaded object to its file offset."""
    if off < 0 or off >= obj["vsize"]:
        raise ValueError("object %d offset %#x outside vsize %#x" % (obj["index"], off, obj["vsize"]))
    page = obj["page_index"] + off // img.page_size
    poff = off % img.page_size
    foff, size = img.page_file_offset(page)
    if poff + 1 > size:
        raise ValueError("object %d offset %#x falls outside loaded page %d" % (obj["index"], off, page))
    return foff + poff


def object_file_offset_va(img, va):
    for o in img.objects:
        if o["base"] <= va < o["base"] + o["vsize"]:
            return object_file_offset(img, o, va - o["base"])
    raise ValueError("VA %#x not in any object" % va)


def read_source_raw(img, data, page, srcoff, src_type):
    """Return bytes at a fixup source location (page-relative)."""
    if src_type != le.SRC_OFF32:
        raise ValueError("unexpected source type %#x" % src_type)
    if srcoff < 0 or srcoff + 4 > img.page_size:
        raise ValueError("unexpected cross-page source page=%d off=%#x" % (page, srcoff))
    foff, size = img.page_file_offset(page)
    if srcoff + 4 > size:
        raise ValueError("source past page end page=%d off=%#x" % (page, srcoff))
    return foff + srcoff


def parse_fixups_with_positions(img):
    """Yield fixup records with file positions of their target fields."""
    d = img.data
    base = img.hdr + img.fixrec
    for page in range(1, img.npages + 1):
        lo, hi = struct.unpack_from("<II", d, img.hdr + img.fixpage + 4 * (page - 1))
        p, end = base + lo, base + hi
        while p < end:
            src, flags = d[p], d[p + 1]
            p += 2
            if src & 0x20:
                count = d[p]
                p += 1
                srcoffs = None
            else:
                srcoffs = [struct.unpack_from("<h", d, p)[0]]
                p += 2
            kind = flags & 3
            if kind != 0:
                raise ValueError("fixup kind %d not internal at %#x" % (kind, p))
            objpos = p
            if flags & 0x40:
                tobj = struct.unpack_from("<H", d, p)[0]
                p += 2
            else:
                tobj = d[p]
                p += 1
            stype = src & 0x0F
            toffpos = p
            if stype != le.SRC_SEL16:
                if flags & 0x10:
                    toff = struct.unpack_from("<I", d, p)[0]
                    p += 4
                else:
                    toff = struct.unpack_from("<H", d, p)[0]
                    p += 2
            else:
                toff = 0
            addpos = p
            if flags & 0x04:
                if flags & 0x20:
                    add = struct.unpack_from("<I", d, p)[0]
                    p += 4
                else:
                    add = struct.unpack_from("<H", d, p)[0]
                    p += 2
            else:
                add = 0
            if src & 0x20:
                srcoffs = list(struct.unpack_from("<%dh" % count, d, p))
                p += 2 * count
            yield dict(page=page, src=src, flags=flags, srcoffs=srcoffs,
                       kind=kind, tobj=tobj, toff=toff, add=add,
                       objpos=objpos, toffpos=toffpos, addpos=addpos,
                       record_start=base + lo)


def patch(data: bytes) -> tuple[bytes, dict]:
    img = le.LEImage(data)
    if len(img.objects) < NEW_OBJ:
        raise SystemExit("unexpected object count")
    if img.objects[OLD_OBJ - 1]["base"] != 0x170000:
        raise SystemExit("object 6 base changed")

    out = bytearray(data)
    patched = 0
    expected_offsets = set()

    for rec in parse_fixups_with_positions(img):
        if rec["kind"] != 0 or rec["tobj"] != OLD_OBJ:
            continue
        effective = rec["toff"] + rec["add"]
        if not (OLD_ARRAY_OFF <= effective < OLD_ARRAY_END_OFF):
            continue
        if rec["src"] & 0x0F != le.SRC_OFF32:
            raise SystemExit("array fixup source type %#x not OFF32" % (rec["src"] & 0xF))
        if not (rec["flags"] & 0x10):
            raise SystemExit("array fixup target offset is 16-bit (flags=%#x)" % rec["flags"])
        if rec["flags"] & 0x40:
            raise SystemExit("array fixup target object is 16-bit (flags=%#x)" % rec["flags"])
        if rec["add"] != 0:
            raise SystemExit("array fixup has addend %#x" % rec["add"])
        if rec["tobj"] != 6:
            raise SystemExit("unexpected target object")

        new_off = NEW_ARRAY_OFF + (effective - OLD_ARRAY_OFF)
        if new_off + 0 < 0 or new_off > NEW_OBJ7_VSIZE:
            raise SystemExit("new offset out of range")
        expected_offsets.add((rec["page"], rec["srcoffs"][0], new_off))

        # Target offset (32-bit) and target object (1-byte).
        struct.pack_into("<I", out, rec["toffpos"], new_off)
        out[rec["objpos"]] = NEW_OBJ

        # The on-disk source operand is the link-time object-relative address.
        # It must point into object 7 now; patch it for extenders that add the
        # target object base to the source value rather than replacing it.
        for so in rec["srcoffs"]:
            if so < 0:
                # negative source offsets are only for fixups crossing into the
                # previous page; the OFF32 sources in the array did not.
                raise SystemExit("unexpected negative source offset")
            foff = read_source_raw(img, out, rec["page"], so, rec["src"] & 0x0F)
            raw = struct.unpack_from("<I", out, foff)[0]
            if raw != effective:
                raise SystemExit("source raw %#x != effective %#x at page %d off %#x" %
                                 (raw, effective, rec["page"], so))
            struct.pack_into("<I", out, foff, new_off)

        patched += 1

    if patched != 194:
        raise SystemExit("expected 194 array fixups, patched %d" % patched)

    # Enlarge the final data object.  No page-map entry is added; the DOS
    # extender allocates the full object vsize, as it already must for the
    # 2.6 MB object-6 BSS/stack with only 64 file pages.
    obj7 = img.objects[NEW_OBJ - 1]
    if obj7["vsize"] != 0xEDC:
        raise SystemExit("object 7 vsize unexpected: %#x" % obj7["vsize"])
    entry_off = img.hdr + img.objtab + 24 * (NEW_OBJ - 1)
    old_vsize = struct.unpack_from("<I", out, entry_off)[0]
    if old_vsize != 0xEDC:
        raise SystemExit("object 7 vsize in file unexpected: %#x" % old_vsize)
    struct.pack_into("<I", out, entry_off, NEW_OBJ7_VSIZE)

# Raise the hardcoded cache search cap (cmp edi, 0xd48 -> cmp edi, 0x2000).
    cap_off = object_file_offset_va(img, CAP_VA)
    ins = bytes(out[cap_off:cap_off + 6])
    if ins != bytes.fromhex("81ff480d0000"):
        raise SystemExit("cap instruction mismatch: %s" % ins.hex())
    struct.pack_into("<I", out, cap_off + 2, NEW_CAPACITY)

    summary = dict(
        input_sha256=hashlib.sha256(data).hexdigest(),
        output_sha256=hashlib.sha256(out).hexdigest(),
        input_size=len(data),
        output_size=len(out),
        old_obj=OLD_OBJ,
        old_array_flat=hex(OLD_ARRAY_FLAT),
        old_array_obj_off=hex(OLD_ARRAY_OFF),
        old_entries=OLD_ARRAY_ENTRIES,
        new_obj=NEW_OBJ,
        new_array_obj_off=hex(NEW_ARRAY_OFF),
        new_capacity=NEW_CAPACITY,
        new_obj7_vsize=hex(NEW_OBJ7_VSIZE),
        remapped_fixups=patched,
        cap_va=hex(CAP_VA),
    )
    return bytes(out), summary


def verify(data: bytes):
    img = le.LEImage(data)
    old_refs = []
    new_refs = []
    for page, src, srcoffs, (kind, tobj, toff, add) in img.fixups():
        if kind != "internal":
            continue
        if tobj == OLD_OBJ and OLD_ARRAY_OFF <= toff + add < OLD_ARRAY_END_OFF:
            old_refs.append((page, src, srcoffs, tobj, toff, add))
        if tobj == NEW_OBJ and NEW_ARRAY_OFF <= toff + add < NEW_ARRAY_OFF + NEW_CAPACITY * ENTRY_SIZE:
            new_refs.append((page, src, srcoffs, tobj, toff, add))
    print("object 7 vsize", hex(img.objects[NEW_OBJ - 1]["vsize"]))
    print("remaining old-array fixups:", len(old_refs))
    print("new-array fixups:", len(new_refs))
    if old_refs:
        raise SystemExit("old array references remain")
    if len(new_refs) != 194:
        raise SystemExit("expected 194 new-array references, got %d" % len(new_refs))
    # Build the flat image and print a couple of disassembly contexts to prove
    # the compiler-visible operands now name object 7's new area.
    flat, lo, objs, relocs = img.build()
    import capstone
    md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)
    for va in (0xE66C6, 0xE6C98):
        print("--- context", hex(va))
        start = va - 8
        for ins in md.disasm(bytes(flat[start - lo:start - lo + 36]), start):
            print(" ", hex(ins.address), ins.mnemonic, ins.op_str)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("input")
    ap.add_argument("output")
    ap.add_argument("--manifest")
    args = ap.parse_args()
    data = Path(args.input).read_bytes()
    out, summary = patch(data)
    Path(args.output).write_bytes(out)
    if args.manifest:
        Path(args.manifest).write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps(summary, indent=2))
    verify(out)


if __name__ == "__main__":
    main()

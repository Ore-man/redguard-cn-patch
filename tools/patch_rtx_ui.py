#!/usr/bin/env python3
"""Apply a prepared UI string set to an original ENGLISH.RTX.

This is the low-level RTX patcher used for the Redguard UI patch.  The
translation/target catalogue itself is not part of this repository.  You must
pass a JSON list with one object per target string, containing at least:

    tag       four-character RTX tag (for example "$xxx")
    type      0 for a string-only chunk, 1 for a voiced chunk
    orig_len  original string byte length
    enc_hex   hex-encoded replacement bytes in the game's DBCS encoding

The optional fields "zh", "wrapped", "cats" and "glyph_ids" used by the
upstream encoder are ignored by this low-level patcher.

Strings that fit in their original payload are rewritten in place and padded
with continuation bytes (0x0E), which the DBCS decoder maps to the disabled
glyph.  The original string_len and payload size are kept, so audio offsets
and all existing chunk offsets stay untouched.  Strings that grew are appended
as fresh string-only chunks and the index is rebuilt.

Usage:
    python tools/patch_rtx_ui.py ORIGINAL.RTX targets.json OUTPUT.RTX \
        [--manifest manifest.json]
"""
from __future__ import annotations

import argparse
import json
import struct
from pathlib import Path

PAD = 0x0E


def patch(original: bytes, targets: list[dict]):
    if len(original) < 12 or original[-12:-8] != b"RNAV":
        raise SystemExit("bad RTX footer")
    index_offset, index_count = struct.unpack_from("<II", original, len(original) - 8)
    if index_offset < 0 or index_offset + index_count * 12 + 12 > len(original):
        raise SystemExit("RTX index outside file")

    index = []
    for i in range(index_count):
        off = index_offset + i * 12
        tag = original[off:off + 4]
        po, ps = struct.unpack_from("<II", original, off + 4)
        index.append([tag, po, ps])
    by_tag = {e[0]: e for e in index}
    if len(by_tag) != len(index):
        raise SystemExit("duplicate RTX tags")

    manifest = []
    out = bytearray(original[:index_offset])
    append_count = 0
    inplace_count = 0
    for x in targets:
        tag_text = x["tag"]
        if not isinstance(tag_text, str) or len(tag_text) != 4:
            raise SystemExit("invalid tag: %r" % (tag_text,))
        tag = tag_text.encode("latin1")
        if tag not in by_tag:
            raise SystemExit("RTX tag missing: %r" % tag_text)
        entry = by_tag[tag]
        po, ps = entry[1], entry[2]
        enc = bytes.fromhex(x["enc_hex"])
        orig_len = int(x["orig_len"])
        p = original[po:po + ps]
        if len(p) < 6 or struct.unpack_from("<H", p, 2)[0] != orig_len:
            raise SystemExit("source string length mismatch: %s" % tag_text)
        if int(x["type"]) == 0 and p[1] != 0:
            raise SystemExit("type mismatch %s" % tag_text)
        if int(x["type"]) == 1 and p[1] != 1:
            raise SystemExit("type mismatch %s" % tag_text)

        if len(enc) <= orig_len:
            out[po + 6:po + 6 + len(enc)] = enc
            if len(enc) < orig_len:
                out[po + 6 + len(enc):po + 6 + orig_len] = bytes([PAD]) * (orig_len - len(enc))
            inplace_count += 1
            manifest.append(dict(tag=tag_text, method="inplace", offset=po, orig_len=orig_len,
                                 enc_len=len(enc), pad=orig_len - len(enc), type=int(x["type"])))
        else:
            if int(x["type"]) == 0:
                payload = b"\x00\x00" + struct.pack("<H", len(enc)) + b"\x00\x00" + enc
            else:
                old_text_end = 6 + orig_len
                audio = p[old_text_end:]
                payload = b"\x00\x00" + struct.pack("<H", len(enc)) + b"\x00\x00" + enc + audio
            # Chunk header: tag + big-endian payload size.
            chunk = tag + struct.pack(">I", len(payload)) + payload
            new_payload_offset = len(out) + 8
            out += chunk
            entry[1] = new_payload_offset
            entry[2] = len(payload)
            append_count += 1
            manifest.append(dict(tag=tag_text, method="append", offset=new_payload_offset,
                                 orig_len=orig_len, enc_len=len(enc), pad=0,
                                 type=int(x["type"]), payload_size=len(payload)))

        # Verify the type-specific payload size rule for the unmodified original.
        if int(x["type"]) == 0 and ps != 6 + orig_len:
            raise SystemExit("unexpected type0 payload size %s" % tag_text)

    # Preserve the documented descending-payload-offset index order.
    index.sort(key=lambda e: e[1], reverse=True)
    new_index_offset = len(out)
    for tag, po, ps in index:
        out += tag + struct.pack("<II", po, ps)
    out += b"RNAV" + struct.pack("<II", new_index_offset, index_count)
    summary = dict(
        original_size=len(original),
        new_size=len(out),
        index_offset=new_index_offset,
        index_count=index_count,
        inplace=inplace_count,
        appended=append_count,
        changes=manifest,
    )
    return bytes(out), summary


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("original", type=Path, help="original ENGLISH.RTX")
    ap.add_argument("targets", type=Path, help="prepared UI target JSON (not included)")
    ap.add_argument("output", type=Path, help="output RTX path")
    ap.add_argument("--manifest", type=Path, help="optional JSON summary path")
    args = ap.parse_args()

    original = args.original.read_bytes()
    targets = json.loads(args.targets.read_text(encoding="utf-8-sig"))
    if not isinstance(targets, list):
        raise SystemExit("targets JSON must be a list")
    data, summary = patch(original, targets)
    args.output.write_bytes(data)
    summary = dict(source=str(args.original), destination=str(args.output), **summary)
    if args.manifest:
        args.manifest.write_text(json.dumps(summary, ensure_ascii=False, indent=1), encoding="utf-8")
    print("inplace", summary["inplace"], "append", summary["appended"],
          "new size", summary["new_size"], "bytes", summary["new_size"] - summary["original_size"],
          "index_offset", summary["index_offset"])


if __name__ == "__main__":
    main()

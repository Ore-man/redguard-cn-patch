#!/usr/bin/env python3
"""Create a compact binary patch from the original to the final ENGLISH.RTX.

The patched RTX constructed by patch_rtx_ui.py is:

    original[:index_offset] with in-place string edits
    + appended string chunks + new index + footer

So only the in-place edits and the new tail need to be shipped.  The original
184 MB file stays on the user's machine and is verified and modified by the
installer.

Format (little-endian):
    magic          8 bytes  "RGRTX1\0\0"
    version        u32      1
    change_count   u32
    original_size  u64
    prefix_length  u64      original index offset = prefix length to keep
    final_size     u64
    tail_length    u64
    original_sha256 32 bytes
    final_sha256    32 bytes
    changes: change_count * (offset u64, length u32, bytes[length])
    tail: tail_length bytes
"""
from __future__ import annotations

import argparse
import hashlib
import json
import struct
from pathlib import Path

MAGIC = b"RGRTX1\x00\x00"


def contiguous_ranges(a: bytes, b: bytes):
    ranges = []
    start = None
    for i, (x, y) in enumerate(zip(a, b)):
        if x != y:
            if start is None:
                start = i
        elif start is not None:
            ranges.append((start, i))
            start = None
    if start is not None:
        ranges.append((start, len(a)))
    return ranges


def make(original: bytes, final: bytes):
    if original[-12:-8] != b"RNAV" or final[-12:-8] != b"RNAV":
        raise SystemExit("missing RTX footer")
    orig_index_offset, orig_count = struct.unpack_from("<II", original, len(original) - 8)
    final_index_offset, final_count = struct.unpack_from("<II", final, len(final) - 8)
    if orig_count != final_count:
        raise SystemExit("index count changed")
    if final_index_offset < orig_index_offset:
        raise SystemExit("unexpected final index offset")
    prefix_len = orig_index_offset
    if len(final) < prefix_len:
        raise SystemExit("final file shorter than prefix")
    if final[:prefix_len] == original[:prefix_len]:
        raise SystemExit("no prefix edits found")
    changes = contiguous_ranges(original[:prefix_len], final[:prefix_len])
    tail = final[prefix_len:]

    # Reconstruct from the compact representation and verify it byte-for-byte.
    rebuilt = bytearray(original[:prefix_len])
    for s, e in changes:
        rebuilt[s:e] = final[s:e]
    rebuilt += tail
    if bytes(rebuilt) != final:
        raise SystemExit("compact patch does not reproduce the final RTX")

    header = bytearray()
    header += MAGIC
    header += struct.pack("<II", 1, len(changes))
    header += struct.pack("<QQQQ", len(original), prefix_len, len(final), len(tail))
    header += hashlib.sha256(original).digest()
    header += hashlib.sha256(final).digest()
    for s, e in changes:
        header += struct.pack("<QI", s, e - s)
        header += final[s:e]
    patch = bytes(header) + tail
    summary = dict(
        original_size=len(original),
        final_size=len(final),
        original_sha256=hashlib.sha256(original).hexdigest(),
        final_sha256=hashlib.sha256(final).hexdigest(),
        index_offset=prefix_len,
        final_index_offset=final_index_offset,
        index_count=final_count,
        change_ranges=len(changes),
        change_bytes=sum(e - s for s, e in changes),
        tail_bytes=len(tail),
        patch_bytes=len(patch),
        patch_sha256=hashlib.sha256(patch).hexdigest(),
    )
    return patch, summary


def apply_patch(original: bytes, patch: bytes) -> bytes:
    if patch[:8] != MAGIC:
        raise SystemExit("bad patch magic")
    version, nchanges = struct.unpack_from("<II", patch, 8)
    if version != 1:
        raise SystemExit("unsupported patch version")
    orig_size, prefix_len, final_size, tail_len = struct.unpack_from("<QQQQ", patch, 16)
    orig_sha = patch[48:80]
    final_sha = patch[80:112]
    if len(original) != orig_size:
        raise SystemExit("original size mismatch")
    if hashlib.sha256(original).digest() != orig_sha:
        raise SystemExit("original SHA-256 mismatch")
    p = 112
    rebuilt = bytearray(original[:prefix_len])
    for _ in range(nchanges):
        off, ln = struct.unpack_from("<QI", patch, p)
        p += 12
        chunk = patch[p:p + ln]
        p += ln
        rebuilt[off:off + ln] = chunk
    tail = patch[p:p + tail_len]
    p += tail_len
    if p != len(patch):
        raise SystemExit("patch has trailing bytes")
    rebuilt += tail
    out = bytes(rebuilt)
    if len(out) != final_size or hashlib.sha256(out).digest() != final_sha:
        raise SystemExit("final SHA-256/size mismatch")
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("original")
    ap.add_argument("final")
    ap.add_argument("patch")
    ap.add_argument("--summary")
    args = ap.parse_args()
    original = Path(args.original).read_bytes()
    final = Path(args.final).read_bytes()
    patch, summary = make(original, final)
    Path(args.patch).write_bytes(patch)
    if args.summary:
        Path(args.summary).write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps(summary, indent=2))
    # Self-check by applying the generated patch.
    if apply_patch(original, patch) != final:
        raise SystemExit("generated patch self-check failed")
    print("self-check ok")


if __name__ == "__main__":
    main()

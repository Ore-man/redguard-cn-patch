# -*- coding: utf-8 -*-
"""Move OpenFont's large v1.1 temporary font buffer off the DOS4GW stack.

The v1.0 font used a 0x2F72-byte local frame and happened to fit the game's
stack.  v1.1's 2,547-glyph font needs ~35 KB for the same local buffer, which
overflows the stack in the real runtime when the OpenFont copy loop runs.

This finalizer:
  * restores the OpenFont stack frame to its original small size,
  * replaces its local-buffer pointer initialisation (`lea eax,[ebp-stack]`)
    with `mov eax,0x4F0000`,
  * uses the 0x100000.. scratch area reserved by the v1.1 glyph-cache patch
    in object 7 (vsize 0x110000).
The buffer is a temporary font builder; OpenFont still copies the finished
object to its normal heap allocation before returning.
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

STACK_INSN = 0x28232
LEA_INSN = 0x2823B
OLD_STACK_FRAME = 0xE78
SCRATCH_VA = 0x4F0000


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("input")
    ap.add_argument("output")
    ap.add_argument("--manifest", type=Path)
    args = ap.parse_args()
    src = Path(args.input)
    out_path = Path(args.output)
    data = bytearray(src.read_bytes())
    img = le.LEImage(bytes(data))
    flat, lo, objs, relocs = img.build()

    def foff(va: int, n: int = 1) -> int:
        for o in img.objects:
            start = o["base"]
            limit = start + o["npages"] * img.page_size
            if start <= va and va + n <= limit:
                rel = va - start
                page = o["page_index"] + rel // img.page_size
                within = rel % img.page_size
                fo, _sz = img.page_file_offset(page)
                return fo + within
        raise SystemExit("virtual address not mapped: %#x" % va)

    obj7 = img.objects[6]
    if obj7["base"] != 0x3F0000 or obj7["vsize"] != 0x110000:
        raise SystemExit("unexpected object7 layout: %r" % obj7)
    if bytes(flat[STACK_INSN - lo:STACK_INSN - lo + 2]) != b"\x81\xec":
        raise SystemExit("unexpected OpenFont stack instruction")
    if bytes(flat[LEA_INSN - lo:LEA_INSN - lo + 2]) != b"\x8d\x85":
        raise SystemExit("unexpected OpenFont lea instruction")
    old_stack = struct.unpack_from("<I", flat, STACK_INSN - lo + 2)[0]
    old_disp = struct.unpack_from("<I", flat, LEA_INSN - lo + 2)[0]
    if old_stack != 0x8BC2 or old_disp != 0xFFFF743E:
        raise SystemExit("unexpected v1.1 pre-finalizer displacements: %#x %#x" % (old_stack, old_disp))

    data[foff(STACK_INSN + 2, 4):foff(STACK_INSN + 2, 4) + 4] = struct.pack("<I", OLD_STACK_FRAME)
    data[foff(LEA_INSN, 6):foff(LEA_INSN, 6) + 6] = b"\xB8" + struct.pack("<I", SCRATCH_VA) + b"\x90"
    out_path.write_bytes(data)

    # verify by re-loading the rebuilt image
    img2 = le.LEImage(bytes(data))
    flat2, _lo2, _o2, _r2 = img2.build()
    mov = bytes(flat2[LEA_INSN - _lo2:LEA_INSN - _lo2 + 5])
    if mov[0] != 0xB8 or struct.unpack_from("<I", mov, 1)[0] != SCRATCH_VA:
        raise SystemExit("scratch-buffer pointer patch check failed")
    summary = dict(
        input=str(src), output=str(out_path),
        input_sha256=hashlib.sha256(src.read_bytes()).hexdigest(),
        output_sha256=hashlib.sha256(data).hexdigest(),
        openfont_stack_frame="0x%x -> 0x%x" % (old_stack, OLD_STACK_FRAME),
        openfont_buffer="stack -> 0x%x" % SCRATCH_VA,
        object7_vsize="0x%x" % img2.objects[6]["vsize"],
    )
    if args.manifest:
        args.manifest.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()

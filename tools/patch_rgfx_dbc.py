#!/usr/bin/env python3
"""Patch RGFX.EXE for the expanded 860-glyph REDSEL font and 2/3-byte DBCS.

This low-level patch is translation-agnostic.  It expects the RGFX.EXE stage
that already contains the earlier UI string patches (the same input used for
v1.0), and applies the DBCS decoder plus font-size/offset changes.  The
translation-specific RGFX string replacements are not included in this
repository.

The script uses the small assembly blobs in tools/asm and the function
boundary list in tools/data/functions.txt.  Requires capstone.

Usage:
    python tools/patch_rgfx_dbc.py INPUT_RGFX.exe OUTPUT_RGFX.exe \
        [--asm-dir tools/asm] [--functions tools/data/functions.txt] \
        [--manifest manifest.json]
"""
from __future__ import annotations

import argparse
import json
import struct
from pathlib import Path

import capstone
import le_parse as le

N = 860
DISABLED = 859
SIZE = 0x2F58
STACK = 0x2F80
COUNT = N
OLD_SIZE = 0xE50
OLD_STACK = 0xE78
OLD_COUNT = 0x100
DECODER = 0x13DF00
OBJ2_NEW_VSIZE = 0x11E000
OFFSET_MAP = {
    0x24E: 0x706, 0x250: 0x708,
    0x44E: 0xDBE, 0x450: 0xDC0,
    0x64E: 0x1476, 0x650: 0x1478,
    0x84E: 0x1B2E, 0x850: 0x1B30,
    0xA50: 0x21E8,
}
TARGET_FUNCS = {
    0x2822A, 0x2886B, 0x89D19, 0x8A1A8, 0x9AD6E,
    0xAF007, 0xAF17A, 0xBD918, 0xBDE12, 0xBFBBF, 0xBFF0F,
    0xC0177, 0xC08DE,
}


def patch_exe(data: bytes, asm_dir: Path, functions_path: Path):
    data = bytearray(data)
    img = le.LEImage(bytes(data))
    flat, lo, objs, relocs = img.build()
    md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)
    md.detail = True
    log = []

    def vaddr_to_file(addr, length=1):
        for o in objs:
            start = o["base"]
            limit = start + o["npages"] * img.page_size
            if start <= addr and addr + length <= limit:
                rel = addr - start
                page = o["page_index"] + rel // img.page_size
                within = rel % img.page_size
                foff, psize = img.page_file_offset(page)
                if within + length > psize:
                    raise SystemExit("page size overflow %#x" % addr)
                return foff + within
        raise SystemExit("virtual address not mapped: %#x" % addr)

    def patch(addr, buf, note=""):
        off = vaddr_to_file(addr, len(buf))
        data[off:off + len(buf)] = buf
        log.append(dict(addr=addr, length=len(buf), note=note))

    def read_virtual(addr, length):
        off = vaddr_to_file(addr, length)
        return bytes(data[off:off + length])

    def instr_at(addr):
        ins = next(md.disasm(bytes(flat[addr - lo:addr - lo + 16]), addr), None)
        if ins is None or ins.address != addr:
            raise SystemExit("no instruction at %#x" % addr)
        return ins

    def patch_immediate(addr, old, new, note=""):
        ins = instr_at(addr)
        if ins.imm_offset is None:
            raise SystemExit("no immediate at %#x" % addr)
        op = None
        for o in ins.operands:
            if o.type == capstone.x86.X86_OP_IMM and o.imm == old:
                op = o
                break
        if op is None:
            raise SystemExit("immediate %#x not found at %#x (%s %s)" % (old, addr, ins.mnemonic, ins.op_str))
        old_bytes = old.to_bytes(ins.imm_size, "little", signed=(old < 0))
        cur = read_virtual(addr + ins.imm_offset, ins.imm_size)
        if cur != old_bytes:
            raise SystemExit("immediate source mismatch at %#x" % addr)
        patch(addr + ins.imm_offset, new.to_bytes(ins.imm_size, "little", signed=(new < 0)),
              note or ("imm %#x -> %#x" % (old, new)))

    def patch_mem_disp(addr, old, new, note=""):
        ins = instr_at(addr)
        if ins.disp_offset is None or ins.disp_size == 0:
            raise SystemExit("no displacement at %#x" % addr)
        op = None
        for o in ins.operands:
            if o.type == capstone.x86.X86_OP_MEM and o.mem.disp == old:
                op = o
                break
        if op is None:
            raise SystemExit("displacement %#x not found at %#x (%s %s)" % (old, addr, ins.mnemonic, ins.op_str))
        old_bytes = old.to_bytes(ins.disp_size, "little", signed=(old < 0))
        cur = read_virtual(addr + ins.disp_offset, ins.disp_size)
        if cur != old_bytes:
            raise SystemExit("disp source mismatch at %#x" % addr)
        patch(addr + ins.disp_offset, new.to_bytes(ins.disp_size, "little", signed=(new < 0)),
              note or ("disp %#x -> %#x" % (old, new)))

    # 1. Stack frame and font-object size in OpenFont, and all clone/copy sizes.
    patch_immediate(0x28232, OLD_STACK, STACK, "OpenFont stack frame")
    patch_mem_disp(0x2823b, -OLD_STACK, -STACK, "OpenFont local buffer base")
    for a in (0x2825C, 0x28766, 0x28773):
        patch_immediate(a, OLD_SIZE, SIZE, "font object size")
    for a in (0x21413, 0x21422, 0x21491, 0x214A0, 0x2150F, 0x2151E, 0x215CE, 0x215DD):
        patch_immediate(a, OLD_SIZE, SIZE, "startup clone size")
    for a in (0xBDBDB, 0xBDC11, 0xBDC4E, 0xBDC84):
        patch_immediate(a, OLD_SIZE, SIZE, "font clone size")

    # 2. Raise the glyph-count clamp.
    for a in (0x28478, 0x28483):
        patch_immediate(a, OLD_COUNT, COUNT, "glyph count clamp")

    # 3. Rebase every font glyph-array access.
    funcs = []
    for line in functions_path.read_text(encoding="utf-8").splitlines():
        p = line.split()
        if len(p) == 2:
            funcs.append((int(p[0], 16), int(p[1], 16)))
    for entry, size in funcs:
        if entry not in TARGET_FUNCS:
            continue
        code = bytes(flat[entry - lo:entry - lo + size])
        for ins in md.disasm(code, entry):
            for op in ins.operands:
                if op.type == capstone.x86.X86_OP_MEM and op.mem.disp in OFFSET_MAP:
                    old = op.mem.disp
                    new = OFFSET_MAP[old]
                    old_bytes = old.to_bytes(ins.disp_size, "little", signed=(old < 0))
                    cur = read_virtual(ins.address + ins.disp_offset, ins.disp_size)
                    if cur != old_bytes:
                        raise SystemExit("font offset source mismatch at %#x" % ins.address)
                    patch(ins.address + ins.disp_offset,
                          new.to_bytes(ins.disp_size, "little", signed=(new < 0)),
                          "font array %#x -> %#x" % (old, new))
                    break

    # 4. Inline decode blocks.
    inline_patches = [
        ("decode_89d19.bin", 0x89FDB, 26, "89d19 inline glyph decode"),
        ("decode_8a1a8.bin", 0x8A3B7, 26, "8a1a8 inline glyph decode"),
        ("decode_9ad6e.bin", 0x9ADAF, 26, "9ad6e inline glyph decode"),
        ("draw_89d19.bin", 0x8A0B8, 6, "89d19 glyph draw char code"),
        ("draw_bfbbf.bin", 0xBFD2E, 6, "bfbbf glyph draw char code"),
        ("draw_bff0f.bin", 0xC009F, 6, "bff0f glyph draw char code"),
        ("draw_c0177.bin", 0xC02E0, 6, "c0177 glyph draw char code"),
    ]
    for fname, addr, length, note in inline_patches:
        buf = (asm_dir / fname).read_bytes()
        if len(buf) != length:
            raise SystemExit("%s length %d != %d" % (fname, len(buf), length))
        patch(addr, buf, note)

    # 5. Redirect the shared character decoder to our routine.
    jmp = (asm_dir / "jmp_c0112.bin").read_bytes()
    if len(jmp) != 5:
        raise SystemExit("bad decoder jump length")
    patch(0xC0112, jmp, "c0112 -> DBCS decoder")

    # 6. Install the decoder in the zero-filled tail of the main code object and
    #    extend that object's vsize.  object 2 is the active flat-code segment;
    #    code added to object 3's tail is not reachable in this build.
    decoder = (asm_dir / "decoder.bin").read_bytes()
    if len(decoder) > 0x13E000 - DECODER:
        raise SystemExit("decoder does not fit")
    if any(read_virtual(DECODER, len(decoder))):
        raise SystemExit("decoder region is not zero-filled")
    patch(DECODER, decoder, "DBCS decoder")
    obj2 = objs[1]
    if obj2["index"] != 2 or obj2["vsize"] != 0x11DE1C:
        raise SystemExit("unexpected object 2 layout: %r" % obj2)
    off = img.hdr + img.objtab + 24 * 1
    cur = struct.unpack_from("<I", data, off)[0]
    if cur != 0x11DE1C:
        raise SystemExit("object 2 vsize mismatch")
    struct.pack_into("<I", data, off, OBJ2_NEW_VSIZE)
    log.append(dict(addr=None, length=0, note="object 2 vsize 0x11de1c -> 0x11e000"))

    summary = dict(N=N, size=SIZE, stack=STACK, decoder=DECODER, patches=len(log), log=log)
    return bytes(data), summary


def main():
    here = Path(__file__).resolve().parent
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("input", type=Path, help="RGFX.EXE with the earlier UI string patches")
    ap.add_argument("output", type=Path, help="output RGFX.EXE")
    ap.add_argument("--asm-dir", type=Path, default=here / "asm")
    ap.add_argument("--functions", type=Path, default=here / "data" / "functions.txt")
    ap.add_argument("--manifest", type=Path)
    args = ap.parse_args()

    data, summary = patch_exe(args.input.read_bytes(), args.asm_dir, args.functions)
    args.output.write_bytes(data)
    if args.manifest:
        args.manifest.write_text(json.dumps(summary, indent=1), encoding="utf-8")
    print("patched", summary["patches"], "sites; wrote", args.output, len(data))


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Patch RGFX.EXE for an expanded REDSEL font and 2/3-byte DBCS.

This low-level patch is translation-agnostic.  It expects the RGFX.EXE stage
that already contains the earlier UI string patches (the same input used for
v1.0), and applies the DBCS decoder plus font-size/offset changes.  It also
stubs the two INI-reading filters that otherwise drop every byte below 0x20,
which would erase the v1.1 three-byte subtitle codes before they are rendered.
The translation-specific RGFX string replacements are not included in this
repository.

The glyph count ``N`` and disabled glyph id come from the charset JSON used by
the font stage (``--charset``).  Without ``--charset`` the v1.0 revision
defaults (859 glyphs, disabled id 858) are used.  The font object size, stack
frame and decoder immediate are derived from ``N``/``disabled_id``.

The script uses the small assembly blobs in v1.1/tools/asm and the function
boundary list in the repository's tools/data/functions.txt.  Requires capstone.

Usage:
    python v1.1/tools/patch_rgfx_dbc_v11.py INPUT_RGFX.exe OUTPUT_RGFX.exe \
        [--charset charset.json] [--asm-dir v1.1/tools/asm] \
        [--functions tools/data/functions.txt] [--manifest manifest.json]
"""
from __future__ import annotations

import argparse
import json
import struct
from pathlib import Path

from _workspace import TOOLS  # noqa: E402

import capstone
import le_parse as le

# v1.0 revision (2026-12-25) defaults; override with --charset if needed.
DEFAULT_N = 859
DEFAULT_DISABLED = 858
OLD_SIZE = 0xE50
OLD_STACK = 0xE78
OLD_COUNT = 0x100
DECODER = 0x13DF00
# The decoder occupies 0x13DF00..0x13DFAB.  The remaining 84 bytes in the
# extended object-2 tail hold three small stubs for the INI control-code fix.
INI_CONTROL_STUB = 0x13DFAC
INI_CONTROL_STUB_END = 0x13E000
OBJ2_NEW_VSIZE = 0x11E000
BAKED_DISABLED = 859  # immediate compiled into tools/asm/decoder.bin
OFFSET_MAP_859 = {
    0x24E: 0x704, 0x250: 0x706,
    0x44E: 0xDBA, 0x450: 0xDBC,
    0x64E: 0x1470, 0x650: 0x1472,
    0x84E: 0x1B26, 0x850: 0x1B28,
    0xA50: 0x21DE,
}


def make_offset_map(n: int) -> dict[int, int]:
    """Return font-array displacements for an arbitrary glyph count N.

    The v1.0 patch only ever ran with N=859, so its offsets were hardcoded.
    Each prior u16 glyph array has exactly N entries.  Therefore each successive
    array moves by 2 bytes for every glyph added beyond the original 256 slots.
    The displacement groups correspond to 1..5 preceding arrays.
    """
    delta = 2 * (n - 256)
    ref_delta = 2 * (859 - 256)
    out = {}
    for old, at859 in OFFSET_MAP_859.items():
        steps = (at859 - old) // ref_delta
        if steps * ref_delta != at859 - old:
            raise SystemExit("unexpected reference offset group")
        out[old] = old + steps * delta
    return out


def _jmp_rel32(at: int, target: int) -> bytes:
    """Encode an x86 E9 rel32 jump placed at ``at`` to ``target``."""
    return b"\xE9" + struct.pack("<i", target - (at + 5))


def _ini_control_stubs() -> tuple[bytes, bytes, bytes]:
    """Build the three INI control-byte preservation stubs from their prefixes.

    The prefixes contain validated short branches; the two trailing jumps are
    emitted from the actual stub addresses so their rel32 displacements cannot
    drift.  All three stubs together exactly fill the decoder's 84-byte tail.
    """
    # 0x43ffc character normalizer.  Allow v1.1 lead bytes 01..08 and
    # continuation bytes 0e..1f, plus all printable values >=22; continue to
    # drop 09..0d (whitespace controls), 20 (space) and 21 ('!').
    norm = bytes.fromhex(
        "8b45f0"        # mov eax,[ebp-0x10]
        "83f822"        # cmp eax,0x22
        "7314"          # jae allow (stub+28)
        "83f808"        # cmp eax,8
        "760f"          # jbe allow
        "83f80e"        # cmp eax,0x0e
        "7205"          # jb skip (stub+23)
        "83f81f"        # cmp eax,0x1f
        "7605"          # jbe allow
    )
    if len(norm) != 23:
        raise SystemExit("bad normalization stub prefix")
    norm += _jmp_rel32(INI_CONTROL_STUB + len(norm), 0x44266)       # skip char
    norm += _jmp_rel32(INI_CONTROL_STUB + len(norm), 0x441C7)       # keep char
    if len(norm) != 33:
        raise SystemExit("bad normalization stub length")

    # 0x44556 default line reader.  Its original cutoff was byte < 0x21, which
    # also dropped spaces; keep exactly that behaviour for 09..0d and 20, while
    # admitting the DBCS lead/continuation bytes.
    default = bytes.fromhex(
        "0fb610"        # movzx edx,[eax]
        "83fa20"        # cmp edx,0x20
        "740f"          # je stop (stub+23)
        "83fa09"        # cmp edx,9
        "7205"          # jb allow (stub+18)
        "83fa0d"        # cmp edx,0x0d
        "7605"          # jbe stop
    )
    if len(default) != 18:
        raise SystemExit("bad default line-reader stub prefix")
    default += _jmp_rel32(INI_CONTROL_STUB + 33 + len(default), 0x44673)  # keep
    default += _jmp_rel32(INI_CONTROL_STUB + 33 + len(default), 0x44686)  # stop
    if len(default) != 28:
        raise SystemExit("bad default line-reader stub length")

    # 0x44556 continuation/inside-value reader.  Its original cutoff was byte
    # < 0x20; spaces were already copied there, so only 09..0d are still cut.
    special = bytes.fromhex(
        "0fb610"        # movzx edx,[eax]
        "83fa09"        # cmp edx,9
        "7205"          # jb allow (stub+13)
        "83fa0d"        # cmp edx,0x0d
        "7605"          # jbe stop (stub+18)
    )
    if len(special) != 13:
        raise SystemExit("bad continuation line-reader stub prefix")
    special += _jmp_rel32(INI_CONTROL_STUB + 61 + len(special), 0x4463F)  # keep
    special += _jmp_rel32(INI_CONTROL_STUB + 61 + len(special), 0x44652)  # stop
    if len(special) != 23:
        raise SystemExit("bad continuation line-reader stub length")

    return norm, default, special


TARGET_FUNCS = {
    0x2822A, 0x2886B, 0x89D19, 0x8A1A8, 0x9AD6E,
    0xAF007, 0xAF17A, 0xBD918, 0xBDE12, 0xBFBBF, 0xBFF0F,
    0xC0177, 0xC08DE,
}


def load_charset(path: Path | None) -> tuple[int, int]:
    if path is None:
        return DEFAULT_N, DEFAULT_DISABLED
    charset = json.loads(path.read_text(encoding="utf-8-sig"))
    n = int(charset["N"])
    disabled = int(charset.get("disabled_id", n - 1))
    if n <= OLD_COUNT:
        raise SystemExit("charset N must be greater than %d" % OLD_COUNT)
    if not 0 <= disabled < n:
        raise SystemExit("charset disabled_id %d is outside 0..%d" % (disabled, n - 1))
    return n, disabled


def patch_exe(data: bytes, asm_dir: Path, functions_path: Path,
              n: int = DEFAULT_N, disabled: int = DEFAULT_DISABLED):
    offset_map = make_offset_map(n)
    data = bytearray(data)
    img = le.LEImage(bytes(data))
    flat, lo, objs, relocs = img.build()
    md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)
    md.detail = True
    log = []

    # Each glyph slot grows the font object by 14 bytes beyond the original 256.
    size = OLD_SIZE + 14 * (n - 256)
    stack = size + 0x28
    count = n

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
    patch_immediate(0x28232, OLD_STACK, stack, "OpenFont stack frame")
    patch_mem_disp(0x2823b, -OLD_STACK, -stack, "OpenFont local buffer base")
    for a in (0x2825C, 0x28766, 0x28773):
        patch_immediate(a, OLD_SIZE, size, "font object size")
    for a in (0x21413, 0x21422, 0x21491, 0x214A0, 0x2150F, 0x2151E, 0x215CE, 0x215DD):
        patch_immediate(a, OLD_SIZE, size, "startup clone size")
    for a in (0xBDBDB, 0xBDC11, 0xBDC4E, 0xBDC84):
        patch_immediate(a, OLD_SIZE, size, "font clone size")

    # 2. Raise the glyph-count clamp.
    for a in (0x28478, 0x28483):
        patch_immediate(a, OLD_COUNT, count, "glyph count clamp")

    # 3. Rebase every font glyph-array access.
    funcs = []
    for line in functions_path.read_text(encoding="utf-8").splitlines():
        p = line.split()
        if len(p) == 2:
            funcs.append((int(p[0], 16), int(p[1], 16)))
    for entry, func_size in funcs:
        if entry not in TARGET_FUNCS:
            continue
        code = bytes(flat[entry - lo:entry - lo + func_size])
        for ins in md.disasm(code, entry):
            for op in ins.operands:
                if op.type == capstone.x86.X86_OP_MEM and op.mem.disp in offset_map:
                    old = op.mem.disp
                    new = offset_map[old]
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
    decoder = bytearray((asm_dir / "decoder.bin").read_bytes())
    # The decoder's disabled-glyph id is baked in as `mov eax, <id>`.
    old_disabled_imm = b"\xB8" + BAKED_DISABLED.to_bytes(4, "little")
    if decoder.count(old_disabled_imm) != 1:
        raise SystemExit("unexpected decoder disabled-id immediate count")
    di = decoder.index(old_disabled_imm)
    decoder[di:di + 5] = b"\xB8" + disabled.to_bytes(4, "little")
    if len(decoder) > 0x13E000 - DECODER:
        raise SystemExit("decoder does not fit")
    if any(read_virtual(DECODER, len(decoder))):
        raise SystemExit("decoder region is not zero-filled")
    patch(DECODER, bytes(decoder), "DBCS decoder (disabled id %d)" % disabled)
    obj2 = objs[1]
    if obj2["index"] != 2 or obj2["vsize"] != 0x11DE1C:
        raise SystemExit("unexpected object 2 layout: %r" % obj2)
    off = img.hdr + img.objtab + 24 * 1
    cur = struct.unpack_from("<I", data, off)[0]
    if cur != 0x11DE1C:
        raise SystemExit("object 2 vsize mismatch")
    struct.pack_into("<I", data, off, OBJ2_NEW_VSIZE)
    log.append(dict(addr=None, length=0, note="object 2 vsize 0x11de1c -> 0x11e000"))

    # 7. Preserve the bytes used by the v1.1 three-byte DBCS through MENU.INI.
    #    Two independent readers normalize/truncate bytes below 0x20:
    #      0x43ffc  normalizes every INI line (drops <= 0x21, lowercases ASCII);
    #      0x44556  returns a key/value line (stops at < 0x21 or < 0x20).
    #    The English menu never noticed because its text is printable ASCII.
    #    Redirect those checks to stubs that admit the codec's 01..08 lead and
    #    0e..1f continuation bytes while keeping whitespace controls filtered.
    if len(decoder) != INI_CONTROL_STUB - DECODER:
        raise SystemExit("decoder length no longer leaves room for the INI stubs")
    norm_stub, default_stub, special_stub = _ini_control_stubs()
    ini_stubs = norm_stub + default_stub + special_stub
    if len(ini_stubs) != INI_CONTROL_STUB_END - INI_CONTROL_STUB:
        raise SystemExit("INI control stubs do not fill the object tail")
    if any(read_virtual(INI_CONTROL_STUB, len(ini_stubs))):
        raise SystemExit("INI control stub region is not zero-filled")

    default_stub_addr = INI_CONTROL_STUB + len(norm_stub)
    special_stub_addr = default_stub_addr + len(default_stub)
    ini_sites = [
        (0x441BD, bytes.fromhex("837df0210f8e9f000000"), 10,
         _jmp_rel32(0x441BD, INI_CONTROL_STUB).ljust(10, b"\x90"),
         "INI normalizer -> DBCS control-byte stub"),
        (0x4466E, bytes.fromhex("8038217213"), 5,
         _jmp_rel32(0x4466E, default_stub_addr),
         "INI default line reader -> DBCS control-byte stub"),
        (0x4463A, bytes.fromhex("8038207213"), 5,
         _jmp_rel32(0x4463A, special_stub_addr),
         "INI continuation line reader -> DBCS control-byte stub"),
    ]
    for addr, expected, length, replacement, note in ini_sites:
        if read_virtual(addr, length) != expected:
            raise SystemExit("unexpected INI filter instruction at %#x" % addr)
        patch(addr, replacement, note)
    patch(INI_CONTROL_STUB, ini_stubs,
          "INI control-byte preservation stubs (norm/default/special)")

    summary = dict(N=n, disabled=disabled, size=size, stack=stack,
                   decoder=DECODER, patches=len(log),
                   ini_control_stub=hex(INI_CONTROL_STUB),
                   ini_control_stub_bytes=len(ini_stubs), log=log)
    return bytes(data), summary


def main():
    here = Path(__file__).resolve().parent
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("input", type=Path, help="RGFX.EXE with the earlier UI string patches")
    ap.add_argument("output", type=Path, help="output RGFX.EXE")
    ap.add_argument("--charset", type=Path, help="charset JSON (uses N and disabled_id)")
    ap.add_argument("--asm-dir", type=Path, default=here / "asm")
    ap.add_argument("--functions", type=Path, default=TOOLS / "data" / "functions.txt")
    ap.add_argument("--manifest", type=Path)
    args = ap.parse_args()

    n, disabled = load_charset(args.charset)
    data, summary = patch_exe(args.input.read_bytes(), args.asm_dir, args.functions, n, disabled)
    args.output.write_bytes(data)
    if args.manifest:
        args.manifest.write_text(json.dumps(summary, indent=1), encoding="utf-8")
    print("patched %d sites (N=%d, disabled=%d); wrote %s (%d bytes)" %
          (summary["patches"], n, disabled, args.output, len(data)))


if __name__ == "__main__":
    main()

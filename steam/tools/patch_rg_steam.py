#!/usr/bin/env python3
"""Port the Redguard Chinese support layer to the Steam RG.EXE v1.0.

This patcher is specific to the Steam software-rendered build:
  RG.EXE, 4,241,144 bytes, SHA-256
  43450fb0fa82091fe4e4e9ad73e16fc35586c1091a25f11cec07d18078255097.

It installs the 3-byte DBCS decoder, expands OpenFont for 2,547 glyphs, moves
OpenFont's temporary font buffer to extended BSS, rebases the glyph arrays that
actually exist in the Steam code, fixes four inline glyph draws, and preserves
the 3-byte codes through the two INI readers.  It also applies a private list of
translated UI string slots; see ``--ui-targets``.

The GOG glyph-cache relocation is deliberately not applied.  The Steam renderer
does not contain the GOG 0xd48-entry cache manager or its 0x7c-stride array.
The Steam build instead calls a shared software glyph renderer and has no such
fixed cache; extending the unrelated final data object is only for OpenFont's
scratch buffer.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import struct
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
BUILDDEPS = os.environ.get("REDGUARD_BUILDDEPS")
if BUILDDEPS:
    sys.path.insert(0, BUILDDEPS)
sys.path.insert(0, str(ROOT / "tools"))

import capstone  # noqa: E402
import le_parse as le  # noqa: E402


VERSION = "1.0"
ORIGINAL_SHA256 = "43450fb0fa82091fe4e4e9ad73e16fc35586c1091a25f11cec07d18078255097"
ORIGINAL_SIZE = 4241144

N = 2547
DISABLED = 2546
BAKED_DISABLED = 859
OLD_SIZE = 0xE50
NEW_SIZE = OLD_SIZE + 14 * (N - 256)  # 0x8b9a
OLD_COUNT = 0x100

# Free, zero-filled slack at the tail of Steam code object 1 (page-backed up
# to VA 0x115edc).  Extending object 1 to its last full page keeps the code
# reachable in the same flat code selector as the patched call sites.
DECODER = 0x115A80
# The 172-byte decoder is followed immediately by the 84-byte INI stub pack.
INI_CONTROL_STUB = DECODER + 172
OBJ1_NEW_VSIZE = 0x106000
DECODER_FUNC = 0x187F8

# Object 4 is the Steam build's small final BSS object at 0x4c0000 (0xedc
# bytes).  Extend it with zero-filled BSS and place OpenFont's temporary font
# object at offset 0x100000, mirroring the GOG v1.1 layout.
OBJ4_INDEX = 4
OBJ4_BASE = 0x4C0000
OBJ4_OLD_VSIZE = 0xEDC
OBJ4_NEW_VSIZE = 0x110000
SCRATCH_VA = 0x5C0000

INI_DELTA = 0x413EF
INI_NORMALIZER_SITE = 0x855AC
INI_NORMALIZER_KEEP = 0x441C7 + INI_DELTA
INI_NORMALIZER_SKIP = 0x44266 + INI_DELTA
INI_READER_SITE_SPECIAL = 0x85A29
INI_READER_SITE_DEFAULT = 0x85A5D
INI_READER_SPECIAL_KEEP = 0x4463F + INI_DELTA
INI_READER_SPECIAL_STOP = 0x44652 + INI_DELTA
INI_READER_DEFAULT_KEEP = 0x44673 + INI_DELTA
INI_READER_DEFAULT_STOP = 0x44686 + INI_DELTA

OFFSET_DELTA = 2 * (N - 256)
OFFSET_MAP = {
    0x24E: 0x24E + OFFSET_DELTA,
    0x250: 0x250 + OFFSET_DELTA,
    0x44E: 0x44E + 2 * OFFSET_DELTA,
    0x450: 0x450 + 2 * OFFSET_DELTA,
    0x64E: 0x64E + 3 * OFFSET_DELTA,
    0x650: 0x650 + 3 * OFFSET_DELTA,
    0x84E: 0x84E + 4 * OFFSET_DELTA,
    0x850: 0x850 + 4 * OFFSET_DELTA,
    0xA50: 0xA50 + 5 * OFFSET_DELTA,
}

# Steam functions/regions that access the main REDSEL glyph arrays.  These are
# not a mechanical copy of the GOG function list: the Steam software renderer
# has expanded and additional text paths.  Regions excluded here include the
# unrelated 0x23860 console formatter, the GOG-equivalent 0x2cc14/0x2cde7/0x2cf1e
# family (which GOG v1.1 also did not patch), and the fixed-stride cache parser.
GLYPH_ARRAY_RANGES = [
    (0x182AF, 0x185FF, 3),
    (0x185FF, 0x1885D, 3),
    (0x1885D, 0x18A50, 3),
    (0x18FBF, 0x190D1, 2),
    (0x190D1, 0x19180, 2),
    (0x3423F, 0x346C4, 3),
    (0x346C4, 0x349AC, 3),
    (0x42EDD, 0x43000, 3),
    (0x55E59, 0x56021, 2),
    (0x56021, 0x56200, 2),
    (0x76E98, 0x77185, 18),
    (0x77185, 0x77260, 3),
    (0x84982, 0x84A22, 1),
    (0xA731B, 0xA7935, 19),
    (0xA7935, 0xA7A20, 2),
]

OPENFONT_START = 0xA731B
OPENFONT_END = 0xA7935
OPENFONT_LEA = 0xA732C
OPENFONT_SIZE_IMM = [0xA734D, 0xA7830, 0xA783D]
OPENFONT_CLAMP1 = 0xA7569
OPENFONT_CLAMP2 = 0xA7574

INLINE_DECODES = [
    (0x344FC, "8b45f8", "8945d4", "89d19 inline decode"),
    (0x348D3, "8b45f8", "8945dc", "8a1a8 inline decode"),
    (0x42F1E, "8b45f0", "8945f4", "9ad6e inline decode"),
]

INLINE_DRAWS = [
    (0x345D9, "8b45f80fb630", "8b75d483c620", "89d19 glyph draw"),
    (0x1841E, "8b45f80fb630", "8b75dc83c620", "bfbbf glyph draw"),
    (0x1878A, "8b45f80fb630", "8b75e483c620", "bff0f glyph draw"),
    (0x189C1, "8b45f80fb630", "8b75e483c620", "c0177 glyph draw"),
]


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def jmp_rel32(at: int, target: int) -> bytes:
    return b"\xE9" + struct.pack("<i", target - (at + 5))


def ini_control_stubs(stub: int) -> tuple[bytes, bytes, bytes]:
    """Build Steam-adjusted versions of the GOG v1.1 INI control stubs."""
    norm = bytes.fromhex(
        "8b45f0"      # mov eax,[ebp-0x10]
        "83f822"      # cmp eax,0x22
        "7314"        # jae allow
        "83f808"      # cmp eax,8
        "760f"        # jbe allow
        "83f80e"      # cmp eax,0x0e
        "7205"        # jb skip
        "83f81f"      # cmp eax,0x1f
        "7605"        # jbe allow
    )
    if len(norm) != 23:
        raise SystemExit("bad normalizer stub prefix")
    norm += jmp_rel32(stub + len(norm), INI_NORMALIZER_SKIP)
    norm += jmp_rel32(stub + len(norm), INI_NORMALIZER_KEEP)
    if len(norm) != 33:
        raise SystemExit("bad normalizer stub length")

    default = bytes.fromhex(
        "0fb610"      # movzx edx,[eax]
        "83fa20"      # cmp edx,0x20
        "740f"        # je stop
        "83fa09"      # cmp edx,9
        "7205"        # jb allow
        "83fa0d"      # cmp edx,0x0d
        "7605"        # jbe stop
    )
    if len(default) != 18:
        raise SystemExit("bad default-reader stub prefix")
    default += jmp_rel32(stub + 33 + len(default), INI_READER_DEFAULT_KEEP)
    default += jmp_rel32(stub + 33 + len(default), INI_READER_DEFAULT_STOP)
    if len(default) != 28:
        raise SystemExit("bad default-reader stub length")

    special = bytes.fromhex(
        "0fb610"      # movzx edx,[eax]
        "83fa09"      # cmp edx,9
        "7205"        # jb allow
        "83fa0d"      # cmp edx,0x0d
        "7605"        # jbe stop
    )
    if len(special) != 13:
        raise SystemExit("bad special-reader stub prefix")
    special += jmp_rel32(stub + 61 + len(special), INI_READER_SPECIAL_KEEP)
    special += jmp_rel32(stub + 61 + len(special), INI_READER_SPECIAL_STOP)
    if len(special) != 23:
        raise SystemExit("bad special-reader stub length")

    return norm, default, special


def patch_exe(data: bytes, asm_dir: Path, ui_targets: list[dict] | None) -> tuple[bytes, dict]:
    img = le.LEImage(data)
    flat, lo, objs, relocs = img.build()
    out = bytearray(data)
    md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)
    md.detail = True
    md.skipdata = True
    log: list[dict] = []

    def vaddr_to_file(addr: int, length: int = 1) -> int:
        for o in img.objects:
            start = o["base"]
            limit = start + o["npages"] * img.page_size
            if start <= addr and addr + length <= limit:
                rel = addr - start
                page = o["page_index"] + rel // img.page_size
                within = rel % img.page_size
                foff, psize = img.page_file_offset(page)
                if within + length > psize:
                    raise SystemExit("address falls outside file-backed page: %#x" % addr)
                return foff + within
        raise SystemExit("virtual address not mapped: %#x" % addr)

    def read_data(addr: int, length: int) -> bytes:
        off = vaddr_to_file(addr, length)
        return bytes(out[off:off + length])

    def patch(addr: int, buf: bytes, note: str) -> None:
        off = vaddr_to_file(addr, len(buf))
        out[off:off + len(buf)] = buf
        log.append(dict(address=addr, length=len(buf), note=note))

    def expect(addr: int, expected: bytes, note: str) -> None:
        got = read_data(addr, len(expected))
        if got != expected:
            raise SystemExit("%s at %#x: expected %s, found %s" %
                             (note, addr, expected.hex(), got.hex()))

    def instruction_at(addr: int):
        code = bytes(flat[addr - lo:addr - lo + 16])
        ins = next(md.disasm(code, addr), None)
        if ins is None or ins.id == 0 or ins.address != addr:
            raise SystemExit("no instruction at %#x" % addr)
        return ins

    def patch_immediate(addr: int, old: int, new: int, note: str) -> None:
        ins = instruction_at(addr)
        op = next((o for o in ins.operands
                   if o.type == capstone.x86.X86_OP_IMM and o.imm == old), None)
        if op is None or ins.imm_offset is None:
            raise SystemExit("immediate %#x not found at %#x (%s %s)" %
                             (old, addr, ins.mnemonic, ins.op_str))
        imm_size = ins.imm_size
        site = addr + ins.imm_offset
        expect(site, old.to_bytes(imm_size, "little", signed=old < 0),
               note + " old immediate")
        patch(site, new.to_bytes(imm_size, "little", signed=new < 0), note)

    if len(out) != ORIGINAL_SIZE or sha256_bytes(data) != ORIGINAL_SHA256:
        raise SystemExit("input RG.EXE is not the supported Steam baseline")

    obj1, obj4 = objs[0], objs[3]
    if (obj1["base"], obj1["vsize"], obj1["npages"]) != (0x10000, 0x105A3C, 262):
        raise SystemExit("unexpected Steam code-object layout: %r" % (obj1,))
    if (obj4["index"], obj4["base"], obj4["vsize"], obj4["npages"]) != (4, OBJ4_BASE, OBJ4_OLD_VSIZE, 1):
        raise SystemExit("unexpected Steam final-object layout: %r" % (obj4,))
    if any(read_data(DECODER, INI_CONTROL_STUB + 84 - DECODER)):
        raise SystemExit("decoder/stub slack in code object is not zero")

    # 1. Install the shared 3-byte decoder and extend object 1 to its final page.
    decoder = bytearray((asm_dir / "decoder.bin").read_bytes())
    if len(decoder) != INI_CONTROL_STUB - DECODER:
        raise SystemExit("unexpected decoder binary length")
    old_di = b"\xB8" + BAKED_DISABLED.to_bytes(4, "little")
    if decoder.count(old_di) != 1:
        raise SystemExit("unexpected disabled-id immediate inside decoder")
    di = decoder.index(old_di)
    decoder[di:di + 5] = b"\xB8" + DISABLED.to_bytes(4, "little")
    patch(DECODER, bytes(decoder), "DBCS decoder (Steam tail, disabled id %d)" % DISABLED)
    expect(DECODER_FUNC, b"\x53\x51\x52\x56\x57", "shared decoder entry")
    patch(DECODER_FUNC, jmp_rel32(DECODER_FUNC, DECODER),
          "shared decoder -> Steam DBCS decoder")

    # 2. Inline decode sites call the Steam-installed decoder.
    for site, source, target, note in INLINE_DECODES:
        expected = bytes.fromhex("a1003e12008b5040c1fa10" + source + "8a0025ff00000029d0" + target)
        # The first instruction reads a relocated LE global.  Keep it and its
        # LE fixup untouched; never overwrite a fixup source with new code.
        # Replace the following 21 bytes with mov/call/mov + NOP padding.
        if read_data(site, 1) != b"\xA1":
            raise SystemExit(note + ": expected relocated mov at %#x" % site)
        expect(site + 5, expected[5:], note + " tail")
        call_at = site + 8
        call = b"\xE8" + struct.pack("<i", DECODER - (call_at + 5))
        buf = bytes.fromhex(source) + call + bytes.fromhex(target)
        buf = buf.ljust(21, b"\x90")
        patch(site + 5, buf, note + " (Steam decoder; relocation preserved)")

    # 3. Four inline glyph-draw sites.
    for site, old_hex, new_hex, note in INLINE_DRAWS:
        expect(site, bytes.fromhex(old_hex), note)
        patch(site, bytes.fromhex(new_hex), note)

    # 4. OpenFont: big object allocation, glyph clamp and off-stack scratch.
    expect(OPENFONT_LEA, bytes.fromhex("8d858cf1ffff"), "OpenFont temporary buffer lea")
    patch(OPENFONT_LEA, b"\xB8" + struct.pack("<I", SCRATCH_VA) + b"\x90",
          "OpenFont temporary buffer -> extended BSS scratch")
    for site in OPENFONT_SIZE_IMM:
        patch_immediate(site, OLD_SIZE, NEW_SIZE, "OpenFont font allocation/copy size")
    patch_immediate(OPENFONT_CLAMP1, OLD_COUNT, N, "OpenFont glyph-count clamp (cmp)")
    patch_immediate(OPENFONT_CLAMP2, OLD_COUNT, N, "OpenFont glyph-count clamp (set)")

    # 5. Rebase every REDSEL glyph-array access that exists in Steam.
    font_array_sites = []
    for lo_va, hi_va, expected_count in GLYPH_ARRAY_RANGES:
        count = 0
        code = bytes(flat[lo_va - lo:hi_va - lo])
        for ins in md.disasm(code, lo_va):
            if ins.id == 0:
                continue
            for op in ins.operands:
                if op.type != capstone.x86.X86_OP_MEM or op.mem.disp not in OFFSET_MAP:
                    continue
                old = op.mem.disp
                new = OFFSET_MAP[old]
                if ins.disp_offset is None or ins.disp_size != 4:
                    raise SystemExit("unexpected displacement encoding at %#x" % ins.address)
                site = ins.address + ins.disp_offset
                expect(site, old.to_bytes(4, "little"), "font array displacement")
                patch(site, new.to_bytes(4, "little"),
                      "font array %#x -> %#x" % (old, new))
                font_array_sites.append(dict(
                    function_region=hex(lo_va), instruction=ins.address,
                    site=site, old=hex(old), new=hex(new)))
                count += 1
        if count != expected_count:
            raise SystemExit("glyph-array count mismatch in %#x..%#x: %d != %d" %
                             (lo_va, hi_va, count, expected_count))

    # 6. INI readers must retain the 0x01..0x08 and 0x0e..0x1f code bytes.
    expect(INI_NORMALIZER_SITE, bytes.fromhex("837df0210f8e9f000000"), "INI normalizer site")
    expect(INI_READER_SITE_DEFAULT, bytes.fromhex("8038217213"), "INI default reader site")
    expect(INI_READER_SITE_SPECIAL, bytes.fromhex("8038207213"), "INI special reader site")
    norm_stub, default_stub, special_stub = ini_control_stubs(INI_CONTROL_STUB)
    ini_stubs = norm_stub + default_stub + special_stub
    if len(ini_stubs) != 84:
        raise SystemExit("bad INI stub total length")
    save_norm = jmp_rel32(INI_NORMALIZER_SITE, INI_CONTROL_STUB)
    save_default = jmp_rel32(INI_READER_SITE_DEFAULT, INI_CONTROL_STUB + len(norm_stub))
    save_special = jmp_rel32(INI_READER_SITE_SPECIAL,
                             INI_CONTROL_STUB + len(norm_stub) + len(default_stub))
    patch(INI_NORMALIZER_SITE, save_norm.ljust(10, b"\x90"), "INI normalizer -> control stub")
    patch(INI_READER_SITE_DEFAULT, save_default, "INI default reader -> control stub")
    patch(INI_READER_SITE_SPECIAL, save_special, "INI special reader -> control stub")
    patch(INI_CONTROL_STUB, ini_stubs, "INI control-byte preservation stubs")

    # 7. Private translated UI strings (same-length slots, generated from GOG v1.0).
    ui_count = 0
    for entry in ui_targets or []:
        addr = int(entry["address"])
        old = bytes.fromhex(entry["old_hex"])
        new = bytes.fromhex(entry["new_hex"])
        if len(old) != len(new):
            raise SystemExit("UI target length mismatch at %#x" % addr)
        expect(addr, old, "UI target %s" % entry.get("note", ""))
        patch(addr, new, "UI string: " + entry.get("note", ""))
        ui_count += 1

    # 8. Extend code object 1 and final BSS object 4.
    objtab = img.hdr + img.objtab
    if struct.unpack_from("<I", out, objtab)[0] != 0x105A3C:
        raise SystemExit("object 1 vsize header mismatch")
    struct.pack_into("<I", out, objtab, OBJ1_NEW_VSIZE)
    log.append(dict(address=None, length=0,
                    note="object 1 vsize 0x105a3c -> 0x106000"))
    if struct.unpack_from("<I", out, objtab + 24 * (OBJ4_INDEX - 1))[0] != OBJ4_OLD_VSIZE:
        raise SystemExit("object 4 vsize header mismatch")
    struct.pack_into("<I", out, objtab + 24 * (OBJ4_INDEX - 1), OBJ4_NEW_VSIZE)
    log.append(dict(address=None, length=0,
                    note="object 4 vsize 0xedc -> 0x110000 (OpenFont scratch only)"))

    result = bytes(out)
    # Rebuild and verify the structural invariants.
    img2 = le.LEImage(result)
    flat2, lo2, objs2, relocs2 = img2.build()
    if objs2[0]["vsize"] != OBJ1_NEW_VSIZE or objs2[3]["vsize"] != OBJ4_NEW_VSIZE:
        raise SystemExit("object-size verification failed")
    if bytes(flat2[DECODER - lo2:DECODER - lo2 + len(decoder)]) != bytes(decoder):
        raise SystemExit("decoder verification failed")
    if objs2[1]["vsize"] != 0x24D3D0:
        raise SystemExit("unexpected data-object modification")
    remaining = 0
    for lo_va, hi_va, _expected in GLYPH_ARRAY_RANGES:
        for ins in md.disasm(bytes(flat2[lo_va - lo2:hi_va - lo2]), lo_va):
            if ins.id == 0:
                continue
            if any(op.type == capstone.x86.X86_OP_MEM and op.mem.disp in OFFSET_MAP
                   for op in ins.operands):
                remaining += 1
    if remaining:
        raise SystemExit("old glyph-array displacements remain: %d" % remaining)

    summary = {
        "name": "Redguard Steam Chinese Localization",
        "version": VERSION,
        "input_sha256": ORIGINAL_SHA256,
        "input_size": len(data),
        "output_sha256": sha256_bytes(result),
        "output_size": len(result),
        "glyphs": N,
        "disabled_id": DISABLED,
        "font_object_size": hex(NEW_SIZE),
        "openfont_stack_frame": "0xe74 (unchanged)",
        "openfont_scratch_va": hex(SCRATCH_VA),
        "decoder_va": hex(DECODER),
        "decoder_bytes": len(decoder),
        "ini_stub_va": hex(INI_CONTROL_STUB),
        "ini_stub_bytes": len(ini_stubs),
        "glyph_array_sites": len(font_array_sites),
        "glyph_array_by_region": {
            hex(a): c for a, _b, c in GLYPH_ARRAY_RANGES
        },
        "ui_string_sites": ui_count,
        "glyph_cache_patch": "not applicable (Steam has no matching fixed cache)",
        "patch_count": len(log),
        "glyph_array_log": font_array_sites,
        "log": log,
    }
    return result, summary


def main():
    here = Path(__file__).resolve().parent
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("input", type=Path, help="clean Steam RG.EXE")
    ap.add_argument("output", type=Path, help="patched RG.EXE")
    ap.add_argument("--ui-targets", type=Path, required=True,
                    help="private JSON produced from the v1.0 UI string diff")
    ap.add_argument("--asm-dir", type=Path, default=ROOT / "v1.1" / "tools" / "asm")
    ap.add_argument("--manifest", type=Path)
    args = ap.parse_args()
    data = args.input.read_bytes()
    ui_doc = json.loads(args.ui_targets.read_text(encoding="utf-8"))
    if ui_doc.get("format") != "redguard-steam-ui-targets-v1":
        raise SystemExit("unexpected UI targets format")
    if ui_doc.get("source_steam_sha256") != ORIGINAL_SHA256:
        raise SystemExit("UI targets were generated for a different Steam baseline")
    result, summary = patch_exe(data, args.asm_dir, ui_doc["entries"])
    args.output.write_bytes(result)
    if args.manifest:
        args.manifest.write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n",
                                 encoding="utf-8")
    print("patched Steam RG.EXE v%s (%d patches, %d glyph-array sites, %d UI strings)" %
          (VERSION, summary["patch_count"], summary["glyph_array_sites"],
           summary["ui_string_sites"]))
    print("input :", summary["input_sha256"])
    print("output:", summary["output_sha256"], "size", summary["output_size"])
    print("decoder:", summary["decoder_va"], "stubs:", summary["ini_stub_va"])
    print("glyph cache:", summary["glyph_cache_patch"])


if __name__ == "__main__":
    main()

import struct, os, hashlib, sys

def split_sections(b):
    off = 0; secs = []
    while off < len(b):
        name = b[off:off+4]
        if name == b"END ":
            secs.append((name, b[off+4:]))
            break
        blen = struct.unpack_from(">I", b, off+4)[0]
        secs.append((name, b[off+8:off+8+blen]))
        off += 8 + blen
    return secs

def build_sections(secs):
    out = b""
    for name, data in secs:
        if name == b"END ":
            out += name + data
        else:
            out += name + struct.pack(">I", len(data)) + data
    return out

def parse_glyphs(fb, count):
    p = 0; gs = []
    for i in range(count):
        en, l, t, w, h = struct.unpack_from("<Hhhhh", fb, p); p += 10
        gs.append([en, l, t, w, h, fb[p:p+w*h]]); p += w*h
    return gs, p

def build_glyphs(gs):
    out = b""
    for en, l, t, w, h, px in gs:
        out += struct.pack("<Hhhhh", en, l, t, w, h) + bytes(px)
    return out

def load(path):
    b = open(path, "rb").read()
    return b, split_sections(b)

def roundtrip_check(path):
    b, secs = load(path)
    return build_sections(secs) == b

if __name__ == "__main__":
    if len(sys.argv) < 2:
        raise SystemExit("usage: python tools/fnt_rw.py FONT.FNT")
    print("roundtrip identical:", roundtrip_check(sys.argv[1]))

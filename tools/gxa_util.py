import struct, os

def split_sections(b):
    off = 0
    secs = []
    while off < len(b):
        name = b[off:off+4]
        if name == b"END ":
            secs.append((name, b[off+4:]))
            break
        if off + 8 > len(b):
            break
        ln = struct.unpack_from(">I", b, off+4)[0]
        secs.append((name, b[off+8:off+8+ln]))
        off += 8 + ln
    return secs

def build_sections(secs):
    out = bytearray()
    for name, data in secs:
        if name == b"END ":
            out += name + data
        else:
            out += name + struct.pack(">I", len(data)) + data
    return bytes(out)

def parse_frames(secs):
    num = struct.unpack_from("<h", secs[b"BMHD"], 0x20)[0]
    bb = secs[b"BBMP"]
    frames = []
    p = 0
    for i in range(num):
        if p + 18 > len(bb):
            break
        hdr = bb[p:p+18]
        unknown, w, h, ox, oy, comp = struct.unpack_from("<hhhhhh", hdr, 0)
        p += 18
        if comp == 0:
            data = bb[p:p+w*h]; p += w*h
        elif comp == 1:
            csize = struct.unpack_from("<I", bb, p)[0]; p += 4
            data = bb[p:p+csize]; p += csize
        elif comp == 2:
            csize = struct.unpack_from("<I", bb, p)[0]
            p += 8 + csize
            data = None
        else:
            data = None
        frames.append({"header": hdr, "w": w, "h": h, "comp": comp, "data": data})
    return frames

def build_gxa(orig_bytes, frames, palette):
    secs = split_sections(orig_bytes)
    d = dict(secs)
    bmhd = d[b"BMHD"]
    # Raw frames: retain original 18-byte header fields but force compression=0.
    bb = bytearray()
    for fr in frames:
        hdr = bytearray(fr["header"])
        struct.pack_into("<h", hdr, 10, 0)  # compression
        bb += bytes(hdr) + bytes(fr["data"])
    out = []
    for name, data in secs:
        if name == b"BMHD":
            out.append((name, bmhd))
        elif name == b"BPAL":
            out.append((name, palette))
        elif name == b"BBMP":
            out.append((name, bytes(bb)))
        else:
            out.append((name, data))
    return build_sections(out)

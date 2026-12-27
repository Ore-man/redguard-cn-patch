# -*- coding: utf-8 -*-
"""Structural and audio-integrity validation for the v1.1 ENGLISH.RTX."""
from __future__ import annotations

import hashlib
import json
import struct
from pathlib import Path

from _workspace import BUILD, OUT, UI

ORIG = UI / "backup" / "before_rtx_ui" / "ENGLISH.RTX"


def parse(data):
    if data[-12:-8] != b"RNAV":
        raise ValueError("bad RNAV footer")
    idx_off, count = struct.unpack_from("<II", data, len(data) - 8)
    out = {}
    for i in range(count):
        p = idx_off + i * 12
        tag = data[p:p + 4].decode("latin1")
        off, size = struct.unpack_from("<II", data, p + 4)
        out[tag] = (off, size)
    return out, idx_off, count


def main():
    orig = ORIG.read_bytes()
    new = (OUT / "ENGLISH_v1.1.RTX").read_bytes()
    targets = json.loads((OUT / "rtx_targets_v1.1.json").read_text(encoding="utf-8"))
    manifest = json.loads((OUT / "rtx_v1.1_manifest.json").read_text(encoding="utf-8"))
    oi, oi_off, oi_count = parse(orig)
    ni, ni_off, ni_count = parse(new)
    assert len(oi) == len(ni) == oi_count == ni_count == 4866
    assert set(oi) == set(ni)
    ch = {c["tag"]: c for c in manifest["changes"]}
    tmap = {t["tag"]: t for t in targets}
    audio_checked = 0
    pad_checked = 0
    for tag, (oo, os) in oi.items():
        p = orig[oo:oo + os]
        q = new[ni[tag][0]:ni[tag][0] + ni[tag][1]]
        typ = p[1]
        orig_len = struct.unpack_from("<H", p, 2)[0]
        if tag in tmap:
            t = tmap[tag]
            enc = bytes.fromhex(t["enc_hex"])
            if t["orig_len"] != orig_len or t["type"] != typ:
                raise AssertionError("type/len mismatch for %s" % tag)
            if typ == 0 and len(q) != 6 + len(enc):
                # in-place type-0 payload keeps the original size
                if not (len(q) == os and q[6:6 + len(enc)] == enc and
                        set(q[6 + len(enc):]) <= {0x0E}):
                    raise AssertionError("type0 payload mismatch %s" % tag)
            if len(enc) <= orig_len:
                # in-place: original payload size kept, text area padded 0x0E
                if q[6:6 + len(enc)] != enc:
                    raise AssertionError("in-place text mismatch %s" % tag)
                if any(v != 0x0E for v in q[6 + len(enc):6 + orig_len]):
                    raise AssertionError("in-place padding mismatch %s" % tag)
                pad_checked += 1
                if typ == 1:
                    if q[6 + orig_len:] != p[6 + orig_len:]:
                        raise AssertionError("in-place audio mismatch %s" % tag)
                    audio_checked += 1
            else:
                # appended: len word is encoded length; audio follows the text
                if struct.unpack_from("<H", q, 2)[0] != len(enc) or q[6:6 + len(enc)] != enc:
                    raise AssertionError("append text mismatch %s" % tag)
                if typ == 1:
                    old_audio = p[6 + orig_len:]
                    new_audio = q[6 + len(enc):]
                    if old_audio != new_audio:
                        raise AssertionError("append audio mismatch %s" % tag)
                    audio_checked += 1
        else:
            # 35 sound-label entries must remain byte-identical payloads
            if p != q:
                raise AssertionError("untouched entry changed: %s" % tag)
    print("OK tags", len(ni), "targets", len([x for x in targets if x["tag"] in ni]))
    print("inplace", manifest["inplace"], "append", manifest["appended"],
          "audio checked", audio_checked, "pad checked", pad_checked)
    print("orig sha", hashlib.sha256(orig).hexdigest())
    print("new sha", hashlib.sha256(new).hexdigest())
    print("sizes", len(orig), len(new))


if __name__ == "__main__":
    main()

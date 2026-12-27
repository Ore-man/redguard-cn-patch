# -*- coding: utf-8 -*-
"""Write the final 320 movie subtitles into the v1.0-patched MENU.INI.

Menu labels keep their existing v1.0 legacy one-byte encoding.  Only the
320 `movieN_text[i]` text fields are replaced, using the v1.1 full-text DBCS.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

from _workspace import BUILD, OUT, TEXT, UI

BASE = UI / "final_assets" / "MENU.INI"

CONT = list(range(0x0E, 0x1A)) + list(range(0x1B, 0x20)) + [0x7F]
CBASE = len(CONT)
PBASE = CBASE * CBASE


def encode(s, new_ids):
    out = bytearray()
    for ch in s:
        if ch in ("\n", "\r", "\t"):
            out.append(ord(ch))
        elif ord(ch) < 128:
            out.append(ord(ch))
        else:
            gid = new_ids[ch]
            i = gid - 224
            p, r = divmod(i, PBASE)
            a, b = divmod(r, CBASE)
            out += bytes((p + 1, CONT[a], CONT[b]))
    return bytes(out)


def main():
    charset = json.loads((OUT / "full_charset_v1.1.json").read_text(encoding="utf-8"))
    new_ids = {ch: int(v) for ch, v in charset["new_ids"].items()}
    movie = json.loads((OUT / "movie_subtitles_wrapped_v11.json").read_text(encoding="utf-8"))
    bykey = {(r["movie_index"], r["subtitle_index"]): r for r in movie}
    raw = BASE.read_bytes()
    print("base", len(raw), "last bytes", raw[-32:])
    # preserve exact bytes; the file is a DOS/Windows CP1252-ish single-byte file
    s = raw.decode("latin1")
    pat = re.compile(r"(?m)^([ \t]*movie(\d+)_text\[(\d+)\][ \t]*=[ \t]*)([^\r\n]*)(\r?)$")
    seen = []
    missing = []
    def repl(m):
        prefix, mi, si, val, cr = m.groups()
        key = (int(mi), int(si))
        r = bykey.get(key)
        if r is None:
            missing.append(key); return m.group(0)
        parts = val.split(",", 6)
        if len(parts) != 7:
            raise SystemExit("bad movie fields %r" % key)
        # ensure numeric fields untouched
        enc = bytes.fromhex(r["enc_hex"])
        if b"\r" in enc or b"\n" in enc or b"\x00" in enc:
            raise SystemExit("bad encoded subtitle bytes %r" % (key,))
        seen.append(key)
        return prefix + ",".join(parts[:6]) + "," + enc.decode("latin1") + cr
    out = pat.sub(repl, s)
    if len(seen) != 320:
        raise SystemExit("movie subtitle replacements %d (missing %r)" % (len(seen), missing[:5]))
    if len(set(seen)) != 320:
        raise SystemExit("duplicate movie subtitle keys")
    blob = out.encode("latin1")
    (OUT / "MENU_v1.1.INI").write_bytes(blob)
    print("movie lines replaced", len(seen), "size", len(blob), "delta", len(blob) - len(raw))


if __name__ == "__main__":
    main()

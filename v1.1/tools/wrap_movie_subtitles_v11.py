# -*- coding: utf-8 -*-
"""Insert hard-break spaces for the game's movie subtitle wrapper.

Redguard breaks movie subtitles only at ASCII spaces, starting a scan roughly
35 bytes after the previous break.  Chinese has no spaces, so a long
translation becomes one huge line that is centred far off-screen.  This
script mirrors the game's b4485 helper and adds ASCII spaces at balanced
character boundaries.  The game converts those spaces to NUL line terminators
at runtime; the original final translation (movie_third.json) is not changed.
"""
from __future__ import annotations

import json
import struct
import sys
from pathlib import Path

from _workspace import BUILD, OUT, TEXT

import fnt_rw as R  # noqa: E402

CONT = list(range(0x0E, 0x1A)) + list(range(0x1B, 0x20)) + [0x7F]
CBASE = len(CONT)
PBASE = CBASE * CBASE
MAX_WIDTH = 560   # pixels; original English subtitle lines reach about 592


def load():
    charset = json.loads((OUT / "full_charset_v1.1.json").read_text(encoding="utf-8"))
    ids = {ch: int(v) for ch, v in charset["new_ids"].items()}
    _raw, secs = R.load(str(OUT / "REDSEL.FNT"))
    count = struct.unpack_from("<H", secs[0][1], 48)[0]
    glyphs, _ = R.parse_glyphs(secs[2][1], count)
    return ids, glyphs


def encode(s, ids):
    out = bytearray()
    for ch in s:
        if ord(ch) < 128:
            out.append(ord(ch))
        else:
            i = ids[ch] - 224
            p, r = divmod(i, PBASE)
            a, b = divmod(r, CBASE)
            out += bytes((p + 1, CONT[a], CONT[b]))
    return bytes(out)


def simulate(encoded):
    """Mirror FUN_000b4485 after its space replacements: return byte cuts."""
    i = 35
    cuts = []
    while i < len(encoded) - 1:
        if encoded[i] == 0x20:
            cuts.append(i)
            i += 36
        else:
            i += 1
    starts = [0] + [c + 1 for c in cuts]
    ends = cuts + [len(encoded)]
    return list(zip(starts, ends)), cuts


def glyph_width(ch, ids, glyphs):
    gid = ord(ch) - 32 if ord(ch) < 128 else ids[ch]
    return glyphs[gid][3] + 1


def wrap(zh, ids, glyphs):
    chars = list(zh)
    for _round in range(1000):
        s = "".join(chars)
        enc = encode(s, ids)
        segs, cuts = simulate(enc)
        bad = None
        for start, end in segs:
            # decode line width directly from its text by walking the char-to-byte map
            pass
        # Build byte offsets of every character boundary in the current text.
        boundaries = [0]
        for ch in chars:
            boundaries.append(boundaries[-1] + len(encode(ch, ids)))
        if boundaries[-1] != len(enc):
            raise AssertionError("boundary mismatch")
        for start, end in segs:
            lo = next(i for i, b in enumerate(boundaries) if b >= start)
            hi = next(i for i, b in enumerate(boundaries) if b >= end)
            w = sum(glyph_width(ch, ids, glyphs) for ch in chars[lo:hi])
            if w > MAX_WIDTH:
                # choose the longest prefix of this segment that fits
                acc = 0
                cut_at = None
                for j in range(lo, hi):
                    cw = glyph_width(chars[j], ids, glyphs)
                    if acc + cw > MAX_WIDTH and j > lo:
                        cut_at = j
                        break
                    acc += cw
                if cut_at is None:
                    raise AssertionError("cannot find subtitle cut")
                # the game looks for a space at or after previous cut+36
                if boundaries[cut_at] < start + 35:
                    raise AssertionError("subtitle cut too early for game wrapper")
                if cut_at >= len(chars) or chars[cut_at] == " ":
                    cut_at -= 1
                chars.insert(cut_at, " ")
                bad = (start, end, w)
                break
        if bad is None:
            return s, enc, segs
    raise AssertionError("subtitle wrap did not converge")


def main():
    ids, glyphs = load()
    movie = json.loads((TEXT / "03_translation_draft" / "third_pass" / "final" / "movie_third.json").read_text(encoding="utf-8"))
    out = []
    from collections import Counter
    lines_dist = Counter()
    widths = []
    for r in movie:
        wrapped, enc, segs = wrap(r["zh"], ids, glyphs)
        # validate exact game simulation
        segs2, cuts2 = simulate(enc)
        if len(cuts2) != len(segs) - 1:
            raise AssertionError("cut count mismatch")
        wlist = []
        for start, end in segs2:
            # find chars covering that segment
            boundaries = [0]
            for ch in wrapped:
                boundaries.append(boundaries[-1] + len(encode(ch, ids)))
            lo = next(i for i, b in enumerate(boundaries) if b >= start)
            hi = next(i for i, b in enumerate(boundaries) if b >= end)
            wlist.append(sum(glyph_width(ch, ids, glyphs) for ch in wrapped[lo:hi]))
        if max(wlist) > MAX_WIDTH:
            raise AssertionError("line too wide after wrap")
        lines_dist[len(segs2)] += 1
        widths.append(max(wlist))
        out.append(dict(movie_index=r["movie_index"], subtitle_index=r["subtitle_index"],
                        zh_plain=r["zh"], zh_wrapped=wrapped, enc_hex=enc.hex(),
                        lines=len(segs2), max_width=max(wlist)))
    (OUT / "movie_subtitles_wrapped_v11.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    with (OUT / "movie_subtitles_wrapped_v11.tsv").open("w", encoding="utf-8", newline="") as f:
        f.write("movie_index\tsubtitle_index\tlines\tmax_width\tzh_wrapped\n")
        for x in out:
            f.write("%d\t%d\t%d\t%d\t%s\n" % (x["movie_index"], x["subtitle_index"], x["lines"], x["max_width"], x["zh_wrapped"].replace("\t", " ")))
    print("wrapped subtitles", len(out), "line-count dist", dict(lines_dist), "max width", max(widths))
    for x in out:
        if x["lines"] > 1 and x["movie_index"] == 0 and x["subtitle_index"] < 20:
            print("sample", x["movie_index"], x["subtitle_index"], x["lines"], x["max_width"], x["zh_wrapped"])


if __name__ == "__main__":
    main()

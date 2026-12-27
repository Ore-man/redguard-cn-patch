# -*- coding: utf-8 -*-
"""Build the full-text charset and re-encode the final UI strings into it.

The v1.1 full-text codec uses all lead bytes 1..8 as three-byte glyph codes:
    lead 1..8 + two continuation bytes
    glyph_id = 224 + (lead-1)*324 + c1*18 + c2
Continuation alphabet: 0x0E..0x19, 0x1B..0x1F, 0x7F.  It deliberately
excludes 0x1A (DOS text-mode EOF / Ctrl-Z), because movie subtitles live in
the text-mode MENU.INI file.  Capacity = 8*18*18 = 2592 glyphs.
"""
from __future__ import annotations

import json
from collections import Counter
from pathlib import Path

from _workspace import BUILD, OUT, TEXT, UI

OUT.mkdir(parents=True, exist_ok=True)

FINAL = TEXT / "03_translation_draft" / "third_pass" / "final"
CONT = list(range(0x0E, 0x1A)) + list(range(0x1B, 0x20)) + [0x7F]
LEADS = list(range(1, 9))
BASE = 224
CBASE = len(CONT)
PBASE = CBASE * CBASE


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def dump(path, obj):
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=1), encoding="utf-8")


def encode(s, new_ids):
    out = bytearray()
    for ch in s:
        if ch in ("\n", "\r", "\t"):
            out.append(ord(ch))
            continue
        if ord(ch) < 128:
            out.append(ord(ch))
            continue
        gid = new_ids[ch]
        i = gid - BASE
        p, r = divmod(i, PBASE)
        a, b = divmod(r, CBASE)
        if not (0 <= p < len(LEADS)):
            raise ValueError("glyph id out of range: %r %d" % (ch, gid))
        out += bytes((LEADS[p], CONT[a], CONT[b]))
    return bytes(out)


def display_width(ch):
    return 0.5 if ord(ch) < 128 else 1.0


CLOSING = set("，。！？；：、）》】」』”’…—")


def wrap_text(s, limit):
    lines = []
    cur = ""
    units = 0.0
    for ch in s:
        if ch == "\n":
            lines.append(cur)
            cur = ""
            units = 0.0
            continue
        u = display_width(ch)
        if cur and units + u > limit and ch not in CLOSING:
            lines.append(cur)
            cur = ""
            units = 0.0
        cur += ch
        units += u
    if cur or not lines:
        lines.append(cur)
    return "\n".join(lines)


def main():
    old_ui = load(UI / "ui_translations.json")
    oldcharset = load(UI / "ui_charset.json")
    rtx = load(FINAL / "rtx_all_third.json")
    movie = load(FINAL / "movie_third.json")
    book = load(FINAL / "book_documents_third.json")
    bytag = {r["tag"]: r for r in rtx}

    # --- update UI catalogue text/wrapping from the final proofread text ---
    new_ui = []
    unchanged_wrap_mismatch = []
    changed_ui = []
    for x in old_ui:
        y = dict(x)
        final = bytag[x["tag"]]
        desired = final["zh"]
        cats = x.get("cats", [])
        if desired != x["zh"]:
            changed_ui.append(x["tag"])
        if "item_name" in cats:
            wrapped = wrap_text(desired, 5.0)
        elif "item_desc" in cats:
            wrapped = wrap_text(desired, 10.0)
        else:
            wrapped = desired
        if desired == x["zh"] and wrapped != x["wrapped"]:
            unchanged_wrap_mismatch.append((x["tag"], x["wrapped"], wrapped))
        y["zh"] = desired
        y["wrapped"] = wrapped
        new_ui.append(y)
    print("UI changed from v1.0:", len(changed_ui), changed_ui)
    print("unchanged wrap mismatches:", len(unchanged_wrap_mismatch), unchanged_wrap_mismatch[:10])
    if unchanged_wrap_mismatch:
        # The old encoded UI record used manually curated line breaks. For
        # unchanged strings keep the existing wrapped bytes to avoid needless
        # visual regressions; only the 12 changed strings need re-wrap.
        oldby = {x["tag"]: x for x in old_ui}
        for y in new_ui:
            o = oldby[y["tag"]]
            if y["zh"] == o["zh"] and y["wrapped"] != o["wrapped"]:
                y["wrapped"] = o["wrapped"]

    # --- collect every glyph needed by display text ---
    chars = set()
    def add_chars(s):
        for ch in s:
            if ord(ch) > 127:
                chars.add(ch)
    for x in new_ui:
        add_chars(x["wrapped"])
    for r in rtx:
        if r.get("status") == "三校":
            add_chars(r["zh"])
    for r in movie:
        add_chars(r["zh"])
    # Book text is stored in TEXBSI image pages rather than ENGLISH.RTX and is
    # not part of the v1.1 runtime text patch; do not reserve its rare runic
    # characters in the dialogue font.

    # stable ordering: by codepoint
    ranked = sorted(chars, key=ord)
    capacity = len(LEADS) * PBASE
    if len(ranked) > capacity:
        raise SystemExit("glyph capacity exceeded: %d > %d" % (len(ranked), capacity))
    new_ids = {ch: BASE + i for i, ch in enumerate(ranked)}
    disabled_id = BASE + len(ranked)
    N = disabled_id + 1
    charset = {
        "legacy_count": oldcharset.get("legacy_count"),
        "legacy_ids": oldcharset["legacy_ids"],
        "new_count": len(ranked),
        "new_ids": new_ids,
        "two_byte_ids": {},
        "three_byte_ids": new_ids,
        "N": N,
        "disabled_id": disabled_id,
        "prefix2_bytes": [],
        "prefix3_bytes": LEADS,
        "continuation_bytes": CONT,
        "capacity": capacity,
        "all_chars": ranked,
        "scheme": "v1.1 all-three-byte: 8 leads * 18*18 (Ctrl-Z-free continuation), base 224",
    }
    dump(OUT / "full_charset_v1.1.json", charset)

    # --- encode new UI catalogue ---
    for x in new_ui:
        b = encode(x["wrapped"], new_ids)
        x["enc_hex"] = b.hex()
        x["enc_len"] = len(b)
        x["fits_in_place"] = len(b) <= x["orig_len"]
        x["needs_append"] = len(b) > x["orig_len"]
        x["glyph_ids"] = sorted({new_ids[ch] for ch in x["wrapped"] if ord(ch) > 127})
    dump(OUT / "ui_translations_v1.1.json", new_ui)
    print("chars", len(ranked), "N", N, "disabled", disabled_id, "capacity", capacity)
    print("ui items", len(new_ui), "appends", sum(1 for x in new_ui if x["needs_append"]))

    # sanity: roundtrip the Python encoder/decoder formula
    def decode_pos(b):
        # Only checks 3-byte glyph sequences; ASCII/newlines are returned directly.
        out = []
        i = 0
        while i < len(b):
            v = b[i]
            if 1 <= v <= 8:
                a = CONT.index(b[i + 1])
                c = CONT.index(b[i + 2])
                out.append(BASE + (v - 1) * PBASE + a * CBASE + c)
                i += 3
            else:
                out.append(chr(v))
                i += 1
        return out
    allok = True
    for x in new_ui:
        seq = decode_pos(bytes.fromhex(x["enc_hex"]))
        # reconstruct chars only to validate count; detailed roundtrip below via mapping
        gids = [v for v in seq if isinstance(v, int)]
        want = [new_ids[ch] for ch in x["wrapped"] if ord(ch) > 127]
        if gids != want:
            allok = False
            print("UI ROUNDTRIP FAIL", x["tag"])
            break
    print("ui roundtrip", allok)


if __name__ == "__main__":
    main()

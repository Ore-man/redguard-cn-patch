# -*- coding: utf-8 -*-
"""Assemble the v1.1 RTX target list (all visible RTX text + final UI strings)."""
from __future__ import annotations

import json
from pathlib import Path

from _workspace import BUILD, OUT, TEXT

CONT = list(range(0x0E, 0x1A)) + list(range(0x1B, 0x20)) + [0x7F]
CBASE = len(CONT)
PBASE = CBASE * CBASE


def load(p):
    return json.loads(p.read_text(encoding="utf-8"))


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
    charset = load(OUT / "full_charset_v1.1.json")
    new_ids = {ch: int(v) for ch, v in charset["new_ids"].items()}
    new_ids_inv = {v: k for k, v in new_ids.items()}
    ui = load(OUT / "ui_translations_v1.1.json")
    final = load(TEXT / "03_translation_draft" / "third_pass" / "final" / "rtx_all_third.json")
    inv = {r["tag"]: r for r in load(TEXT / "01_text_inventory" / "rtx_entries.json")}
    out = []
    missing_ui = []
    for r in final:
        tag = r["tag"]
        u = next((x for x in ui if x["tag"] == tag), None)
        if u is not None:
            if u["zh"] != r["zh"]:
                raise SystemExit("final/UI text mismatch for %s: %r != %r" % (tag, r["zh"], u["zh"]))
            enc = bytes.fromhex(u["enc_hex"])
            out.append(dict(tag=tag, type=r["type"], orig_len=u["orig_len"], enc_hex=u["enc_hex"],
                            zh=u["wrapped"], source=r["text"], status="ui"))
        elif "音效" in (r.get("status") or ""):
            continue
        else:
            enc = encode(r["zh"], new_ids)
            out.append(dict(tag=tag, type=r["type"], orig_len=int(inv[tag]["text_len"]),
                            enc_hex=enc.hex(), zh=r["zh"], source=r["text"], status="text"))
    # defensive checks
    if len(out) != 4831:
        raise SystemExit("unexpected target count: %d" % len(out))
    if sum(1 for x in out if x["status"] == "ui") != 396:
        raise SystemExit("unexpected UI target count")
    for x in out:
        if not x["enc_hex"] or b"\x00" in bytes.fromhex(x["enc_hex"]):
            raise SystemExit("bad enc for %s" % x["tag"])
        # every non-ASCII source char must roundtrip to its assigned glyph id
        b = bytes.fromhex(x["enc_hex"])
        i = 0
        text = []
        while i < len(b):
            if 1 <= b[i] <= 8:
                a = CONT.index(b[i + 1]); d = CONT.index(b[i + 2])
                gid = 224 + (b[i] - 1) * PBASE + a * CBASE + d
                text.append(new_ids_inv[gid])
                i += 3
            else:
                text.append(chr(b[i])); i += 1
        if "".join(text) != x["zh"]:
            raise SystemExit("RTX roundtrip mismatch for %s" % x["tag"])
    (OUT / "rtx_targets_v1.1.json").write_text(
        json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    print("targets", len(out), "UI", sum(1 for x in out if x["status"] == "ui"),
          "text", sum(1 for x in out if x["status"] == "text"))
    print("enc bytes", sum(len(bytes.fromhex(x["enc_hex"])) for x in out))


if __name__ == "__main__":
    main()

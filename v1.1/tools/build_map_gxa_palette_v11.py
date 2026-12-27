# -*- coding: utf-8 -*-
"""Rebuild MAPMAP.GXA with the original map palette.

The map screen does not tolerate arbitrary palette indices (the original map
uses only 62 indices from its palette; other entries are reserved/dynamic).
Keep the original BPAL byte-for-byte and remap the 2560x1920 illustration to
those original coloured indices.
"""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageEnhance

from _workspace import BUILD, OUT, UI

import gxa_util  # noqa: E402

ORIG = UI / "originals" / "MAPMAP.GXA"
SRC = UI / "人工翻译图片" / "_map4CN.png"
DST = OUT / "MAPMAP.GXA"
PREVIEW = OUT / "map_palette_preview.png"


def main():
    ob = ORIG.read_bytes()
    secs = gxa_util.split_sections(ob)
    sd = dict(secs)
    palette = sd[b"BPAL"]
    ofr = gxa_util.parse_frames(sd)
    if len(ofr) != 1 or ofr[0]["w"] != 640 or ofr[0]["h"] != 480:
        raise SystemExit("unexpected original map")
    orig_idx = np.frombuffer(ofr[0]["data"], dtype=np.uint8)
    used = sorted(set(int(x) for x in orig_idx))
    if 0 in used:
        raise SystemExit("original map unexpectedly uses index 0")
    pal = np.frombuffer(palette, dtype=np.uint8).reshape(256, 3).astype(np.int32) * 4
    # only indices actually used by the original, working map are safe
    colors = pal[used]
    # choose one lowest original index for each distinct safe RGB
    uniq = {}
    for idx, rgb in zip(used, colors):
        key = tuple(int(x) for x in rgb)
        uniq.setdefault(key, idx)
    safe_colors = np.array(list(uniq.keys()), dtype=np.int32)
    safe_indices = np.array([uniq[tuple(c)] for c in safe_colors], dtype=np.uint8)
    print("safe colours", len(safe_colors), "from used indices", len(used))
    im = Image.open(SRC).convert("RGB")
    if im.size != (2560, 1920):
        raise SystemExit("unexpected map source size")
    small = im.resize((640, 480), Image.Resampling.LANCZOS)
    small = ImageEnhance.Sharpness(small).enhance(1.12)
    arr = np.asarray(small, dtype=np.int32).reshape(-1, 3)
    # nearest original-safe palette color; chunk to bound memory
    out = np.empty(len(arr), dtype=np.uint8)
    for start in range(0, len(arr), 32768):
        a = arr[start:start + 32768]
        d = ((a[:, None, :] - safe_colors[None, :, :]) ** 2).sum(axis=2)
        out[start:start + len(a)] = safe_indices[d.argmin(axis=1)]
    idx = out.reshape(480, 640)
    frame = dict(ofr[0]); frame["data"] = idx.tobytes()
    gxa = gxa_util.build_gxa(ob, [frame], palette)
    DST.write_bytes(gxa)
    rgb = pal[idx]
    Image.fromarray(rgb.astype(np.uint8), "RGB").save(PREVIEW)
    report = dict(output=str(DST), preview=str(PREVIEW), size=len(gxa),
                  sha256=hashlib.sha256(gxa).hexdigest(),
                  original_gxa_sha256=hashlib.sha256(ob).hexdigest(),
                  source_image_sha256=hashlib.sha256(SRC.read_bytes()).hexdigest(),
                  safe_indices=len(safe_colors), colors_used=int(len(set(idx.flatten()))),
                  index0_count=int((idx == 0).sum()), palette_preserved=True,
                  palette_sha256=hashlib.sha256(palette).hexdigest())
    (OUT / "map_palette_v11_manifest.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Overlay a translated label layer on an original Redguard MAPMAP.GXA.

The original English map pixels are preserved outside the added halo/text
mask.  The label list comes from an external JSON file, for example:

    [
      {"zh": "Example", "center": [95, 27], "size": 15, "angle": 9.4}
    ]

The actual label list used by the UI v1.0 build is a translation input and is
therefore not part of this repository.  Coordinates are in map pixels; angle
is the visual counter-clockwise rotation in degrees.

Requires: Pillow, numpy, opencv-python-headless, fonttools.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw

import gxa_util
from texture_text import MixedFont

TEXT_RGBA = (69, 43, 16, 255)
HALO_RGBA = (236, 213, 169, 255)


def overlay(src_path: Path, labels_path: Path, out_path: Path, primary: Path,
            fallback: Path, preview_path: Path | None = None):
    labels = json.loads(labels_path.read_text(encoding="utf-8-sig"))
    if not isinstance(labels, list):
        raise SystemExit("labels JSON must be a list")
    b = src_path.read_bytes()
    secs = gxa_util.split_sections(b)
    sd = dict(secs)
    pal = sd[b"BPAL"]
    frames = gxa_util.parse_frames(sd)
    if len(frames) != 1 or frames[0]["comp"] != 0:
        raise SystemExit("unexpected MAPMAP.GXA layout")
    fr = frames[0]
    w, h = fr["w"], fr["h"]
    idx = np.frombuffer(fr["data"], dtype=np.uint8).reshape(h, w)
    pal_rgb = np.frombuffer(pal, dtype=np.uint8).reshape(256, 3).astype(np.int32) * 4
    rgb = pal_rgb[idx].astype(np.uint8)

    # Render each translated label, rotate it to follow the original label.
    layer = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    for lab in labels:
        zh = lab["zh"]
        size = int(lab["size"])
        center = lab["center"]
        angle = float(lab.get("angle", 0.0))
        mf = MixedFont(str(primary), str(fallback), size)
        tw = mf.width(zh)
        th = mf.height()
        pad = 6
        tmp = Image.new("RGBA", (int(tw + pad * 2 + 1), int(th + pad * 2 + 1)), (0, 0, 0, 0))
        td = ImageDraw.Draw(tmp)
        mf.draw_centered(td, (tmp.width / 2, tmp.height / 2), zh, TEXT_RGBA)
        if angle:
            tmp = tmp.rotate(angle, resample=Image.BICUBIC, expand=True)
        px = int(round(center[0] - tmp.width / 2))
        py = int(round(center[1] - tmp.height / 2))
        layer.alpha_composite(tmp, (px, py))
    text_alpha = np.array(layer)[:, :, 3]

    # Light parchment-colored halo for legibility on the illustrated map.
    halo_alpha = cv2.dilate(text_alpha, np.ones((3, 3), np.uint8), iterations=2)
    edit_mask = (halo_alpha > 0) | (text_alpha > 0)

    work = Image.fromarray(rgb, "RGB").convert("RGBA")
    halo = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    halo.putalpha(Image.fromarray(halo_alpha, "L"))
    halo_rgb = Image.new("RGB", (w, h), HALO_RGBA[:3])
    halo = halo_rgb.convert("RGBA")
    halo.putalpha(Image.fromarray(halo_alpha, "L"))
    work.alpha_composite(halo)
    work.alpha_composite(layer)
    edited = np.array(work.convert("RGB"))

    # Preserve all original pixels outside the added Chinese labels and halo.
    vals = pal_rgb[1:]
    ys, xs = np.where(edit_mask)
    out_idx = idx.copy()
    if len(ys):
        src = edited[ys, xs].astype(np.int32)
        d = ((src[:, None, :] - vals[None, :, :]) ** 2).sum(axis=2)
        out_idx[ys, xs] = np.arange(1, 256)[d.argmin(axis=1)]
    frames[0]["data"] = out_idx.tobytes()
    out_path.write_bytes(gxa_util.build_gxa(b, frames, pal))
    if preview_path:
        out_rgb = pal_rgb[out_idx].astype(np.uint8)
        Image.fromarray(out_rgb, "RGB").save(preview_path)
    return out_idx, idx, edit_mask


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--input", type=Path, required=True, help="original system/MAPMAP.GXA")
    ap.add_argument("--labels", type=Path, required=True, help="external label JSON (not included)")
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--primary", type=Path, required=True, help="primary TrueType font")
    ap.add_argument("--fallback", type=Path, required=True, help="fallback TrueType font")
    ap.add_argument("--preview", type=Path)
    args = ap.parse_args()
    overlay(args.input, args.labels, args.out, args.primary, args.fallback, args.preview)
    print("wrote", args.out)


if __name__ == "__main__":
    main()

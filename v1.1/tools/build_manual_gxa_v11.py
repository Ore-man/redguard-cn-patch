# -*- coding: utf-8 -*-
"""Encode the user's full-colour title/map illustrations as 640x480 GXA.

GXA is one raw 8-bit indexed frame plus a 256x3 palette of 6-bit RGB values.
The original container sections (BMHD layout, etc.) are kept as a template.
Index 0 is left unused to avoid depending on the original title image's use
of palette entry 0 as transparent/black.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

from PIL import Image, ImageEnhance
import numpy as np

from _workspace import BUILD, OUT, UI

import gxa_util  # noqa: E402

TARGETS = {
    "STARTUP2.GXA": dict(
        source=UI / "originals" / "STARTUP2.GXA",
        image=UI / "人工翻译图片" / "_title4CN.png",
        name="title",
    ),
    "MAPMAP.GXA": dict(
        source=UI / "originals" / "MAPMAP.GXA",
        image=UI / "人工翻译图片" / "_map4CN.png",
        name="map",
    ),
}


def quantize_image(path: Path, dither: bool):
    im = Image.open(path).convert("RGB")
    if im.size != (2560, 1920):
        raise SystemExit("unexpected source image size: %r" % (im.size,))
    small = im.resize((640, 480), Image.Resampling.LANCZOS)
    # Text on the map benefits slightly from light sharpening after LANCZOS.
    small = ImageEnhance.Sharpness(small).enhance(1.12)
    method = Image.Quantize.MEDIANCUT
    dither_mode = Image.Dither.FLOYDSTEINBERG if dither else Image.Dither.NONE
    q = small.quantize(colors=255, method=method, dither=dither_mode)
    pal = list(q.getpalette() or [])
    pal = (pal + [0] * (255 * 3 - len(pal)))[:255 * 3]
    idx = np.frombuffer(q.tobytes(), dtype=np.uint8).astype(np.uint16) + 1
    if idx.min() < 1 or idx.max() > 255:
        raise SystemExit("palette shift out of range")
    # 6-bit RGB values, index 0 reserved/unused black
    pal6 = [0, 0, 0]
    for i in range(255):
        for c in pal[i * 3:i * 3 + 3]:
            pal6.append(max(0, min(63, round(c * 63 / 255))))
    palette = bytes(pal6)
    if len(palette) != 768:
        raise SystemExit("bad palette length")
    return idx.astype(np.uint8).reshape(480, 640), palette


def preview(indices: np.ndarray, palette: bytes, path: Path):
    pal = np.frombuffer(palette, dtype=np.uint8).reshape(256, 3).astype(np.int32) * 4
    rgb = pal[indices].astype(np.uint8)
    Image.fromarray(rgb, "RGB").save(path)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dither", action="store_true", help="use Floyd-Steinberg dithering")
    ap.add_argument("--out-dir", type=Path, default=OUT)
    args = ap.parse_args()
    args.out_dir.mkdir(parents=True, exist_ok=True)
    report = {}
    for filename, t in TARGETS.items():
        orig = t["source"].read_bytes()
        img_bytes = t["image"].read_bytes()
        indices, palette = quantize_image(t["image"], args.dither)
        secs = dict(gxa_util.split_sections(orig))
        frames = gxa_util.parse_frames(secs)
        if len(frames) != 1 or frames[0]["w"] != 640 or frames[0]["h"] != 480:
            raise SystemExit("unexpected source GXA frame layout: %s" % filename)
        frame = dict(frames[0])
        frame["data"] = indices.tobytes()
        gxa = gxa_util.build_gxa(orig, [frame], palette)
        out_path = args.out_dir / filename
        out_path.write_bytes(gxa)
        png_path = args.out_dir / (t["name"] + "_preview.png")
        preview(indices, palette, png_path)
        report[filename] = dict(
            output=str(out_path), preview=str(png_path), size=len(gxa),
            sha256=hashlib.sha256(gxa).hexdigest(),
            source_gxa_sha256=hashlib.sha256(orig).hexdigest(),
            source_image_sha256=hashlib.sha256(img_bytes).hexdigest(),
            source_image=t["image"].as_posix(),
            dither=args.dither, width=640, height=480, colors_used=int(indices.max()),
            index0_count=int((indices == 0).sum()),
            palette_sha256=hashlib.sha256(palette).hexdigest(),
        )
        print(filename, "size", len(gxa), "sha", report[filename]["sha256"])
    (args.out_dir / "manual_gxa_v11_manifest.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()

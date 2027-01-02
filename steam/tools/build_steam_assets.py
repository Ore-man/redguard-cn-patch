#!/usr/bin/env python3
"""Build the private Steam v1.0.1 payload from clean Steam and licensed GOG inputs.

The public repository stores this builder but no translated data, game assets,
or final patched binaries.  Outputs stay in the private workspace.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shutil
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BUILDDEPS = os.environ.get("REDGUARD_BUILDDEPS")
if BUILDDEPS:
    sys.path.insert(0, BUILDDEPS)
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import fnt_rw as R  # noqa: E402
from glyph_raster import render_glyph_cell  # noqa: E402
import patch_rg_steam  # noqa: E402
from PIL import Image, ImageEnhance  # noqa: E402
import numpy as np  # noqa: E402
import gxa_util  # noqa: E402


VERSION = "1.0.1"
RELEASE_DATE = "2027-01-02"
STEAM_ORIGINAL = {
    "RG.EXE": (4241144, "43450fb0fa82091fe4e4e9ad73e16fc35586c1091a25f11cec07d18078255097"),
    "ENGLISH.RTX": (184687877, "af94a5a70ef5965a7e5d949a767a13c70943b95df1a314baa181c9cc6f35a56c"),
    "MENU.INI": (42023, "f44d2d267e0edd37e6be299f92fee15542b8d3d978a71c7e9ffc3368f0b16c0a"),
    "KEYS.INI": (3034, "a3cf874dc74345fe387d28d96880453f6ed2f3c323f24c85bc48bd28bce9ed51"),
    "SYSTEM.INI": (5230, "6dae947b2b224d4f6a90d4831b4c9c4707f5bc0b49c1401297e5a9f95d5bf898"),
    "fonts/FONTSEL.FNT": (36020, "e6ebf92f34283342aced485fdf0da835a9d3ae270559de400ebad6d2cbecc4f8"),
    "fonts/FONTNORM.FNT": (33509, "d7bb58a8d1cf3da4d307b516c5e51d6e9f3762981be8c42875b33eae0d6ae54a"),
    "fonts/FONTSELS.FNT": (13632, "302d53c84380d3d20cf2f823d27b057c3aed39097c1e5649e57ce702379b4289"),
    "fonts/FONTNORS.FNT": (11346, "67dc704d64e5aac5a7f1d15ef1d5025ea3794b72df8194778faa87f400be29d9"),
    "fonts/REDSEL.FNT": (34108, "c68b5bb5d88ac8df7ae0a861aa9ad1d1651a932370cab487ae6fdd4ef8e1ccbb"),
    "system/STARTUP2.GXA": (308048, "6835d526521bafe119d32beaae0732e53e22e0fea43389c242358550ce1a3518"),
    "system/MAPMAP.GXA": (308048, "9841086f776cb28e7a689ab5e631be5a49c1a326b12d45cb78b94ad77d876bce"),
}
GOG_FINAL = {
    "REDSEL.FNT": (1071155, "c7c4f0938beb72709348baa7e1c7f44b0ff63c1502dfc3659201765fd66e9f3a"),
    "MAPMAP.GXA": (308048, "1758bf3e0a3810d71fa63c89da6472aedd8e2bc28cb221cbb9728f06f8bb910c"),
    "MENU.INI": (43037, "fb631d689b88eb72fbf66d34ce9364d05033e4fbcdbf344f2a4c7fe128945d32"),
    "REPAIR_RTX.rtxp": (99230118, "e031bd7b132887e11d9160b00866ce13342102affd21fec49be0afb90d74aec2"),
    "ENGLISH_v1.1.RTX": (283697346, "25d53e6eba413af14c98b8120bcf5c2a2e0ae676e3f4ff4d48431c2b79b6c6d9"),
}
LEGACY_COUNT = 224
STEAM_TITLE_SHA256 = "bd5947aa4f1821f5adef5b727536fa5d7de483e3be9cdaca6a33b7db3a18b267"
STEAM_SYSTEM_SHA256 = "d4b6ea79413eb24ff0e9f0d092117dd41c7c1a232067064afeb7ca02b5a2600a"
FONT_SPECS = {
    "FONTSEL.FNT": (4, [114, 116, 119, 121], 18, 20, 21, 122),
    "FONTNORM.FNT": (5, [137, 135, 133, 131], 19, 19, 19, None),
    "FONTSELS.FNT": (1, [114, 116, 119, 121], 12, 14, 15, 122),
    "FONTNORS.FNT": (2, [137, 135, 133, 131], 11, 11, 11, None),
}


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        while True:
            chunk = f.read(1024 * 1024)
            if not chunk:
                break
            h.update(chunk)
    return h.hexdigest()


def require_file(path: Path, size: int | None, sha: str | None, label: str) -> Path:
    if not path.is_file():
        raise SystemExit("missing %s: %s" % (label, path))
    if size is not None and path.stat().st_size != size:
        raise SystemExit("%s size mismatch: %d != %d" % (label, path.stat().st_size, size))
    if sha is not None and sha256_file(path) != sha:
        raise SystemExit("%s hash mismatch: %s" % (label, path))
    return path


def build_legacy_font(source: Path, charset: dict, ttf: Path, font_name: str) -> tuple[bytes, int]:
    top, ramp, base_size, cell_w, cell_h, outline = FONT_SPECS[font_name]
    _raw, secs = R.load(str(source))
    secs = [list(s) for s in secs]
    fh = bytearray(secs[0][1])
    start = struct.unpack_from("<H", fh, 46)[0]
    count = struct.unpack_from("<H", fh, 48)[0]
    if start != 32:
        raise SystemExit("%s: unexpected character_start %d" % (font_name, start))
    # Steam's UI fonts contain 208 glyphs; GOG's Chinese v1.0 layout uses the
    # full 224-slot range (32..255).  Preserve every original Steam glyph and
    # append blank slots before rasterizing the legacy Chinese glyphs.
    gs, used = R.parse_glyphs(secs[2][1], count)
    if used != len(secs[2][1]):
        raise SystemExit("%s: FBMP has trailing data" % font_name)
    while len(gs) < LEGACY_COUNT:
        gs.append([0, 0, 0, 1, 1, b"\x00"])
    legacy_ids = {ch: int(idx) for ch, idx in charset["legacy_ids"].items()}
    replaced = 0
    for ch, idx in legacy_ids.items():
        if idx < 0 or idx >= LEGACY_COUNT:
            raise SystemExit("%s: legacy slot out of range %s=%d" % (font_name, ch, idx))
        px = render_glyph_cell(ch, ramp, base_size, cell_w, cell_h, outline, font_path=ttf)
        gs[idx] = [1, 0, top, cell_w, cell_h, px]
        replaced += 1
    struct.pack_into("<H", fh, 48, LEGACY_COUNT)
    secs[0][1] = bytes(fh)
    secs[2] = [b"FBMP", R.build_glyphs(gs)]
    return R.build_sections([(s[0], s[1]) for s in secs]), replaced


def split_crlf(data: bytes) -> list[bytes]:
    return data.split(b"\r\n")


def is_ui_text_line(line: bytes) -> bool:
    return bool(re.match(rb"^text\[\d+\]\s*=", line))


def is_movie_text_line(line: bytes) -> bool:
    return bool(re.match(rb"^movie\d+_text\[\d+\]\s*=", line))


def menu_without_labels_or_movies(data: bytes) -> list[bytes]:
    lines = split_crlf(data)
    kept = []
    in_movies = False
    for line in lines:
        if line.startswith(b"[page"):
            in_movies = line == b"[page3]"
        if in_movies or is_ui_text_line(line) or is_movie_text_line(line):
            continue
        kept.append(line)
    return kept


def verify_menu_compatibility(gog_final: bytes, steam_original: bytes) -> dict:
    if menu_without_labels_or_movies(gog_final) != menu_without_labels_or_movies(steam_original):
        raise SystemExit("final GOG menu non-text structure differs from Steam menu")
    all_lines = split_crlf(gog_final)
    text_count = sum(1 for l in all_lines if is_ui_text_line(l))
    movie_count = sum(1 for l in all_lines if is_movie_text_line(l))
    if text_count != 65 or movie_count != 320:
        raise SystemExit("unexpected menu text counts: %d/%d" % (text_count, movie_count))
    return dict(ui_text_fields=text_count, movie_text_fields=movie_count,
                non_text_lines=len(menu_without_labels_or_movies(gog_final)),
                steam_original_sha256=hashlib.sha256(steam_original).hexdigest())


def merge_keys(gog_chinese: bytes, steam_original: bytes) -> tuple[bytes, dict]:
    label_re = re.compile(rb"^(key\[\d+\]|waiting_message)\s*=\s*(.*)$")
    gog_map = {}
    for line in split_crlf(gog_chinese):
        m = label_re.match(line)
        if m:
            gog_map[m.group(1)] = m.group(2)
    if len(gog_map) != 141:
        raise SystemExit("GOG v1.0 keys: expected 141 label entries, got %d" % len(gog_map))
    out = []
    replaced = 0
    for line in split_crlf(steam_original):
        m = label_re.match(line)
        if m and m.group(1) in gog_map:
            # Preserve Steam's exact spacing around '=' while taking the
            # translated display value from GOG v1.0.
            eq = line.index(b"=")
            out.append(line[:eq + 1] + b" " + gog_map[m.group(1)])
            replaced += 1
        else:
            out.append(line)
    if replaced != 141:
        raise SystemExit("Steam keys: replaced %d labels, expected 141" % replaced)
    return b"\r\n".join(out), dict(label_lines=replaced,
                                   original_sha256=hashlib.sha256(steam_original).hexdigest())


def build_steam_title(original_gxa: bytes, title_png: Path) -> tuple[bytes, dict]:
    """Quantize the Chinese title onto Steam's original title palette.

    The GOG v1.1 title used a fresh 255-colour palette.  On the Steam software
    renderer that palette renders black at startup, whereas the unmodified
    title (which uses all 256 original palette indices) displays correctly.
    Keeping BPAL byte-for-byte and mapping to the original palette gives a
    Steam-compatible title while retaining the Chinese illustration.
    """
    if hashlib.sha256(original_gxa).hexdigest() != STEAM_ORIGINAL["system/STARTUP2.GXA"][1]:
        raise SystemExit("unexpected Steam original STARTUP2.GXA")
    secs = gxa_util.split_sections(original_gxa)
    sd = dict(secs)
    palette = sd[b"BPAL"]
    frames = gxa_util.parse_frames(sd)
    if len(frames) != 1 or frames[0]["w"] != 640 or frames[0]["h"] != 480:
        raise SystemExit("unexpected Steam title layout")
    im = Image.open(title_png).convert("RGB")
    if im.size != (2560, 1920):
        raise SystemExit("unexpected Chinese title source size")
    small = im.resize((640, 480), Image.Resampling.LANCZOS)
    small = ImageEnhance.Sharpness(small).enhance(1.12)
    pal_img = Image.new("P", (1, 1))
    pal_img.putpalette(bytes(min(255, int(c) * 4) for c in palette))
    q = small.quantize(palette=pal_img, dither=Image.Dither.FLOYDSTEINBERG)
    indices = np.frombuffer(q.tobytes(), dtype=np.uint8).reshape(480, 640)
    frame = dict(frames[0])
    frame["data"] = indices.tobytes()
    gxa = gxa_util.build_gxa(original_gxa, [frame], palette)
    if len(gxa) != 308048:
        raise SystemExit("unexpected rebuilt Steam title size")
    return gxa, dict(
        bytes=len(gxa), sha256=hashlib.sha256(gxa).hexdigest(),
        palette_preserved=True, colors_used=int(len(set(indices.flatten()))),
        index0_count=int((indices == 0).sum()),
        source_image_sha256=sha256_file(title_png),
    )


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--steam-game", type=Path, required=True,
                    help="clean Steam Redguard game folder containing RG.EXE")
    ap.add_argument("--rebuild-inputs", type=Path, required=True,
                    help="extracted v1.1 private rebuild inputs")
    ap.add_argument("--gog-final", type=Path, required=True,
                    help="GOG v1.1 final asset folder")
    ap.add_argument("--ui-targets", type=Path, required=True)
    ap.add_argument("--out-dir", type=Path, required=True)
    ap.add_argument("--clean", action="store_true")
    args = ap.parse_args()

    steam_game = args.steam_game
    rebuild = args.rebuild_inputs
    gog_final = args.gog_final
    out = args.out_dir
    ui_charset = rebuild / "Redguard_UI_工作区" / "ui_charset.json"
    ttf = rebuild / "Redguard" / "fonts_test" / "candidates" / "MaShanZheng-Regular.ttf"

    for rel, (size, sha) in STEAM_ORIGINAL.items():
        require_file(steam_game / rel, size, sha, "Steam original " + rel)
    require_file(ui_charset, None, None, "private charset")
    require_file(ttf, None, None, "Ma Shan Zheng TTF")
    require_file(gog_final / "MENU_v1.1.INI", *GOG_FINAL["MENU.INI"], "GOG final menu")
    require_file(gog_final / "REDSEL.FNT", *GOG_FINAL["REDSEL.FNT"], "GOG final REDSEL")
    require_file(gog_final / "MAPMAP.GXA", *GOG_FINAL["MAPMAP.GXA"], "GOG final MAPMAP")
    require_file(gog_final / "ENGLISH.RTX.rtxp", *GOG_FINAL["REPAIR_RTX.rtxp"], "GOG final RTXP")
    gog_keys = require_file(rebuild / "Redguard_UI_工作区" / "final_assets" / "KEYS.INI",
                            None, None, "GOG v1.0 Chinese keys")
    if gog_keys.stat().st_size != 2778:
        raise SystemExit("unexpected GOG v1.0 KEYS.INI size")
    if out.exists() and any(out.iterdir()):
        if not args.clean or not (out / "build_info.json").exists():
            raise SystemExit("output directory is not empty: %s" % out)
        shutil.rmtree(out)
    out.mkdir(parents=True, exist_ok=True)

    # Patched RG.EXE.
    ui_doc = json.loads(args.ui_targets.read_text(encoding="utf-8"))
    if ui_doc.get("format") != "redguard-steam-ui-targets-v1":
        raise SystemExit("unexpected UI targets format")
    if ui_doc.get("source_steam_sha256") != STEAM_ORIGINAL["RG.EXE"][1]:
        raise SystemExit("UI targets baseline mismatch")
    rg_result, rg_summary = patch_rg_steam.patch_exe(
        (steam_game / "RG.EXE").read_bytes(),
        ROOT / "v1.1" / "tools" / "asm",
        ui_doc["entries"],
    )
    (out / "RG.EXE").write_bytes(rg_result)
    (out / "RG_manifest.json").write_text(
        json.dumps(rg_summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    # MENU: final GOG v1.1 menu is structurally identical to Steam's menu.
    gog_menu = (gog_final / "MENU_v1.1.INI").read_bytes()
    steam_menu = (steam_game / "MENU.INI").read_bytes()
    menu_info = verify_menu_compatibility(gog_menu, steam_menu)
    (out / "MENU.INI").write_bytes(gog_menu)

    # KEYS: GOG v1.0 Chinese display labels + Steam bindings/structure.
    keys_bytes, keys_info = merge_keys(gog_keys.read_bytes(), (steam_game / "KEYS.INI").read_bytes())
    (out / "KEYS.INI").write_bytes(keys_bytes)

    # SYSTEM.INI: Steam ships with dialog_print_text=0 (subtitles disabled),
    # whereas GOG ships with 1.  The patch has to make Chinese subtitles
    # visible without requiring the user to visit the Options page, so flip
    # that single key and preserve every other byte of the file.
    system_bytes = (steam_game / "SYSTEM.INI").read_bytes()
    if system_bytes.count(b"dialog_print_text=0") != 1:
        raise SystemExit("Steam SYSTEM.INI: expected exactly one dialog_print_text=0")
    system_patched = system_bytes.replace(b"dialog_print_text=0", b"dialog_print_text=1")
    if hashlib.sha256(system_patched).hexdigest() != STEAM_SYSTEM_SHA256:
        raise SystemExit("Steam SYSTEM.INI patch differs from the tested build")
    (out / "SYSTEM.INI").write_bytes(system_patched)

    # Four Steam-specific legacy UI fonts, rasterized with the v1.0 mapping.
    charset = json.loads(ui_charset.read_text(encoding="utf-8-sig"))
    if charset.get("legacy_count") != 122 or len(charset.get("legacy_ids", {})) != 122:
        raise SystemExit("unexpected legacy charset layout")
    (out / "fonts").mkdir(parents=True, exist_ok=True)
    font_info = []
    for font_name in FONT_SPECS:
        rebuilt, replaced = build_legacy_font(
            steam_game / "fonts" / font_name, charset, ttf, font_name)
        (out / "fonts" / font_name).write_bytes(rebuilt)
        font_info.append(dict(name=font_name, bytes=len(rebuilt),
                              sha256=hashlib.sha256(rebuilt).hexdigest(),
                              source_sha256=STEAM_ORIGINAL["fonts/" + font_name][1],
                              legacy_glyphs=replaced))
    shutil.copyfile(gog_final / "REDSEL.FNT", out / "fonts" / "REDSEL.FNT")

    # The GOG title uses a fresh GX palette that the Steam software renderer
    # draws black.  Rebuild the title against the original Steam palette.  The
    # map already preserves its original palette and is reused directly.
    (out / "system").mkdir(parents=True, exist_ok=True)
    title_png = rebuild / "Redguard_UI_工作区" / "人工翻译图片" / "_title4CN.png"
    title_path = out / "system" / "STARTUP2.GXA"
    title_bytes, title_info = build_steam_title((steam_game / "system" / "STARTUP2.GXA").read_bytes(),
                                                title_png)
    title_path.write_bytes(title_bytes)
    if title_info["sha256"] != STEAM_TITLE_SHA256:
        raise SystemExit("Steam title hash differs from the tested build")
    shutil.copyfile(gog_final / "MAPMAP.GXA", out / "system" / "MAPMAP.GXA")
    (out / "rtx").mkdir(parents=True, exist_ok=True)
    shutil.copyfile(gog_final / "ENGLISH.RTX.rtxp", out / "rtx" / "ENGLISH.RTX.rtxp")

    # Verify copied asset hashes.
    checks = {
        "fonts/REDSEL.FNT": GOG_FINAL["REDSEL.FNT"],
        "system/MAPMAP.GXA": GOG_FINAL["MAPMAP.GXA"],
        "rtx/ENGLISH.RTX.rtxp": GOG_FINAL["REPAIR_RTX.rtxp"],
    }
    for rel, (size, sha) in checks.items():
        require_file(out / rel, size, sha, "output " + rel)
    require_file(out / "MENU.INI", *GOG_FINAL["MENU.INI"], "output MENU.INI")
    if (steam_game / "ENGLISH.RTX").stat().st_size != STEAM_ORIGINAL["ENGLISH.RTX"][0]:
        raise SystemExit("Steam ENGLISH.RTX size mismatch")
    if sha256_file(steam_game / "ENGLISH.RTX") != STEAM_ORIGINAL["ENGLISH.RTX"][1]:
        raise SystemExit("Steam ENGLISH.RTX hash mismatch")

    info = {
        "name": "Redguard Steam Chinese Localization v1.0.1",
        "version": VERSION,
        "release_date": RELEASE_DATE,
        "platform": "Steam software-rendered RG.EXE",
        "rg_exe": dict(size=len(rg_result), sha256=sha256_file(out / "RG.EXE")),
        "ui_targets_sha256": sha256_file(args.ui_targets),
        "legacy_fonts": font_info,
        "menu": menu_info,
        "keys": keys_info,
        "keys_size": len(keys_bytes),
        "keys_sha256": hashlib.sha256(keys_bytes).hexdigest(),
        "system_ini": {
            "source_sha256": STEAM_ORIGINAL["SYSTEM.INI"][1],
            "size": len(system_patched),
            "sha256": STEAM_SYSTEM_SHA256,
            "changes": ["dialog_print_text=0 -> dialog_print_text=1"],
        },
        "rtx_patch_sha256": GOG_FINAL["REPAIR_RTX.rtxp"][1],
        "rtx_final_sha256": GOG_FINAL["ENGLISH_v1.1.RTX"][1],
        "rtx_original_matches_steam": True,
        "title_gxa": title_info,
        "notes": [
            "Steam UI fonts rebuilt from clean Steam FNT baselines, 208 -> 224 slots.",
            "Steam KEYS bindings and file tail preserved; only display labels translated.",
            "Final GOG v1.1 MENU has identical non-label layout and is used directly.",
            "Steam title rebuilt with the original Steam BPAL; GOG title black-screens on Steam.",
            "Steam RG.EXE has no GOG fixed glyph cache; no cache capacity patch applied.",
            "Steam SYSTEM.INI ships with dialog_print_text=0; only that key is flipped to 1 so subtitles are visible by default.",
        ],
    }
    (out / "build_info.json").write_text(
        json.dumps(info, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("built Steam v1.0.1 payload in", out)
    print("RG.EXE   ", info["rg_exe"]["sha256"], info["rg_exe"]["size"])
    print("KEYS.INI ", info["keys_sha256"], info["keys_size"])
    print("SYSTEM.INI", info["system_ini"]["sha256"], info["system_ini"]["size"])
    for item in font_info:
        print("font     ", item["name"], item["sha256"], item["bytes"])
    print("menu     ", menu_info)
    print("RTX patch", info["rtx_patch_sha256"])


if __name__ == "__main__":
    main()

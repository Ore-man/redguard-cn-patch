#!/usr/bin/env python3
"""Assemble the Redguard Chinese localization v1.1.1 release folder and zip.

The v1.1.1 revision keeps the v1.1 binary payloads unchanged and hardens the
installer with an original GOG Glide RGFX.EXE size/SHA-256 allowlist.
"""
from __future__ import annotations

import hashlib
import json
import shutil
import sys
import zipfile
from pathlib import Path

from _workspace import BUILD, FONT_DIR, OUT, UI

SRC = BUILD / "release_src"
RELEASE_ROOT = BUILD / "release"
PACKAGE_NAME = "Redguard_CN_v1.1.1_20270101"
PKG = RELEASE_ROOT / PACKAGE_NAME
ZIP_PATH = RELEASE_ROOT / (PACKAGE_NAME + ".zip")
VERSION = "1.1.1"
RELEASE_DATE = "2027-01-01"
GAME_NAME = "The Elder Scrolls Adventures: Redguard (GOG Glide)"
FONT_OFL = FONT_DIR / "MaShanZheng.OFL.txt"
ORIGINAL_RTX = UI / "backup" / "before_rtx_ui" / "ENGLISH.RTX"
FINAL_RTX = OUT / "ENGLISH_v1.1.RTX"
RTX_PATCH = OUT / "ENGLISH.RTX.rtxp"
RTX_SUMMARY = OUT / "ENGLISH.RTX.rtxp.summary.json"
FINAL_RGFX = OUT / "RGFX_v1.1_final_20261228.EXE"
EXPECTED_FINAL_RGFX_SHA256 = (
    "bdeb8423c2ea1d1d947f7649def96c96f7b371d32632da81936ec8c4e9239633"
)
# Original GOG Glide RGFX.EXE accepted as the installation source.  The
# Steam software-rendered release uses RG.EXE (4,241,144 bytes) and must not be
# accepted even if it is renamed to RGFX.EXE.
ORIGINAL_RGFX = {
    "path": "RGFX.EXE",
    "size": 1899256,
    "sha256": [
        "5cae667f7b780f1f3b32af0ac2c59c26d526091c7dab1f089ef3e4a0ee7c07d2",
    ],
}


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        while True:
            b = f.read(1024 * 1024)
            if not b:
                break
            h.update(b)
    return h.hexdigest()


def normalize_crlf(text: str) -> str:
    return text.replace("\r\n", "\n").replace("\r", "\n").replace("\n", "\r\n")


def write_utf8bom(path: Path, text: str):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(normalize_crlf(text).encode("utf-8-sig"))


def write_ascii_crlf(path: Path, text: str):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(normalize_crlf(text).encode("ascii"))


def copy_payload_file(rel: str, src: Path):
    if not src.is_file():
        raise SystemExit("missing final asset: %s" % src)
    dst = PKG / "payload" / Path(rel)
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(src, dst)


def main():
    if PKG.exists():
        shutil.rmtree(PKG)
    if ZIP_PATH.exists():
        ZIP_PATH.unlink()
    PKG.mkdir(parents=True)
    RELEASE_ROOT.mkdir(parents=True, exist_ok=True)

    if sha256_file(FINAL_RGFX) != EXPECTED_FINAL_RGFX_SHA256:
        raise SystemExit("final RGFX hash mismatch: refusing to package")

    final_fonts = UI / "final_assets" / "fonts"
    payload_map = {
        "RGFX.EXE": FINAL_RGFX,
        "MENU.INI": OUT / "MENU_v1.1.INI",
        "KEYS.INI": UI / "final_assets" / "KEYS.INI",
        "fonts/FONTSEL.FNT": final_fonts / "FONTSEL.FNT",
        "fonts/FONTNORM.FNT": final_fonts / "FONTNORM.FNT",
        "fonts/FONTSELS.FNT": final_fonts / "FONTSELS.FNT",
        "fonts/FONTNORS.FNT": final_fonts / "FONTNORS.FNT",
        "fonts/REDSEL.FNT": OUT / "REDSEL.FNT",
        "system/STARTUP2.GXA": OUT / "STARTUP2.GXA",
        "system/MAPMAP.GXA": OUT / "MAPMAP.GXA",
    }
    for rel, src in payload_map.items():
        copy_payload_file(rel, src)

    rtx_dst = PKG / "rtx" / "ENGLISH.RTX.rtxp"
    rtx_dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(RTX_PATCH, rtx_dst)

    shutil.copyfile(FONT_OFL, PKG / "LICENSE_MaShanZheng_OFL.txt")

    for name in ["README.txt", "FONT_NOTICE.txt"]:
        write_utf8bom(PKG / name, (SRC / name).read_text(encoding="utf-8"))
    for name in ["redguard_ui_common.ps1", "install_redguard_ui.ps1", "uninstall_redguard_ui.ps1"]:
        write_utf8bom(PKG / name, (SRC / name).read_text(encoding="utf-8"))
    for name in ["install.bat", "uninstall.bat"]:
        write_ascii_crlf(PKG / name, (SRC / name).read_text(encoding="utf-8"))

    rtx_summary = json.loads(RTX_SUMMARY.read_text(encoding="utf-8"))
    payload_items = []
    for rel in ["RGFX.EXE", "MENU.INI", "KEYS.INI",
                "fonts/FONTSEL.FNT", "fonts/FONTNORM.FNT", "fonts/FONTSELS.FNT",
                "fonts/FONTNORS.FNT", "fonts/REDSEL.FNT",
                "system/STARTUP2.GXA", "system/MAPMAP.GXA"]:
        f = PKG / "payload" / Path(rel)
        payload_items.append({
            "path": rel,
            "size": f.stat().st_size,
            "sha256": sha256_file(f),
        })

    patch_sha = sha256_file(rtx_dst)
    manifest = {
        "name": "Redguard Chinese Localization Patch",
        "version": VERSION,
        "release_date": RELEASE_DATE,
        "game": GAME_NAME,
        "original_rgf": ORIGINAL_RGFX,
        "marker_file": "Redguard_UI_CN.installed.json",
        "backup_prefix": "Redguard_UI_CN_backup_",
        "payload": payload_items,
        "rtx": {
            "path": "ENGLISH.RTX",
            "original_size": rtx_summary["original_size"],
            "original_sha256": rtx_summary["original_sha256"],
            "final_size": rtx_summary["final_size"],
            "final_sha256": rtx_summary["final_sha256"],
            "patch": "rtx/ENGLISH.RTX.rtxp",
            "patch_size": rtx_dst.stat().st_size,
            "patch_sha256": patch_sha,
            "index_offset": rtx_summary["index_offset"],
            "final_index_offset": rtx_summary["final_index_offset"],
            "index_count": rtx_summary["index_count"],
        },
    }
    write_utf8bom(PKG / "manifest.json", json.dumps(manifest, ensure_ascii=False, indent=2) + "\n")

    # Verify the RTX diff reproduces the final RTX exactly.
    import make_rtx_rtxp
    original = ORIGINAL_RTX.read_bytes()
    patch = RTX_PATCH.read_bytes()
    final_expected = FINAL_RTX.read_bytes()
    rebuilt = make_rtx_rtxp.apply_patch(original, patch)
    if rebuilt != final_expected:
        raise SystemExit("RTX patch does not reproduce the final RTX")
    if hashlib.sha256(rebuilt).hexdigest() != manifest["rtx"]["final_sha256"]:
        raise SystemExit("RTX final hash mismatch")

    sums = []
    for f in sorted(p for p in PKG.rglob("*") if p.is_file()):
        rel = f.relative_to(PKG).as_posix()
        if rel == "SHA256SUMS.txt":
            continue
        sums.append("%s  %s" % (sha256_file(f), rel))
    write_utf8bom(PKG / "SHA256SUMS.txt", "\n".join(sums) + "\n")

    all_names = [p.name.upper() for p in PKG.rglob("*") if p.is_file()]
    for forbidden in ["ISLAND.GXA", "CATACOMB.GXA", "CAVERNS.GXA",
                      "OBSERVE.GXA", "NECRISLE.GXA", "NECRTOWR.GXA", "DRINT.GXA",
                      "TEMPLE.GXA", "TAVERN.GXA", "CREDITS.TXT", "SYSTEM.INI"]:
        if forbidden in all_names:
            raise SystemExit("forbidden file included: " + forbidden)

    with zipfile.ZipFile(ZIP_PATH, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as zf:
        for f in sorted(p for p in PKG.rglob("*") if p.is_file()):
            zf.write(f, arcname=(Path(PACKAGE_NAME) / f.relative_to(PKG)))

    print("package:", PKG)
    print("zip:", ZIP_PATH, ZIP_PATH.stat().st_size)
    print("README:", (PKG / "README.txt").stat().st_size)
    for item in payload_items:
        print("%9d %s %s" % (item["size"], item["sha256"][:16], item["path"]))
    print("RTX final:", manifest["rtx"]["final_sha256"])
    print("RTX patch:", patch_sha, manifest["rtx"]["patch_size"])
    print("SHA256SUMS entries:", len(sums))


if __name__ == "__main__":
    main()

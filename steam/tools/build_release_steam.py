#!/usr/bin/env python3
"""Assemble and checksum the Redguard Steam Chinese Patch v1.0.1 package."""
from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / "steam" / "release_src"
VERSION = "1.0.1"
RELEASE_DATE = "20270102"
PACKAGE_NAME = "Redguard_CN_Steam_v1.0.1_20270102"

PAYLOAD_FILES = [
    "RG.EXE", "MENU.INI", "KEYS.INI", "SYSTEM.INI",
    "fonts/FONTSEL.FNT", "fonts/FONTNORM.FNT", "fonts/FONTSELS.FNT",
    "fonts/FONTNORS.FNT", "fonts/REDSEL.FNT",
    "system/STARTUP2.GXA", "system/MAPMAP.GXA",
]
EXPECTED = {
    "RG.EXE": (4241144, "9a59665d9fe8e1d8144a279e185a87ee553fd3b489026dec5932eecadf6b60e1"),
    "MENU.INI": (43037, "fb631d689b88eb72fbf66d34ce9364d05033e4fbcdbf344f2a4c7fe128945d32"),
    "KEYS.INI": (2740, "f7ab2be30fd3d5039b8de76391b7d867f5f7f40ed4a26b6e69eceecdc0ea822c"),
    "SYSTEM.INI": (5230, "d4b6ea79413eb24ff0e9f0d092117dd41c7c1a232067064afeb7ca02b5a2600a"),
    "fonts/FONTSEL.FNT": (75525, "2604e51d394c3dd0f8207b9b31a113a73c16b354bd8d35462348ed590f4b3d14"),
    "fonts/FONTNORM.FNT": (66176, "0ab3727d94076490d13d09a3da88c7fbac63177dc9260ba096d8eac51f01bbeb"),
    "fonts/FONTSELS.FNT": (35539, "620d3fc14600a74c2a11bdd20e9056de52895078f91861c0b87d7dee2793a9c0"),
    "fonts/FONTNORS.FNT": (23001, "e5dac3a1273ec04195b3f63c2993dd76ba93515ad9d6d4a4ed40c4bdb6301ffc"),
    "fonts/REDSEL.FNT": (1071155, "c7c4f0938beb72709348baa7e1c7f44b0ff63c1502dfc3659201765fd66e9f3a"),
    "system/STARTUP2.GXA": (308048, "bd5947aa4f1821f5adef5b727536fa5d7de483e3be9cdaca6a33b7db3a18b267"),
    "system/MAPMAP.GXA": (308048, "1758bf3e0a3810d71fa63c89da6472aedd8e2bc28cb221cbb9728f06f8bb910c"),
    "rtx/ENGLISH.RTX.rtxp": (99230118, "e031bd7b132887e11d9160b00866ce13342102affd21fec49be0afb90d74aec2"),
}
ORIGINAL_RG = {
    "path": "RG.EXE", "size": 4241144,
    "sha256": ["43450fb0fa82091fe4e4e9ad73e16fc35586c1091a25f11cec07d18078255097"],
}
ORIGINAL_FILES = [
    ("fonts/FONTSEL.FNT", 36020, "e6ebf92f34283342aced485fdf0da835a9d3ae270559de400ebad6d2cbecc4f8"),
    ("fonts/FONTNORM.FNT", 33509, "d7bb58a8d1cf3da4d307b516c5e51d6e9f3762981be8c42875b33eae0d6ae54a"),
    ("fonts/FONTSELS.FNT", 13632, "302d53c84380d3d20cf2f823d27b057c3aed39097c1e5649e57ce702379b4289"),
    ("fonts/FONTNORS.FNT", 11346, "67dc704d64e5aac5a7f1d15ef1d5025ea3794b72df8194778faa87f400be29d9"),
    ("MENU.INI", 42023, "f44d2d267e0edd37e6be299f92fee15542b8d3d978a71c7e9ffc3368f0b16c0a"),
    ("KEYS.INI", 3034, "a3cf874dc74345fe387d28d96880453f6ed2f3c323f24c85bc48bd28bce9ed51"),
    ("SYSTEM.INI", 5230, "6dae947b2b224d4f6a90d4831b4c9c4707f5bc0b49c1401297e5a9f95d5bf898"),
    ("system/STARTUP2.GXA", 308048, "6835d526521bafe119d32beaae0732e53e22e0fea43389c242358550ce1a3518"),
    ("system/MAPMAP.GXA", 308048, "9841086f776cb28e7a689ab5e631be5a49c1a326b12d45cb78b94ad77d876bce"),
]
RTX_ORIGINAL = {
    "path": "ENGLISH.RTX", "original_size": 184687877,
    "original_sha256": "af94a5a70ef5965a7e5d949a767a13c70943b95df1a314baa181c9cc6f35a56c",
    "final_size": 283697346,
    "final_sha256": "25d53e6eba413af14c98b8120bcf5c2a2e0ae676e3f4ff4d48431c2b79b6c6d9",
    "patch": "rtx/ENGLISH.RTX.rtxp",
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


def crlf(text: str) -> str:
    return text.replace("\r\n", "\n").replace("\r", "\n").replace("\n", "\r\n")


def write_utf8bom(path: Path, text: str):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(crlf(text).encode("utf-8-sig"))


def write_ascii_crlf(path: Path, text: str):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(crlf(text).replace("\ufeff", "").encode("ascii"))


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--payload-dir", type=Path, required=True)
    ap.add_argument("--out-root", type=Path, required=True)
    ap.add_argument("--rtx-summary", type=Path, required=True)
    args = ap.parse_args()
    payload = args.payload_dir
    out_root = args.out_root
    build_info = json.loads((payload / "build_info.json").read_text(encoding="utf-8"))
    if build_info.get("version") != VERSION:
        raise SystemExit("payload build_info version mismatch")
    for rel, (size, sha) in EXPECTED.items():
        f = payload / rel
        if not f.is_file() or f.stat().st_size != size or sha256_file(f) != sha:
            raise SystemExit("payload missing or changed: " + rel)
    rtx_stats = json.loads(args.rtx_summary.read_text(encoding="utf-8"))
    if (rtx_stats["patch_sha256"] != EXPECTED["rtx/ENGLISH.RTX.rtxp"][1]
            or rtx_stats["original_sha256"] != RTX_ORIGINAL["original_sha256"]
            or rtx_stats["final_sha256"] != RTX_ORIGINAL["final_sha256"]):
        raise SystemExit("RTX summary does not match the tested patch")

    pkg = out_root / PACKAGE_NAME
    zip_path = out_root / (PACKAGE_NAME + ".zip")
    if pkg.exists():
        shutil.rmtree(pkg)
    if zip_path.exists():
        zip_path.unlink()
    pkg.mkdir(parents=True)

    for rel in PAYLOAD_FILES:
        dst = pkg / "payload" / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(payload / rel, dst)
    (pkg / "rtx").mkdir(parents=True, exist_ok=True)
    shutil.copyfile(payload / "rtx" / "ENGLISH.RTX.rtxp", pkg / "rtx" / "ENGLISH.RTX.rtxp")

    shutil.copyfile(ROOT / "LICENSE_MaShanZheng_OFL.txt", pkg / "LICENSE_MaShanZheng_OFL.txt")
    shutil.copyfile(ROOT / "LICENSE", pkg / "LICENSE")
    for name in ["README.txt", "FONT_NOTICE.txt"]:
        write_utf8bom(pkg / name, (SRC / name).read_text(encoding="utf-8"))
    for name in ["redguard_ui_common.ps1", "install_redguard_ui.ps1", "uninstall_redguard_ui.ps1"]:
        write_utf8bom(pkg / name, (SRC / name).read_text(encoding="utf-8"))
    for name in ["install.bat", "uninstall.bat"]:
        write_ascii_crlf(pkg / name, (SRC / name).read_text(encoding="utf-8"))

    payload_items = []
    for rel in PAYLOAD_FILES:
        f = pkg / "payload" / rel
        payload_items.append({"path": rel, "size": f.stat().st_size, "sha256": sha256_file(f)})
    rtx = dict(RTX_ORIGINAL)
    rtx.update({
        "patch_size": rtx_stats["patch_bytes"], "patch_sha256": rtx_stats["patch_sha256"],
        "index_offset": rtx_stats["index_offset"],
        "final_index_offset": rtx_stats["final_index_offset"],
        "index_count": rtx_stats["index_count"],
    })
    manifest = {
        "name": "Redguard Steam Chinese Localization Patch",
        "version": VERSION, "release_date": RELEASE_DATE,
        "game": "The Elder Scrolls Adventures: Redguard (Steam software renderer)",
        "platform": "Steam / DOSBox 0.73",
        "original_rg_exe": ORIGINAL_RG,
        "original_files": [
            {"path": p, "size": s, "sha256": h} for p, s, h in ORIGINAL_FILES
        ],
        "marker_file": "Redguard_Steam_CN.installed.json",
        "backup_prefix": "Redguard_Steam_CN_backup_",
        "payload": payload_items,
        "rtx": rtx,
        "build": {
            "builder": "steam/tools/build_release_steam.py",
            "steam_rg_sha256": EXPECTED["RG.EXE"][1],
            "title": "Steam original BPAL preserved",
            "glyph_cache_patch": "not applicable on Steam build",
            "system_ini": "only dialog_print_text is flipped from 0 to 1; all other settings preserved",
        },
    }
    write_utf8bom(pkg / "manifest.json", json.dumps(manifest, ensure_ascii=False, indent=2) + "\n")

    names = [p.relative_to(pkg).as_posix().upper() for p in pkg.rglob("*") if p.is_file()]
    for forbidden in ["ENGLISH.RTX", "REDGUARD.EXE", "RG.EXE.ORIG", "SAVEGAME"]:
        if any(name == forbidden or name.startswith(forbidden + "/") for name in names):
            raise SystemExit("forbidden full-game file included: " + forbidden)
    if any(n.startswith("PAYLOAD/ENGLISH.RTX") for n in names):
        raise SystemExit("full RTX unexpectedly included")

    sums = []
    for f in sorted(p for p in pkg.rglob("*") if p.is_file()):
        rel = f.relative_to(pkg).as_posix()
        if rel == "SHA256SUMS.txt":
            continue
        sums.append("%s  %s" % (sha256_file(f), rel))
    write_utf8bom(pkg / "SHA256SUMS.txt", "\n".join(sums) + "\n")
    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as zf:
        for f in sorted(p for p in pkg.rglob("*") if p.is_file()):
            zf.write(f, arcname=(Path(PACKAGE_NAME) / f.relative_to(pkg)))
    print("package:", pkg)
    print("zip:", zip_path, zip_path.stat().st_size, sha256_file(zip_path))
    print("files:", len(sums) + 1)
    print("payload:")
    for item in payload_items:
        print("  %9d %s %s" % (item["size"], item["sha256"], item["path"]))


if __name__ == "__main__":
    main()

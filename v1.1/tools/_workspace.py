# -*- coding: utf-8 -*-
"""Workspace paths shared by the archived v1.1 build scripts.

This branch contains source code only.  The original game files, the v1.0
working directory, the translation tables and the fonts are not distributed
here.  The scripts keep their original relative layout; point the REDGUARD_*
environment variables at your own copies.

Defaults assume a checkout next to the author's working directories:

    <REDGUARD_ROOT>/Redguard_UI_工作区
    <REDGUARD_ROOT>/Redguard_文本汉化_工作区
    <REDGUARD_ROOT>/Redguard/fonts_test/candidates

The v1.1 build directory defaults to the repository's v1.1 directory.  Set
REDGUARD_V11_WORKSPACE to a full working copy if you use the original
separate Redguard_v1.1_工作区 layout.
"""
from __future__ import annotations

import os
import sys
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[2]


def _path(env_name: str, default: Path) -> Path:
    value = os.environ.get(env_name)
    return Path(value).expanduser() if value else default


ROOT = _path("REDGUARD_ROOT", REPO_ROOT.parent)
UI = _path("REDGUARD_UI_WORKSPACE", ROOT / "Redguard_UI_工作区")
TEXT = _path("REDGUARD_TEXT_WORKSPACE", ROOT / "Redguard_文本汉化_工作区")
BUILD = _path("REDGUARD_V11_WORKSPACE", REPO_ROOT / "v1.1")
OUT = _path("REDGUARD_V11_OUT", BUILD / "out")
FONT_DIR = _path(
    "REDGUARD_FONT_DIR", ROOT / "Redguard" / "fonts_test" / "candidates"
)
TOOLS = _path("REDGUARD_V10_TOOLS", REPO_ROOT / "tools")
BUILDDEPS = os.environ.get("REDGUARD_BUILDDEPS")

for _extra in (TOOLS, Path(BUILDDEPS) if BUILDDEPS else None):
    if _extra is not None and str(_extra) not in sys.path:
        sys.path.insert(0, str(_extra))

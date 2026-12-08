#!/usr/bin/env python3
"""Cross-platform PyInstaller build script for tarlAI Studio (Windows .exe).

Replicates the app/build.sh web-staging filter (app/web -> app/web-build),
packages tarlai_studio.py as a single windowed executable in app/dist/, and
cleans temporary PyInstaller build artifacts afterward.
"""

from __future__ import annotations

import fnmatch
import os
from pathlib import Path
import shutil
import subprocess
import sys

EXCLUDED_DIRS = {"test", "tests", "__tests__"}
EXCLUDED_FILE_PATTERNS = (
    "*.test.js",
    "*.spec.js",
    "*_test.*",
    "test_*",
    "test-*",
    ".*",
    "*.map",
    "*~",
)


def _should_exclude_file(filename: str) -> bool:
    return any(fnmatch.fnmatch(filename, pat) for pat in EXCLUDED_FILE_PATTERNS)


def stage_web_build(web_src: Path, web_build: Path) -> int:
    """Copy web_src to web_build excluding test folders, test files, maps, and hidden files."""
    if not web_src.is_dir():
        raise FileNotFoundError(f"Web source directory not found: {web_src}")

    if web_build.exists():
        shutil.rmtree(web_build)
    web_build.mkdir(parents=True, exist_ok=True)

    copied = 0
    for root_str, dirnames, filenames in os.walk(web_src):
        dirnames[:] = sorted(d for d in dirnames if d not in EXCLUDED_DIRS)
        rel_root = Path(root_str).relative_to(web_src)
        dest_dir = web_build / rel_root
        dest_dir.mkdir(parents=True, exist_ok=True)

        for name in sorted(filenames):
            if _should_exclude_file(name):
                continue
            shutil.copy2(Path(root_str) / name, dest_dir / name)
            copied += 1

    return copied


def build() -> int:
    windows_dir = Path(__file__).resolve().parent
    app_dir = windows_dir.parent
    web_src = app_dir / "web"
    web_build = app_dir / "web-build"
    dist_dir = app_dir / "dist"
    build_dir = windows_dir / "build"
    entrypoint = windows_dir / "tarlai_studio.py"
    icon_path = windows_dir / "tarlai.ico"

    for required in (web_src, entrypoint, icon_path):
        if not required.exists():
            print(f"ERROR: missing required build input: {required}", file=sys.stderr)
            return 1

    print("1/3  Copying app/web -> app/web-build ...")
    count = stage_web_build(web_src, web_build)
    print(f"     {count} files copied")

    dist_dir.mkdir(parents=True, exist_ok=True)
    if build_dir.exists():
        shutil.rmtree(build_dir, ignore_errors=True)
    build_dir.mkdir(parents=True, exist_ok=True)

    cmd = [
        sys.executable,
        "-m",
        "PyInstaller",
        "--noconfirm",
        "--clean",
        "--onefile",
        "--windowed",
        "--name",
        "tarlAI-Studio",
        "--icon",
        str(icon_path),
        "--collect-all",
        "webview",
        "--collect-all",
        "clr_loader",
        "--collect-all",
        "pythonnet",
        "--hidden-import",
        "webview.platforms.edgechromium",
        "--add-data",
        f"{web_build}{os.pathsep}web",
        "--distpath",
        str(dist_dir),
        "--workpath",
        str(build_dir),
        "--specpath",
        str(build_dir),
        str(entrypoint),
    ]

    print("2/3  Running PyInstaller ...")
    try:
        result = subprocess.run(cmd, cwd=str(windows_dir), check=False)
        if result.returncode != 0:
            print(f"ERROR: PyInstaller failed with exit code {result.returncode}", file=sys.stderr)
            return result.returncode
    finally:
        print("3/3  Cleaning app/windows/build ...")
        shutil.rmtree(build_dir, ignore_errors=True)

    if os.name == "nt":
        exe_path = dist_dir / "tarlAI-Studio.exe"
        if not exe_path.is_file() or exe_path.stat().st_size == 0:
            print(f"ERROR: expected output missing or empty: {exe_path}", file=sys.stderr)
            return 1
        size_mb = exe_path.stat().st_size / (1024 * 1024)
        print(f"Done: {exe_path} ({size_mb:.1f} MB)")
    else:
        out_path = dist_dir / "tarlAI-Studio"
        if out_path.is_file():
            size_mb = out_path.stat().st_size / (1024 * 1024)
            print(f"Done: {out_path} ({size_mb:.1f} MB)")

    return 0


if __name__ == "__main__":
    raise SystemExit(build())

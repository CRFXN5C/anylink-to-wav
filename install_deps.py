# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 anylink-to-wav contributors
"""Install pinned Windows x64 CLI dependencies into a private project folder."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import platform
import shutil
import sys
from tempfile import TemporaryDirectory
import urllib.request
import zipfile

ROOT = Path(__file__).resolve().parent
TARGET = ROOT / ".nw-tools"


def digest(path):
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def fetch(item, cache, offline):
    url = item["url"]
    if not url.startswith(("https://github.com/", "https://files.pythonhosted.org/")):
        raise ValueError("unexpected download host")
    path = cache / url.rsplit("/", 1)[1]
    if path.name in ("", ".", "..") or path.parent != cache or path.is_symlink():
        raise ValueError("invalid package path")
    if not path.exists():
        if offline:
            raise ValueError("offline package missing")
        with TemporaryDirectory(dir=cache) as tmp:
            temp = Path(tmp) / "download"
            with urllib.request.urlopen(url, timeout=60) as response:
                if not response.url.startswith("https://"):
                    raise ValueError("HTTPS required")
                with temp.open("xb") as f:
                    shutil.copyfileobj(response, f)
            if digest(temp) != item["sha256"]:
                raise ValueError("download SHA-256 mismatch")
            with temp.open("rb") as f, path.open("xb") as out:
                shutil.copyfileobj(f, out)
    if digest(path) != item["sha256"]:
        raise ValueError("cached package SHA-256 mismatch")
    return path


def install(cache, offline):
    if sys.platform != "win32" or platform.machine().lower() not in {"amd64", "x86_64"}:
        raise ValueError("Windows x64 required")
    if sys.version_info < (3, 10):
        raise ValueError("Python 3.10+ required")
    if os.path.lexists(TARGET):
        raise ValueError(".nw-tools exists; keep it or move it aside first")
    lock = json.loads((ROOT / "dependencies.lock.json").read_text(encoding="utf-8"))
    cache.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=ROOT, prefix=".nw-install-") as tmp:
        stage = Path(tmp) / "bin"
        stage.mkdir()
        for name, item in lock.items():
            print(f"{name} {item['version']}", flush=True)
            path = fetch(item, cache, offline)
            if name == "yt-dlp":
                shutil.copyfile(path, stage / "yt-dlp.whl")
                continue
            with zipfile.ZipFile(path) as archive:
                for member in item["members"]:
                    filename = Path(member).name
                    if filename not in {"ffmpeg.exe", "ffprobe.exe", "ncmdump.exe", "ncmctl.exe"}:
                        raise ValueError("unexpected executable")
                    with archive.open(member) as src, (stage / filename).open("xb") as out:
                        shutil.copyfileobj(src, out)
        expected = {"ffmpeg.exe", "ffprobe.exe", "ncmctl.exe", "ncmdump.exe", "yt-dlp.whl"}
        if {p.name for p in stage.iterdir() if p.stat().st_size} != expected:
            raise ValueError("incomplete installation")
        stage.rename(TARGET)
    print("OK: python ncmwav.py --check")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cache", type=Path, default=ROOT / "packages")
    parser.add_argument("--offline", action="store_true", help="Use existing packages only")
    args = parser.parse_args()
    try:
        install(args.cache.resolve(), args.offline)
    except (OSError, ValueError, KeyError, zipfile.BadZipFile) as exc:
        reason = str(exc) if type(exc) is ValueError else type(exc).__name__
        sys.exit(f"Install failed: {reason}. See THIRD_PARTY.md")

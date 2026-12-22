"""Sync MewnBase Launcher & COOP patch distribution files into dist/ and generate dist/manifest.json."""

import hashlib
import json
import os
import shutil

FORK_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DIST_DIR = os.path.join(FORK_ROOT, "dist")
DEFAULT_SOURCE = r"D:\Program Files (x86)\Visual Code Programs\mewnbase-mods"

ALLOWED_DIR_PREFIXES = (
    "Difficulty_Mods/",
    "app/web/",
    "app/patches/",
)
ALLOWED_EXACT_FILES = (
    "app/icon.ico",
    "MewnBase Launcher.exe",
)


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def sync(source_root=DEFAULT_SOURCE):
    if os.path.isdir(DIST_DIR):
        shutil.rmtree(DIST_DIR)
    os.makedirs(DIST_DIR, exist_ok=True)

    files = {}

    for rel_dir in ("Difficulty_Mods", os.path.join("app", "web"), os.path.join("app", "patches")):
        abs_dir = os.path.join(source_root, rel_dir)
        if not os.path.isdir(abs_dir):
            continue
        for root, dirs, filenames in os.walk(abs_dir):
            dirs[:] = sorted(d for d in dirs if d != "__pycache__")
            for fname in sorted(filenames):
                if fname.endswith((".pyc", ".tmp", ".new")):
                    continue
                src = os.path.join(root, fname)
                if not os.path.isfile(src):
                    continue
                rel_posix = os.path.relpath(src, source_root).replace("\\", "/")
                if not any(rel_posix.startswith(p) for p in ALLOWED_DIR_PREFIXES):
                    continue
                dst = os.path.join(DIST_DIR, rel_posix.replace("/", os.sep))
                os.makedirs(os.path.dirname(dst), exist_ok=True)
                shutil.copy2(src, dst)
                files[rel_posix] = {
                    "sha256": sha256_file(dst),
                    "size": os.path.getsize(dst),
                }

    for rel_posix in ALLOWED_EXACT_FILES:
        src = os.path.join(source_root, rel_posix.replace("/", os.sep))
        if not os.path.isfile(src):
            continue
        dst = os.path.join(DIST_DIR, rel_posix.replace("/", os.sep))
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        shutil.copy2(src, dst)
        files[rel_posix] = {
            "sha256": sha256_file(dst),
            "size": os.path.getsize(dst),
        }

    coop_ver_file = os.path.join(DIST_DIR, "app", "patches", "coop_version.txt")
    coop_version = ""
    if os.path.isfile(coop_ver_file):
        with open(coop_ver_file, "r", encoding="utf-8") as f:
            coop_version = f.read().strip()

    manifest = {
        "version": "5.2",
        "coop_version": coop_version,
        "files": files,
    }
    manifest_path = os.path.join(DIST_DIR, "manifest.json")
    with open(manifest_path, "w", encoding="utf-8") as f:
        json.dump(manifest, f, ensure_ascii=False, indent=2)

    print(f"Synced {len(files)} files to {DIST_DIR} (coop_version={coop_version})")


if __name__ == "__main__":
    sync()

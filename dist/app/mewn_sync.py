"""GitHub 1-Click Self-Updater for MewnBase Launcher & COOP Patch."""

import hashlib
import json
import os
import subprocess
import sys
import tempfile
import urllib.error
import urllib.parse
import urllib.request

import mewn_config


ALLOWED_DIR_PREFIXES = (
    "Difficulty_Mods/",
    "app/web/",
    "app/patches/",
)
ALLOWED_EXACT_FILES = (
    "app/icon.ico",
    "MewnBase Launcher.exe",
)
_CREATE_NO_WINDOW = 0x08000000 if os.name == "nt" else 0
_USER_AGENT = f"MewnBaseLauncher/{mewn_config.LAUNCHER_VERSION}"


def _default_log(message, tag="info"):
    print(f"[{tag}] {message}")


def _sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def _is_allowed_sync_rel(rel_posix):
    if not rel_posix or "\x00" in rel_posix or rel_posix.startswith("/"):
        return False
    parts = rel_posix.split("/")
    if any(p in ("", ".", "..") for p in parts):
        return False
    if rel_posix in ALLOWED_EXACT_FILES:
        return True
    return any(rel_posix.startswith(prefix) for prefix in ALLOWED_DIR_PREFIXES)


def build_manifest(root_dir=None):
    """Build SHA-256 manifest strictly over allowed launcher & mod files."""
    base = os.path.realpath(root_dir or mewn_config.ROOT_DIR)
    files = {}

    for rel_dir in ("Difficulty_Mods", os.path.join("app", "web"), os.path.join("app", "patches")):
        abs_dir = os.path.join(base, rel_dir)
        if not os.path.isdir(abs_dir):
            continue
        for root, dirs, filenames in os.walk(abs_dir):
            dirs[:] = sorted(d for d in dirs if d != "__pycache__")
            for fname in sorted(filenames):
                if fname.endswith((".pyc", ".tmp", ".new")):
                    continue
                abs_path = os.path.join(root, fname)
                if not os.path.isfile(abs_path):
                    continue
                rel_posix = os.path.relpath(abs_path, base).replace("\\", "/")
                if not _is_allowed_sync_rel(rel_posix):
                    continue
                try:
                    files[rel_posix] = {
                        "sha256": _sha256_file(abs_path),
                        "size": os.path.getsize(abs_path),
                    }
                except OSError:
                    continue

    for rel_posix in ALLOWED_EXACT_FILES:
        abs_path = os.path.join(base, rel_posix.replace("/", os.sep))
        if os.path.isfile(abs_path):
            try:
                files[rel_posix] = {
                    "sha256": _sha256_file(abs_path),
                    "size": os.path.getsize(abs_path),
                }
            except OSError:
                continue

    return {
        "version": mewn_config.LAUNCHER_VERSION,
        "coop_version": mewn_config.get_coop_patch_version(),
        "files": files,
    }


def _resolve_github_ref(repo, branch):
    """Resolve the latest commit SHA via GitHub API to bypass raw CDN cache."""
    api_url = f"https://api.github.com/repos/{repo}/commits/{branch}"
    req = urllib.request.Request(
        api_url,
        headers={
            "User-Agent": _USER_AGENT,
            "Accept": "application/vnd.github+json",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=8) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        sha = str(data.get("sha") or "").strip()
        if sha:
            return sha
    except Exception:
        pass
    return branch


def launch_exe_swap_and_restart(exe_path, new_exe_path, pid):
    """Spawn a hidden Windows CMD script (UTF-8 safe, bounded retries) to swap the EXE and relaunch."""
    cmd_path = os.path.join(tempfile.gettempdir(), f"mewn_update_{pid}.cmd")
    script = (
        "@echo off\r\n"
        "chcp 65001 >nul 2>nul\r\n"
        "set /a tries=0\r\n"
        "ping -n 3 127.0.0.1 >nul\r\n"
        ":retry\r\n"
        f'if not exist "{new_exe_path}" goto relaunch\r\n'
        "set /a tries+=1\r\n"
        'if %tries% GEQ 3 taskkill /F /IM "MewnBase Launcher.exe" >nul 2>nul\r\n'
        f'move /y "{new_exe_path}" "{exe_path}" >nul 2>nul\r\n'
        "if not errorlevel 1 goto relaunch\r\n"
        "if %tries% GEQ 15 goto done\r\n"
        "ping -n 2 127.0.0.1 >nul\r\n"
        "goto retry\r\n"
        ":relaunch\r\n"
        f'if exist "{exe_path}" start "" "{exe_path}"\r\n'
        ":done\r\n"
        'del "%~f0" >nul 2>nul\r\n'
    )
    with open(cmd_path, "w", encoding="utf-8") as f:
        f.write(script)
    subprocess.Popen(
        ["cmd", "/c", cmd_path],
        stdin=subprocess.DEVNULL,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        creationflags=_CREATE_NO_WINDOW,
        close_fds=True,
    )


def apply_update_from_github(target_root=None, log_fn=_default_log, progress_cb=None, repo=None, branch=None):
    """Pull dist/manifest.json and updated files directly from GitHub with byte-level progress."""
    def _emit(stage, message, current=0, total=0):
        if progress_cb is not None:
            try:
                progress_cb(stage, message, current, total)
            except Exception:
                pass

    gh_repo = repo or mewn_config.GITHUB_UPDATE_REPO
    gh_branch = branch or mewn_config.GITHUB_UPDATE_BRANCH

    root = os.path.realpath(target_root or mewn_config.ROOT_DIR)
    is_frozen = bool(getattr(sys, "frozen", False)) and os.path.realpath(
        os.path.dirname(os.path.abspath(sys.executable))
    ) == root

    _emit("checking", f"Проверяю обновления на GitHub ({gh_repo})…", 0, 0)
    log_fn(f"Проверяю обновления на GitHub: {gh_repo} ({gh_branch})...", "info")

    ref = _resolve_github_ref(gh_repo, gh_branch)
    raw_base = f"https://raw.githubusercontent.com/{gh_repo}/{urllib.parse.quote(ref, safe='')}/dist"
    manifest_url = f"{raw_base}/manifest.json"

    try:
        req = urllib.request.Request(manifest_url, headers={"User-Agent": _USER_AGENT, "Cache-Control": "no-cache"})
        with urllib.request.urlopen(req, timeout=10) as resp:
            manifest = json.loads(resp.read().decode("utf-8"))
    except (urllib.error.URLError, TimeoutError, json.JSONDecodeError, OSError) as exc:
        msg = f"Не удалось получить обновления с GitHub ({gh_repo}): {exc}"
        log_fn(msg, "error")
        _emit("error", msg, 0, 0)
        return {"ok": False, "error": msg}

    remote_files = manifest.get("files") or {}
    remote_version = manifest.get("coop_version") or manifest.get("version") or ""
    if not isinstance(remote_files, dict) or not remote_files:
        msg = "На GitHub отсутствует список файлов обновления (dist/manifest.json)."
        log_fn(msg, "error")
        _emit("error", msg, 0, 0)
        return {"ok": False, "error": msg}

    _emit("checking", "Сверяю локальные файлы…", 0, 0)
    to_download = []
    total_bytes = 0
    for rel_posix, meta in sorted(remote_files.items()):
        if not _is_allowed_sync_rel(rel_posix):
            continue
        expected_sha = str((meta or {}).get("sha256") or "").lower()
        expected_size = int((meta or {}).get("size") or 0)
        if not expected_sha:
            continue

        dest = os.path.realpath(os.path.join(root, rel_posix.replace("/", os.sep)))
        if os.path.commonpath([root, dest]) != root:
            continue

        if os.path.isfile(dest):
            try:
                if _sha256_file(dest).lower() == expected_sha:
                    continue
            except OSError:
                pass
        to_download.append((rel_posix, dest, expected_sha, expected_size))
        total_bytes += max(expected_size, 0)

    total_files = len(to_download)
    if total_files == 0:
        ver_suffix = f" ({remote_version})" if remote_version else ""
        msg = f"Установлена последняя версия{ver_suffix}."
        log_fn(msg, "success")
        _emit("done", msg, 1, 1)
        return {
            "ok": True,
            "updated_count": 0,
            "restart_required": False,
            "reload_ui": False,
            "remote_version": remote_version,
        }

    updated = []
    reload_ui = False
    exe_updated = False
    exe_new_path = None
    exe_real_path = None
    downloaded_bytes = 0
    mb_total = total_bytes / (1024 * 1024)

    for idx, (rel_posix, dest, expected_sha, expected_size) in enumerate(to_download, start=1):
        fname = os.path.basename(rel_posix)
        file_url = f"{raw_base}/{urllib.parse.quote(rel_posix, safe='/')}"
        chunks = []
        try:
            req = urllib.request.Request(file_url, headers={"User-Agent": _USER_AGENT})
            with urllib.request.urlopen(req, timeout=60) as resp:
                while True:
                    chunk = resp.read(65536)
                    if not chunk:
                        break
                    chunks.append(chunk)
                    downloaded_bytes += len(chunk)
                    mb_done = downloaded_bytes / (1024 * 1024)
                    if total_bytes > 0:
                        _emit(
                            "downloading",
                            f"Скачиваю {fname} ({idx}/{total_files}) · {mb_done:.1f}/{mb_total:.1f} МБ",
                            downloaded_bytes,
                            total_bytes,
                        )
                    else:
                        _emit(
                            "downloading",
                            f"Скачиваю {fname} ({idx}/{total_files})…",
                            idx - 1,
                            total_files,
                        )
            data = b"".join(chunks)
        except Exception as exc:
            msg = f"Ошибка скачивания {fname}: {exc}"
            log_fn(msg, "error")
            _emit("error", msg, downloaded_bytes, total_bytes)
            return {"ok": False, "error": msg}

        actual_sha = hashlib.sha256(data).hexdigest().lower()
        if actual_sha != expected_sha:
            msg = f"Контрольная сумма не совпала для {fname}."
            log_fn(msg, "error")
            _emit("error", msg, downloaded_bytes, total_bytes)
            return {"ok": False, "error": msg}

        os.makedirs(os.path.dirname(dest), exist_ok=True)
        if rel_posix == "MewnBase Launcher.exe" and is_frozen:
            exe_new_path = dest + ".new"
            exe_real_path = dest
            with open(exe_new_path, "wb") as f:
                f.write(data)
            exe_updated = True
        else:
            tmp_path = dest + ".tmp"
            with open(tmp_path, "wb") as f:
                f.write(data)
            os.replace(tmp_path, dest)
            if rel_posix.startswith("app/web/"):
                reload_ui = True

        updated.append(rel_posix)

    done_msg = (
        f"Готово! Обновлено файлов: {len(updated)}. Перезапуск…"
        if exe_updated
        else f"Готово! Обновлено файлов: {len(updated)}."
    )
    log_fn(done_msg, "success")
    _emit("done", done_msg, max(total_bytes, 1), max(total_bytes, 1))
    return {
        "ok": True,
        "updated_count": len(updated),
        "restart_required": exe_updated,
        "exe_updated": exe_updated,
        "exe_path": exe_real_path,
        "exe_new_path": exe_new_path,
        "reload_ui": reload_ui,
        "remote_version": remote_version,
    }

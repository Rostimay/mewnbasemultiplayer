import glob
import json
import os
import re
import shutil
import stat
import subprocess
import sys
import tempfile
import time
import zipfile

try:
    import psutil
except ImportError:
    psutil = None

import mewn_config
from mewn_backup import has_steam_cloud_markers
from mewn_config import (
    AGENT_JAR_NAME,
    COOP_PATCH_PATH,
    DIFFICULTY_KEYS,
    LAUNCHER_SETTINGS_PATH,
    LOCAL_JAVA_HOME,
    MODS_DIR,
    MOD_JAR_NAME,
    MOD_SOURCE,
    USE_AGENT,
    USE_MEWNFORGE,
    get_coop_patch_version,
)


SYNC_FILES = [
    "items.json",
    "suit_upgrades.json",
    "creatures.json",
    "weather.json",
    "resource_tiles.json",
    "techTree.json",
    "techtree.atlas",
]

DEATH_KEYWORDS = [
    "Showing menu: GameOverMenu",
    "You starved to death",
    "You ran out of oxygen",
    "You died",
    "Вы погибли от голода",
    "У вас кончился кислород",
    "Вы погибли",
    "ИГРА ОКОНЧЕНА",
]

DEATH_EXCLUDE_KEYWORDS = (
    "gamewinmenu",
    "success",
    "mission complete",
    "вы выполнили миссию",
    "screenspace/",
)

_LOAD_WORLD_RE = re.compile(r"GameLoader:\s*Loading game from folder\s+([^\r\n]+)", re.IGNORECASE)
_SAVE_WORLD_RE = re.compile(r"GameLoader:\s*Writing gameSaveData:\s*([^\r\n]+)", re.IGNORECASE)
_CREATE_NO_WINDOW = 0x08000000 if os.name == "nt" else 0

DEFAULT_LAUNCHER_SETTINGS = {
    "difficulty": "easy",
    "hardcore": False,
    "auto_backup": True,
    "backup_interval_min": 5,
    "max_backups_per_world": 20,
    "use_agent": False,
    "borderless_fullscreen": True,
    "vehicle_push_enabled": False,
    "log_host_ip": "",
    "auto_send_logs": True,
    "receive_friend_logs": True,
    "update_host": "",
    "game_dir": "",
}


def log_stdout(message, tag="info"):
    print(f"[{tag}] {message}")


def load_launcher_settings():
    settings = dict(DEFAULT_LAUNCHER_SETTINGS)
    if os.path.exists(LAUNCHER_SETTINGS_PATH):
        try:
            with open(LAUNCHER_SETTINGS_PATH, "r", encoding="utf-8") as f:
                raw = json.load(f)
            if isinstance(raw, dict):
                settings.update(raw)
        except (OSError, json.JSONDecodeError):
            pass
    if settings.get("difficulty") not in DIFFICULTY_KEYS:
        settings["difficulty"] = "easy"
    settings["hardcore"] = bool(settings.get("hardcore", False))
    settings["auto_backup"] = bool(settings.get("auto_backup", True))
    settings["use_agent"] = bool(settings.get("use_agent", False))
    settings["borderless_fullscreen"] = bool(settings.get("borderless_fullscreen", True))
    settings["vehicle_push_enabled"] = bool(settings.get("vehicle_push_enabled", False))
    try:
        settings["backup_interval_min"] = max(1, min(120, int(settings.get("backup_interval_min", 5))))
    except (TypeError, ValueError):
        settings["backup_interval_min"] = 5
    try:
        settings["max_backups_per_world"] = max(3, min(200, int(settings.get("max_backups_per_world", 20))))
    except (TypeError, ValueError):
        settings["max_backups_per_world"] = 20
    settings["update_host"] = str(settings.get("update_host") or "").strip()
    settings["game_dir"] = str(settings.get("game_dir") or "").strip()
    return settings


def save_launcher_settings(settings):
    merged = dict(DEFAULT_LAUNCHER_SETTINGS)
    merged.update(settings or {})
    if merged.get("difficulty") not in DIFFICULTY_KEYS:
        merged["difficulty"] = "easy"
    merged["hardcore"] = bool(merged.get("hardcore", False))
    merged["auto_backup"] = bool(merged.get("auto_backup", True))
    merged["use_agent"] = bool(merged.get("use_agent", False))
    merged["borderless_fullscreen"] = bool(merged.get("borderless_fullscreen", True))
    merged["vehicle_push_enabled"] = bool(merged.get("vehicle_push_enabled", False))
    merged["backup_interval_min"] = max(1, min(120, int(merged.get("backup_interval_min", 5))))
    merged["max_backups_per_world"] = max(3, min(200, int(merged.get("max_backups_per_world", 20))))
    merged["update_host"] = str(merged.get("update_host") or "").strip()
    merged["game_dir"] = str(merged.get("game_dir") or "").strip()
    os.makedirs(os.path.dirname(LAUNCHER_SETTINGS_PATH), exist_ok=True)
    tmp_path = LAUNCHER_SETTINGS_PATH + ".tmp"
    with open(tmp_path, "w", encoding="utf-8") as f:
        json.dump(merged, f, indent=2, ensure_ascii=False)
    os.replace(tmp_path, LAUNCHER_SETTINGS_PATH)
    return merged


def is_game_running():
    """Return True if MewnBase.exe or a Java process running desktop-1.0.jar is active."""
    if psutil is None:
        return False
    try:
        for proc in psutil.process_iter(["name", "cmdline"]):
            try:
                name = (proc.info.get("name") or "").lower()
                if name == "mewnbase.exe":
                    return True
                if name in ("java.exe", "javaw.exe", "java"):
                    cmdline = " ".join(proc.info.get("cmdline") or []).lower()
                    if "desktop-1.0.jar" in cmdline or "com.cairn4.moonbase" in cmdline:
                        return True
            except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess):
                continue
    except Exception:
        return False
    return False


def ensure_game_layout():
    if not os.path.isdir(mewn_config.GAME_DIR):
        raise FileNotFoundError(f"Game directory not found: {mewn_config.GAME_DIR}")
    if not os.path.exists(mewn_config.JAR_PATH):
        raise FileNotFoundError(f"Game JAR not found: {mewn_config.JAR_PATH}")
    os.makedirs(mewn_config.DATA_DIR, exist_ok=True)


def ensure_jar_backup(log_fn=log_stdout):
    ensure_game_layout()
    backup_path = mewn_config.JAR_PATH + ".vanilla.bak"
    if os.path.exists(backup_path):
        return backup_path
    shutil.copy2(mewn_config.JAR_PATH, backup_path)
    log_fn(f"Создана резервная копия ванильного JAR: {backup_path}", "success")
    return backup_path


def _sha256_file(path):
    import hashlib

    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def _get_patch_stamp_path():
    return mewn_config.JAR_PATH + ".patch_stamp.json"


_STORED_EXTS = (".png", ".jpg", ".jpeg", ".ogg", ".mp3", ".wav", ".zip", ".jar", ".gz")


def _build_patch_signature(difficulty, include_coop, use_tech_tree, backup_path, tech_json, tech_atlas):
    bst = os.stat(backup_path)
    sig = {
        "difficulty": str(difficulty),
        "include_coop": bool(include_coop),
        "use_tech_tree": bool(use_tech_tree),
        "backup_size": int(bst.st_size),
        "backup_mtime": int(bst.st_mtime),
        "coop_patch_sha256": _sha256_file(COOP_PATCH_PATH) if include_coop and os.path.isfile(COOP_PATCH_PATH) else "",
        "tech_json_sha256": _sha256_file(tech_json) if use_tech_tree and os.path.isfile(tech_json) else "",
        "tech_atlas_sha256": _sha256_file(tech_atlas) if use_tech_tree and os.path.isfile(tech_atlas) else "",
    }
    return sig


def detect_steam_persona_name():
    """Read MostRecent PersonaName from Steam loginusers.vdf via Registry + fallback paths."""
    candidates = []
    if os.name == "nt":
        try:
            import winreg

            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Valve\Steam") as key:
                steam_path, _ = winreg.QueryValueEx(key, "SteamPath")
            if steam_path:
                candidates.append(os.path.join(os.path.normpath(steam_path), "config", "loginusers.vdf"))
        except Exception:
            pass
    for base in (
        r"D:\Steam",
        r"C:\Program Files (x86)\Steam",
        r"C:\Program Files\Steam",
    ):
        cand = os.path.join(base, "config", "loginusers.vdf")
        if cand not in candidates:
            candidates.append(cand)

    for vdf_path in candidates:
        if not os.path.isfile(vdf_path):
            continue
        try:
            raw = open(vdf_path, "r", encoding="utf-8", errors="ignore").read()
            blocks = re.findall(r'"\d{17}"\s*\{([^}]+)\}', raw)
            first_name = ""
            for block in blocks:
                m_name = re.search(r'"PersonaName"\s+"([^"]+)"', block)
                if not m_name:
                    continue
                name = m_name.group(1).strip()
                if name and not first_name:
                    first_name = name
                if re.search(r'"MostRecent"\s+"1"', block) and name:
                    return name
            if first_name:
                return first_name
        except OSError:
            continue
    return ""


def restore_jar_backup(log_fn=log_stdout):
    backup_path = mewn_config.JAR_PATH + ".vanilla.bak"
    if not os.path.exists(backup_path):
        log_fn(f"Резервная копия ванильного JAR не найдена: {backup_path}", "warning")
        return False
    tmp_path = os.path.join(os.path.dirname(mewn_config.JAR_PATH), "desktop-1.0.jar.restore.tmp")
    shutil.copy2(backup_path, tmp_path)
    os.replace(tmp_path, mewn_config.JAR_PATH)
    stamp_path = _get_patch_stamp_path()
    if os.path.exists(stamp_path):
        try:
            os.remove(stamp_path)
        except OSError:
            pass
    log_fn("Ванильный desktop-1.0.jar восстановлен из резервной копии.", "success")
    return True


def get_coop_patch_status():
    return {
        "available": os.path.isfile(COOP_PATCH_PATH),
        "version": get_coop_patch_version(),
        "path": COOP_PATCH_PATH,
    }


def _load_coop_overlay():
    """Load MewnBaseMP class overlay entries keyed by normalized archive path."""
    if not os.path.isfile(COOP_PATCH_PATH):
        raise FileNotFoundError(f"COOP-патч не найден: {COOP_PATCH_PATH}")
    overlay = {}
    with zipfile.ZipFile(COOP_PATCH_PATH, "r") as zf:
        for info in zf.infolist():
            if info.is_dir():
                continue
            norm = info.filename.replace("\\", "/").lstrip("/")
            idx = norm.find("com/")
            if idx < 0:
                continue
            norm = norm[idx:]
            overlay[norm] = zf.read(info.filename)
    return overlay


def patch_jar(difficulty, log_fn=log_stdout, include_coop=False, apply_tech_tree=True):
    if is_game_running():
        log_fn("Игра уже запущена! Закройте MewnBase перед патчингом JAR.", "error")
        return False

    backup_path = ensure_jar_backup(log_fn)
    diff_path = os.path.join(MODS_DIR, difficulty)
    tech_json = os.path.join(diff_path, "techTree.json")
    tech_atlas = os.path.join(diff_path, "techtree.atlas")
    use_tech_tree = bool(apply_tech_tree and os.path.exists(tech_json))

    coop_overlay = {}
    if include_coop:
        try:
            coop_overlay = _load_coop_overlay()
            log_fn(
                f"Подключён COOP-патч MewnBaseMP {get_coop_patch_version()} ({len(coop_overlay)} классов).",
                "info",
            )
        except Exception as exc:
            log_fn(f"Не удалось загрузить COOP-патч: {exc}", "error")
            return False

    if not use_tech_tree and not coop_overlay:
        if not os.path.exists(tech_json):
            log_fn(f"techTree.json не найден в {diff_path}, пропускаю патч JAR.", "warning")
        return True

    mode_label = f"COOP + {difficulty}" if include_coop else difficulty
    stamp_path = _get_patch_stamp_path()
    sig = None
    try:
        sig = _build_patch_signature(difficulty, include_coop, use_tech_tree, backup_path, tech_json, tech_atlas)
        if os.path.isfile(stamp_path) and os.path.isfile(mewn_config.JAR_PATH):
            with open(stamp_path, "r", encoding="utf-8") as sf:
                saved = json.load(sf)
            jst = os.stat(mewn_config.JAR_PATH)
            if (
                isinstance(saved, dict)
                and saved.get("signature") == sig
                and int(saved.get("jar_size", -1)) == int(jst.st_size)
                and int(saved.get("jar_mtime", -1)) == int(jst.st_mtime)
            ):
                log_fn(f"JAR уже актуален ({mode_label}) — пропускаю пересборку (быстрый запуск).", "success")
                return True
    except Exception:
        pass

    log_fn(f"Патчу JAR от чистого бэкапа ({mode_label})...", "info")
    jar_dir = os.path.dirname(mewn_config.JAR_PATH)
    fd, temp_jar = tempfile.mkstemp(prefix="mewn_patch_", suffix=".jar.tmp", dir=jar_dir)
    os.close(fd)

    skip_names = {name.lower() for name in coop_overlay.keys()}
    if use_tech_tree:
        skip_names.update(("techtree.json", "techtree.atlas"))

    try:
        with zipfile.ZipFile(backup_path, "r") as zin:
            with zipfile.ZipFile(temp_jar, "w", compression=zipfile.ZIP_DEFLATED) as zout:
                for item in zin.infolist():
                    norm_name = item.filename.replace("\\", "/").lstrip("/").lower()
                    if norm_name not in skip_names:
                        ct = zipfile.ZIP_STORED if norm_name.endswith(_STORED_EXTS) else zipfile.ZIP_DEFLATED
                        info_out = zipfile.ZipInfo(item.filename, date_time=item.date_time)
                        info_out.compress_type = ct
                        info_out.external_attr = item.external_attr
                        zout.writestr(info_out, zin.read(item.filename))
                for arcname, payload in coop_overlay.items():
                    zout.writestr(arcname, payload)
                if use_tech_tree:
                    zout.write(tech_json, "techTree.json")
                    if os.path.exists(tech_atlas):
                        zout.write(tech_atlas, "techtree.atlas")

        os.replace(temp_jar, mewn_config.JAR_PATH)
        if sig is not None:
            try:
                jst = os.stat(mewn_config.JAR_PATH)
                with open(stamp_path, "w", encoding="utf-8") as sf:
                    json.dump(
                        {
                            "signature": sig,
                            "jar_size": int(jst.st_size),
                            "jar_mtime": int(jst.st_mtime),
                        },
                        sf,
                        indent=2,
                    )
            except OSError:
                pass
        log_fn(f"JAR успешно пропатчен ({mode_label}).", "success")
        return True
    except Exception as exc:
        log_fn(f"Ошибка патча JAR: {exc}", "error")
        if os.path.exists(temp_jar):
            try:
                os.remove(temp_jar)
            except OSError:
                pass
        return False


def _cleanup_stale_difficulty_dirs(log_fn=log_stdout):
    removed = 0
    for diff in DIFFICULTY_KEYS:
        subdir = os.path.join(mewn_config.DATA_DIR, diff)
        if os.path.isdir(subdir):
            try:
                shutil.rmtree(subdir)
                removed += 1
            except OSError as exc:
                log_fn(f"Не удалось удалить старую папку data/{diff}: {exc}", "warning")
    if removed:
        log_fn(f"Очищено устаревших подпапок сложностей в data/: {removed}", "info")


def sync_external_data(difficulty, log_fn=log_stdout):
    diff_path = os.path.join(MODS_DIR, difficulty)
    if not os.path.isdir(diff_path):
        log_fn(f"Папка сложности не найдена: {diff_path}", "error")
        return 0

    os.makedirs(mewn_config.DATA_DIR, exist_ok=True)
    _cleanup_stale_difficulty_dirs(log_fn)

    synced = 0
    for filename in SYNC_FILES:
        src = os.path.join(diff_path, filename)
        if not os.path.exists(src):
            nested_src = os.path.join(diff_path, "game", "data", filename)
            src = nested_src if os.path.exists(nested_src) else src
        if not os.path.exists(src):
            continue

        shutil.copy2(src, os.path.join(mewn_config.DATA_DIR, filename))
        synced += 1

    log_fn(f"Синхронизировано {synced} файлов данных для сложности «{difficulty}».", "info")
    return synced


def restore_vanilla_state(log_fn=log_stdout):
    """Restore clean vanilla JAR and easy/vanilla JSON data files."""
    if is_game_running():
        log_fn("Игра сейчас запущена! Закройте MewnBase перед откатом к ванилле.", "error")
        return False
    ok = restore_jar_backup(log_fn)
    if not ok:
        return False
    sync_external_data("easy", log_fn)
    log_fn("Игра возвращена в чистое ванильное состояние.", "success")
    return True


def write_config(difficulty, hardcore):
    os.makedirs(os.path.dirname(mewn_config.CONFIG_PATH), exist_ok=True)
    with open(mewn_config.CONFIG_PATH, "w", encoding="utf-8") as file:
        json.dump({"difficulty": difficulty, "hardcore": bool(hardcore)}, file, indent=2)


def prepare_borderless_settings(log_fn=log_stdout):
    """Force FULL_SCREEN: false and FULLHD: true in LibGDX settings.json (preserves unquoted format)."""
    settings_path = os.path.join(mewn_config.GAME_DIR, "settings.json")
    if not os.path.isfile(settings_path):
        return False
    try:
        with open(settings_path, "r", encoding="utf-8") as f:
            content = f.read()
        updated = re.sub(r"(?im)^(\s*FULL_SCREEN\s*:\s*)true\b", r"\1false", content)
        updated = re.sub(r"(?im)^(\s*FULLHD\s*:\s*)false\b", r"\1true", updated)
        if updated != content:
            tmp_path = settings_path + ".tmp"
            with open(tmp_path, "w", encoding="utf-8") as f:
                f.write(updated)
            os.replace(tmp_path, settings_path)
            log_fn("settings.json: FULL_SCREEN=false, FULLHD=true (режим без рамок).", "info")
        return True
    except OSError as exc:
        log_fn(f"Не удалось обновить settings.json: {exc}", "warning")
        return False


def apply_borderless_window(pid, log_fn=log_stdout, timeout=20.0):
    """Strip window borders and stretch MewnBase window edge-to-edge on its monitor."""
    if os.name != "nt" or not pid:
        return False
    try:
        import ctypes
        from ctypes import wintypes

        user32 = ctypes.windll.user32
        try:
            user32.SetProcessDPIAware()
        except Exception:
            pass

        GWL_STYLE = -16
        GWL_EXSTYLE = -20
        WS_CAPTION = 0x00C00000
        WS_THICKFRAME = 0x00040000
        WS_MINIMIZEBOX = 0x00020000
        WS_MAXIMIZEBOX = 0x00010000
        WS_SYSMENU = 0x00080000
        WS_EX_DLGMODALFRAME = 0x00000001
        WS_EX_CLIENTEDGE = 0x00000200
        WS_EX_STATICEDGE = 0x00020000
        SWP_NOZORDER = 0x0004
        SWP_NOOWNERZORDER = 0x0200
        SWP_FRAMECHANGED = 0x0020
        SWP_SHOWWINDOW = 0x0040
        MONITOR_DEFAULTTONEAREST = 2

        class RECT(ctypes.Structure):
            _fields_ = [
                ("left", ctypes.c_long),
                ("top", ctypes.c_long),
                ("right", ctypes.c_long),
                ("bottom", ctypes.c_long),
            ]

        class MONITORINFO(ctypes.Structure):
            _fields_ = [
                ("cbSize", wintypes.DWORD),
                ("rcMonitor", RECT),
                ("rcWork", RECT),
                ("dwFlags", wintypes.DWORD),
            ]

        WNDENUMPROC = ctypes.WINFUNCTYPE(ctypes.c_bool, wintypes.HWND, wintypes.LPARAM)

        def find_game_hwnd():
            found = []

            def _cb(hwnd, _lparam):
                if not user32.IsWindowVisible(hwnd):
                    return True
                proc_id = wintypes.DWORD(0)
                user32.GetWindowThreadProcessId(hwnd, ctypes.byref(proc_id))
                if proc_id.value != pid:
                    return True
                length = user32.GetWindowTextLengthW(hwnd)
                if length <= 0:
                    return True
                buf = ctypes.create_unicode_buffer(length + 1)
                user32.GetWindowTextW(hwnd, buf, length + 1)
                if "mewnbase" in buf.value.lower():
                    found.append(hwnd)
                    return False
                return True

            user32.EnumWindows(WNDENUMPROC(_cb), 0)
            return found[0] if found else None

        deadline = time.monotonic() + timeout
        hwnd = None
        while time.monotonic() < deadline:
            hwnd = find_game_hwnd()
            if hwnd:
                break
            time.sleep(0.25)

        if not hwnd:
            return False

        # Give LibGDX a moment to finish initial window setup
        time.sleep(0.45)

        get_style = user32.GetWindowLongPtrW if ctypes.sizeof(ctypes.c_void_p) == 8 else user32.GetWindowLongW
        set_style = user32.SetWindowLongPtrW if ctypes.sizeof(ctypes.c_void_p) == 8 else user32.SetWindowLongW

        style = get_style(hwnd, GWL_STYLE)
        style &= ~(WS_CAPTION | WS_THICKFRAME | WS_MINIMIZEBOX | WS_MAXIMIZEBOX | WS_SYSMENU)
        set_style(hwnd, GWL_STYLE, style)

        ex_style = get_style(hwnd, GWL_EXSTYLE)
        ex_style &= ~(WS_EX_DLGMODALFRAME | WS_EX_CLIENTEDGE | WS_EX_STATICEDGE)
        set_style(hwnd, GWL_EXSTYLE, ex_style)

        monitor = user32.MonitorFromWindow(hwnd, MONITOR_DEFAULTTONEAREST)
        mi = MONITORINFO()
        mi.cbSize = ctypes.sizeof(MONITORINFO)
        if user32.GetMonitorInfoW(monitor, ctypes.byref(mi)):
            x = mi.rcMonitor.left
            y = mi.rcMonitor.top
            w = mi.rcMonitor.right - mi.rcMonitor.left
            h = mi.rcMonitor.bottom - mi.rcMonitor.top
        else:
            x, y = 0, 0
            w = user32.GetSystemMetrics(0)
            h = user32.GetSystemMetrics(1)

        user32.SetWindowPos(
            hwnd,
            0,
            x,
            y,
            w,
            h + 1,
            SWP_NOZORDER | SWP_NOOWNERZORDER | SWP_FRAMECHANGED | SWP_SHOWWINDOW,
        )
        log_fn(f"Окно переведено в режим «без рамок» ({w}x{h}) — фикс курсора и мигания.", "success")
        return True
    except Exception as exc:
        log_fn(f"Не удалось включить режим «без рамок»: {exc}", "warning")
        return False


def get_latest_save_folder(saves_dir=None):
    target_root = saves_dir or mewn_config.SAVES_DIR
    if not os.path.exists(target_root):
        return None
    latest_time = 0
    latest_folder = None
    for entry in os.scandir(target_root):
        if entry.is_dir():
            for marker in ("gameSave.json", "worldData.json"):
                save_file = os.path.join(entry.path, marker)
                if os.path.exists(save_file):
                    mtime = os.path.getmtime(save_file)
                    if mtime > latest_time:
                        latest_time = mtime
                        latest_folder = entry.path
    return latest_folder


def is_death_log_line(line_str):
    """Return True if a game log line indicates a real player death / GameOverMenu."""
    if not line_str:
        return False
    low = line_str.lower()
    if any(excl in low for excl in DEATH_EXCLUDE_KEYWORDS):
        return False
    return any(key.lower() in low for key in DEATH_KEYWORDS)


def extract_active_world_from_log(line_str):
    """Extract the active world folder name from GameLoader log lines (ignoring prevSave previews)."""
    if not line_str:
        return None
    m_load = _LOAD_WORLD_RE.search(line_str)
    if m_load:
        folder = m_load.group(1).strip().strip('"').strip("'")
        # Ignore LoadGameMenu previews like "Binance/prevSave1"
        if folder and "/" not in folder and "\\" not in folder and folder not in (".", ".."):
            return folder
    m_save = _SAVE_WORLD_RE.search(line_str)
    if m_save:
        folder = m_save.group(1).strip().strip('"').strip("'")
        if folder and "/" not in folder and "\\" not in folder and folder not in (".", ".."):
            return folder
    return None


def force_kill_game_process(proc, log_fn=log_stdout):
    """Force-terminate the game process tree and wait until locks on saves/ are released."""
    pid = getattr(proc, "pid", None)
    if pid is None:
        return True

    if psutil is not None:
        try:
            parent = psutil.Process(pid)
            children = parent.children(recursive=True)
            for child in children:
                try:
                    child.kill()
                except (psutil.NoSuchProcess, psutil.AccessDenied):
                    pass
            try:
                parent.kill()
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                pass
            psutil.wait_procs(children + [parent], timeout=5)
        except psutil.NoSuchProcess:
            pass
        except Exception as exc:
            log_fn(f"Предупреждение при завершении процесса через psutil: {exc}", "warning")

    if proc.poll() is None:
        try:
            proc.kill()
            proc.wait(timeout=5)
        except Exception:
            pass

    if os.name == "nt" and proc.poll() is None:
        try:
            subprocess.run(
                ["taskkill", "/F", "/T", "/PID", str(pid)],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                creationflags=_CREATE_NO_WINDOW,
                timeout=8,
            )
        except Exception as exc:
            log_fn(f"taskkill завершился с ошибкой: {exc}", "warning")

    # Wait briefly for OS to release file handles held by the JVM
    deadline = time.monotonic() + 4.0
    while time.monotonic() < deadline:
        if proc.poll() is not None and not is_game_running():
            break
        time.sleep(0.2)

    killed = proc.poll() is not None
    if killed:
        log_fn(f"Процесс игры принудительно завершён (PID {pid}).", "warning")
    else:
        log_fn(f"Не удалось подтвердить завершение процесса игры (PID {pid}).", "error")
    return killed


def _clear_readonly_and_retry(func, path):
    try:
        os.chmod(path, stat.S_IWRITE | stat.S_IREAD)
    except OSError:
        pass
    func(path)


def force_delete_save_folder(target_save, log_fn=log_stdout, saves_dir=None):
    """Force-delete a single world folder inside saves_dir with retries, chmod, and Windows fallback."""
    if not target_save:
        return False

    saves_root = os.path.realpath(saves_dir or mewn_config.SAVES_DIR)
    target_real = os.path.realpath(target_save)
    if os.path.commonpath([saves_root, target_real]) != saves_root or target_real == saves_root:
        log_fn(f"Отказ удаления: путь вне папки saves ({target_save}).", "error")
        return False
    if not os.path.exists(target_real):
        return True

    def _onexc(func, path, _exc):
        _clear_readonly_and_retry(func, path)

    def _onerror(func, path, _exc_info):
        _clear_readonly_and_retry(func, path)

    for attempt in range(12):
        try:
            if sys.version_info >= (3, 12):
                shutil.rmtree(target_real, onexc=_onexc)
            else:
                shutil.rmtree(target_real, onerror=_onerror)
        except OSError:
            pass
        if not os.path.exists(target_real):
            return True
        time.sleep(0.35)

    # Windows fallback: cmd rmdir /s /q
    if os.name == "nt":
        try:
            subprocess.run(
                ["cmd", "/c", "rmdir", "/s", "/q", target_real],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                creationflags=_CREATE_NO_WINDOW,
                timeout=10,
            )
        except Exception:
            pass
        if not os.path.exists(target_real):
            return True

    # Last resort: walk bottom-up and remove every file/dir individually after clearing read-only
    for root, dirs, files in os.walk(target_real, topdown=False):
        for fname in files:
            fpath = os.path.join(root, fname)
            try:
                os.chmod(fpath, stat.S_IWRITE | stat.S_IREAD)
                os.remove(fpath)
            except OSError:
                pass
        for dname in dirs:
            dpath = os.path.join(root, dname)
            try:
                os.chmod(dpath, stat.S_IWRITE | stat.S_IREAD)
                os.rmdir(dpath)
            except OSError:
                pass
    try:
        os.rmdir(target_real)
    except OSError:
        pass

    if not os.path.exists(target_real):
        return True

    remaining_saves = []
    for root, _, files in os.walk(target_real):
        for fname in files:
            if fname in ("gameSave.json", "worldData.json"):
                remaining_saves.append(os.path.join(root, fname))
    if not remaining_saves:
        log_fn(
            f"Файлы сохранения удалены, но пустая папка {os.path.basename(target_real)} ещё занята системой.",
            "warning",
        )
        return True

    log_fn(f"Не удалось полностью удалить {target_real}: занято другим процессом.", "error")
    return False


def resolve_java_bin():
    """Find a working javaw.exe/java.exe: local JDK21, JAVA_HOME, PATH, game JRE, or common Program Files JDKs."""
    candidates = []
    for exe_name in ("javaw.exe", "java.exe"):
        if LOCAL_JAVA_HOME:
            candidates.append(os.path.join(LOCAL_JAVA_HOME, "bin", exe_name))
        env_java_home = os.environ.get("JAVA_HOME", "").strip()
        if env_java_home:
            candidates.append(os.path.join(env_java_home, "bin", exe_name))
        which_java = shutil.which(exe_name[:-4])
        if which_java:
            candidates.append(which_java)
        candidates.append(os.path.join(mewn_config.GAME_DIR, "jre", "bin", exe_name))
        for pattern in (
            rf"C:\Program Files\Eclipse Adoptium\*\bin\{exe_name}",
            rf"C:\Program Files\Java\*\bin\{exe_name}",
            rf"C:\Program Files\Microsoft\jdk-*\bin\{exe_name}",
        ):
            candidates.extend(sorted(glob.glob(pattern), reverse=True))

    for path in candidates:
        if path and os.path.exists(path):
            return path
    return None


def check_install_status():
    game_jars_dir = os.path.join(mewn_config.GAME_DIR, "game")
    has_desktop = os.path.exists(os.path.join(game_jars_dir, "desktop-1.0.jar"))
    has_mewnforge = all(
        os.path.exists(os.path.join(game_jars_dir, jar))
        for jar in ("mewnforge-0.2.jar", "jbi-0.2.jar")
    )
    has_agent = os.path.exists(os.path.join(game_jars_dir, AGENT_JAR_NAME))
    return has_desktop, has_mewnforge, has_agent


def get_detailed_status():
    has_desktop, has_mewnforge, has_agent = check_install_status()
    java_path = resolve_java_bin()
    return {
        "game_jar": has_desktop,
        "vanilla_backup": os.path.exists(mewn_config.JAR_PATH + ".vanilla.bak"),
        "mewnforge": has_mewnforge,
        "agent_jar": has_agent,
        "java_ok": bool(java_path),
        "java_path": java_path or "",
        "steam_cloud_detected": has_steam_cloud_markers(mewn_config.GAME_DIR),
        "game_running": is_game_running(),
        "coop_patch": get_coop_patch_status(),
    }


def install_mod_jar(log_fn=log_stdout):
    if not os.path.exists(MOD_SOURCE):
        log_fn(f"Mod JAR не найден по пути {MOD_SOURCE}", "warning")
        return False
    dst = os.path.join(mewn_config.GAME_DIR, "game", MOD_JAR_NAME)
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    shutil.copy2(MOD_SOURCE, dst)
    log_fn("AntigravityMod JAR установлен в папку игры.", "success")
    return True


def build_java_command(log_fn=log_stdout, use_agent=None):
    java_bin = resolve_java_bin()
    if not java_bin:
        raise FileNotFoundError("Java не найдена ни в MewnBase-JDK21, ни в PATH, ни в папке игры.")

    effective_use_agent = USE_AGENT if use_agent is None else bool(use_agent)
    game_jars_dir = os.path.join(mewn_config.GAME_DIR, "game")
    jars = []
    for jar in ("asm-9.7.1.jar", "asm-tree-9.7.jar", "asm-util-9.7.1.jar", "jbi-0.2.jar"):
        if os.path.exists(os.path.join(game_jars_dir, jar)):
            jars.append(os.path.join("game", jar))

    agent_path = os.path.join(game_jars_dir, AGENT_JAR_NAME)
    agent_active = effective_use_agent and not USE_MEWNFORGE and os.path.exists(agent_path)
    if agent_active:
        jars.append(os.path.join("game", AGENT_JAR_NAME))

    if USE_MEWNFORGE and os.path.exists(os.path.join(game_jars_dir, "mewnforge-0.2.jar")):
        jars.append(os.path.join("game", "mewnforge-0.2.jar"))
        main_class = "com.neoclar.mewnforge.java.GameLoader"
        log_fn("MewnForge обнаружен, использую GameLoader.", "info")
    else:
        main_class = "com.cairn4.moonbase.desktop.DesktopLauncher"

    if os.path.exists(mewn_config.JAR_PATH):
        jars.append(os.path.join("game", "desktop-1.0.jar"))

    mod_jar_path = os.path.join(game_jars_dir, MOD_JAR_NAME)
    if USE_MEWNFORGE and os.path.exists(mod_jar_path):
        jars.append(os.path.join("game", MOD_JAR_NAME))
        log_fn("AntigravityMod подключён.", "success")

    if any(k in java_bin.lower() for k in ("jdk21", "jdk-21", "jdk_21", "java-21")):
        cmd = [java_bin, "-XX:+UseZGC", "-XX:+ZGenerational", "-Xms512M", "-Xmx3G", "-Dfile.encoding=UTF-8"]
    else:
        cmd = [java_bin, "-Xms512M", "-Xmx2G", "-Dfile.encoding=UTF-8"]
    try:
        _steam_nick = detect_steam_persona_name()
        if _steam_nick:
            cmd.append(f"-Dmewnbase.steamNick={_steam_nick}")
            log_fn(f"Ник Steam: {_steam_nick}", "info")
    except Exception:
        pass
    try:
        _ls = load_launcher_settings()
        _vpush = "true" if _ls.get("vehicle_push_enabled", False) else "false"
    except Exception:
        _vpush = "false"
    cmd.append(f"-Dmewnbase.vehiclePush={_vpush}")
    if agent_active:
        cmd.append("-javaagent:" + os.path.join("game", AGENT_JAR_NAME))
        log_fn("AntigravityAgent (coop) включён.", "warning")
    else:
        log_fn("Запуск без Coop-агента (чистый режим).", "info")
    cmd.extend(["-cp", ";".join(jars), main_class])
    return cmd


def launch_managed_process(use_agent=False, log_fn=log_stdout):
    """Launch MewnBase with piped stdout/stderr for real-time logging & hardcore monitoring."""
    cmd = build_java_command(log_fn, use_agent=use_agent)
    log_fn(f"Запускаю: {os.path.basename(cmd[0])} {' '.join(cmd[1:4])} ... {cmd[-1]}", "info")
    return subprocess.Popen(
        cmd,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        bufsize=1,
        universal_newlines=False,
        cwd=mewn_config.GAME_DIR,
        creationflags=_CREATE_NO_WINDOW,
    )


def launch_process(hardcore=False, log_fn=log_stdout, use_agent=None):
    """Legacy launcher helper kept compatible with MewnLauncher.py / MewnLauncher_GUI.py."""
    cmd = build_java_command(log_fn, use_agent=use_agent)
    log_fn(f"Starting: java -cp ... {cmd[-1]}", "info")
    log_path = os.path.join(mewn_config.GAME_DIR, "mewnbase_last_run.log")
    if hardcore:
        return subprocess.Popen(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            bufsize=1,
            universal_newlines=False,
            cwd=mewn_config.GAME_DIR,
            creationflags=_CREATE_NO_WINDOW,
        )
    log_file = open(log_path, "wb")
    try:
        return subprocess.Popen(
            cmd,
            stdout=log_file,
            stderr=subprocess.STDOUT,
            cwd=mewn_config.GAME_DIR,
            creationflags=_CREATE_NO_WINDOW,
        )
    finally:
        log_file.close()


def wipe_latest_save_after_death(log_fn=log_stdout, world_name=None, saves_dir=None):
    target_root = saves_dir or mewn_config.SAVES_DIR
    target_save = None
    if world_name and os.path.basename(world_name) == world_name and world_name not in (".", ".."):
        candidate = os.path.join(target_root, world_name)
        if os.path.exists(candidate):
            target_save = candidate
    if not target_save:
        target_save = get_latest_save_folder(target_root)
    if not target_save:
        log_fn("Не удалось определить папку сохранения для удаления.", "warning")
        return False

    name = os.path.basename(target_save)
    ok = force_delete_save_folder(target_save, log_fn=log_fn, saves_dir=target_root)
    if ok:
        log_fn(f"СОХРАНЕНИЕ УДАЛЕНО ({name}). Permadeath выполнен.", "death")
    else:
        log_fn(f"ОШИБКА: не удалось удалить сохранение ({name}).", "error")
    return ok

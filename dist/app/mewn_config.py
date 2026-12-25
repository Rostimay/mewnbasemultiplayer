"""Shared paths and auto-detection for MewnBase Launcher.

Works both from Python source (app/MewnLauncher_App.py) and frozen PyInstaller EXE
(MewnBase Launcher.exe in the root folder).
"""

import json
import os
import re
import sys

LAUNCHER_VERSION = "5.2"
GITHUB_UPDATE_REPO = "Rostimay/mewnbasemultiplayer"
GITHUB_UPDATE_BRANCH = "master"

if getattr(sys, "frozen", False):
    ROOT_DIR = os.path.dirname(os.path.abspath(sys.executable))
    APP_DIR = os.path.join(ROOT_DIR, "app")
else:
    APP_DIR = os.path.dirname(os.path.abspath(__file__))
    ROOT_DIR = os.path.dirname(APP_DIR)

MODS_DIR = os.environ.get("MEWNBASE_MODS_DIR", os.path.join(ROOT_DIR, "Difficulty_Mods"))
BACKUPS_DIR = os.environ.get("MEWNBASE_BACKUPS_DIR", os.path.join(ROOT_DIR, "SaveBackups"))
LAUNCHER_SETTINGS_PATH = os.path.join(APP_DIR, "launcher_settings.json")
COOP_PATCH_PATH = os.path.join(APP_DIR, "patches", "MewnBaseMP-v1.0.4-1.0.2.zip")
COOP_VERSION_FILE = os.path.join(APP_DIR, "patches", "coop_version.txt")
COOP_PATCH_VERSION = "v1.0.4-fix82 (1.0.2)"
DIFFICULTY_KEYS = ("easy", "medium", "hard", "nightmare", "hell")


def get_coop_patch_version():
    if os.path.isfile(COOP_VERSION_FILE):
        try:
            with open(COOP_VERSION_FILE, "r", encoding="utf-8") as f:
                val = f.read().strip()
            if val:
                return val
        except OSError:
            pass
    return COOP_PATCH_VERSION


def is_valid_game_dir(path):
    return bool(path) and os.path.isfile(os.path.join(path, "game", "desktop-1.0.jar"))


def _read_saved_game_dir():
    if not os.path.isfile(LAUNCHER_SETTINGS_PATH):
        return None
    try:
        with open(LAUNCHER_SETTINGS_PATH, "r", encoding="utf-8") as f:
            data = json.load(f)
        if isinstance(data, dict):
            return data.get("game_dir") or None
    except (OSError, json.JSONDecodeError):
        return None
    return None


def _steam_library_dirs():
    libs = []
    if os.name != "nt":
        return libs
    try:
        import winreg

        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Valve\Steam") as key:
            steam_path, _ = winreg.QueryValueEx(key, "SteamPath")
        if steam_path:
            steam_path = os.path.normpath(steam_path)
            libs.append(steam_path)
            vdf_path = os.path.join(steam_path, "steamapps", "libraryfolders.vdf")
            if os.path.isfile(vdf_path):
                with open(vdf_path, "r", encoding="utf-8", errors="ignore") as f:
                    content = f.read()
                for match in re.finditer(r'"path"\s+"([^"]+)"', content):
                    lib = match.group(1).replace("\\\\", "\\")
                    norm = os.path.normpath(lib)
                    if norm not in libs:
                        libs.append(norm)
    except Exception:
        pass
    return libs


def detect_game_dir(saved_dir=None):
    """Find MewnBase installation across env, saved setting, Steam libraries, and common drives."""
    env_dir = os.environ.get("MEWNBASE_GAME_DIR", "").strip()
    if env_dir and is_valid_game_dir(env_dir):
        return os.path.normpath(env_dir)

    if saved_dir and is_valid_game_dir(saved_dir):
        return os.path.normpath(saved_dir)

    stored_dir = _read_saved_game_dir()
    if stored_dir and is_valid_game_dir(stored_dir):
        return os.path.normpath(stored_dir)

    for lib in _steam_library_dirs():
        candidate = os.path.join(lib, "steamapps", "common", "MewnBase")
        if is_valid_game_dir(candidate):
            return os.path.normpath(candidate)

    for drive in ("C:", "D:", "E:", "F:"):
        for rel in (
            r"Steam\steamapps\common\MewnBase",
            r"Program Files (x86)\Steam\steamapps\common\MewnBase",
            r"Program Files\Steam\steamapps\common\MewnBase",
            r"SteamLibrary\steamapps\common\MewnBase",
            r"Games\MewnBase",
        ):
            candidate = os.path.join(drive + "\\", rel)
            if is_valid_game_dir(candidate):
                return os.path.normpath(candidate)

    return env_dir or stored_dir or r"D:\Steam\steamapps\common\MewnBase"


GAME_DIR = detect_game_dir()
DATA_DIR = os.path.join(GAME_DIR, "data")
SAVES_DIR = os.path.join(GAME_DIR, "saves")
JAR_PATH = os.path.join(GAME_DIR, "game", "desktop-1.0.jar")
CONFIG_PATH = os.path.join(GAME_DIR, "antigravity_config.json")
ORIGINAL_DATA_DIR = os.environ.get(
    "MEWNBASE_ORIGINAL_DATA_DIR",
    os.path.join(ROOT_DIR, "mod_1", "game", "data"),
)


def apply_game_dir(new_dir):
    """Update module-level game paths at runtime."""
    global GAME_DIR, DATA_DIR, SAVES_DIR, JAR_PATH, CONFIG_PATH
    GAME_DIR = os.path.normpath(str(new_dir).strip())
    DATA_DIR = os.path.join(GAME_DIR, "data")
    SAVES_DIR = os.path.join(GAME_DIR, "saves")
    JAR_PATH = os.path.join(GAME_DIR, "game", "desktop-1.0.jar")
    CONFIG_PATH = os.path.join(GAME_DIR, "antigravity_config.json")
    return GAME_DIR


MOD_JAR_NAME = "antigravity_difficulty.jar"
AGENT_JAR_NAME = "antigravity_agent.jar"
MOD_SOURCE = os.path.join(ROOT_DIR, "AntigravityMod", MOD_JAR_NAME)
AGENT_SOURCE = os.path.join(ROOT_DIR, "AntigravityAgent", AGENT_JAR_NAME)
TECHTREE_SRC = os.path.join(ROOT_DIR, "mod_1", "techTree.json")
TECHTREE_ATLAS_SRC = os.path.join(ROOT_DIR, "mod_1", "techtree.atlas")
USE_MEWNFORGE = os.environ.get("MEWNBASE_USE_MEWNFORGE", "0") == "1"
USE_AGENT = os.environ.get("MEWNBASE_USE_AGENT", "0") == "1"

# Fallback Java home: if system java not found, use bundled local JDK.
LOCAL_JAVA_HOME = os.environ.get("MEWNBASE_LOCAL_JAVA_HOME", "")
if not LOCAL_JAVA_HOME:
    local_program_jdk = os.path.join(os.environ.get("LOCALAPPDATA", ""), "Programs", "MewnBase-JDK21")
    if os.path.exists(os.path.join(local_program_jdk, "bin", "java.exe")):
        LOCAL_JAVA_HOME = local_program_jdk
if not LOCAL_JAVA_HOME:
    import tempfile

    local_jdk = os.path.join(tempfile.gettempdir(), "jdk21", "jdk-21.0.11+10")
    if os.path.exists(os.path.join(local_jdk, "bin", "java.exe")):
        LOCAL_JAVA_HOME = local_jdk

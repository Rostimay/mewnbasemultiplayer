"""Friend crash/disconnect log collector & uploader over Radmin VPN / LAN (port 7778).

Stdlib-only module used by both the host (HTTP receiver saving logs into
app/friend_logs/) and friends (auto-upload on crash/exit + 1-click manual send).
"""

import glob
import json
import os
import platform
import re
import shutil
import socket
import threading
import time
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import mewn_config


LOG_RECEIVER_PORT = 7778
FRIEND_LOGS_DIR = os.path.join(mewn_config.APP_DIR, "friend_logs")
SESSION_LOGS_DIR = os.path.join(mewn_config.APP_DIR, "session_logs")
MAX_UPLOAD_BYTES = 2 * 1024 * 1024
MAX_BUNDLE_BYTES = 1200 * 1024
GAME_LOG_TAIL_BYTES = 450 * 1024
MAX_FRIEND_LOGS = 50
MAX_SESSION_LOGS = 10


def _sanitize_token(value, fallback="unknown", max_len=32):
    cleaned = re.sub(r"[^a-zA-Z0-9_-]", "_", str(value or "").strip())
    cleaned = re.sub(r"_+", "_", cleaned).strip("_-")
    if not cleaned:
        return fallback
    return cleaned[:max_len]


def _parse_host_port(raw_host, default_port=LOG_RECEIVER_PORT):
    text = str(raw_host or "").strip()
    if text.startswith("http://"):
        text = text[7:]
    elif text.startswith("https://"):
        text = text[8:]
    text = text.split("/", 1)[0].strip()
    if not text:
        return "", default_port
    if ":" in text:
        host_part, port_part = text.rsplit(":", 1)
        host_part = host_part.strip()
        try:
            port_num = int(port_part.strip())
            if 1 <= port_num <= 65535:
                return host_part, port_num
        except ValueError:
            pass
    return text, default_port


def detect_saved_host_ip():
    """Read last_ip from LibGDX mewnbase_mp_client prefs, ignoring localhost."""
    prefs_path = os.path.expanduser(r"~\.prefs\mewnbase_mp_client")
    if not os.path.isfile(prefs_path):
        return ""
    try:
        content = open(prefs_path, "r", encoding="utf-8", errors="ignore").read()
        m = re.search(r'<entry\s+key="last_ip">\s*([^<\s]+)\s*</entry>', content)
        if not m:
            return ""
        ip = m.group(1).strip()
        if ip.lower() in ("127.0.0.1", "localhost", "0.0.0.0", "::1"):
            return ""
        return ip
    except OSError:
        return ""


def _read_steam_persona():
    candidates = [
        r"D:\Steam\config\loginusers.vdf",
        r"C:\Program Files (x86)\Steam\config\loginusers.vdf",
        r"C:\Program Files\Steam\config\loginusers.vdf",
    ]
    for path in candidates:
        if not os.path.isfile(path):
            continue
        try:
            raw = open(path, "r", encoding="utf-8", errors="ignore").read()
            blocks = re.findall(r'"\d{17}"\s*\{([^}]+)\}', raw)
            first_name = ""
            for block in blocks:
                m_name = re.search(r'"PersonaName"\s+"([^"]+)"', block)
                if not m_name:
                    continue
                name = m_name.group(1).strip()
                if not first_name and name:
                    first_name = name
                if re.search(r'"MostRecent"\s+"1"', block):
                    return name
            if first_name:
                return first_name
        except OSError:
            continue
    return ""


def get_sender_label():
    """Return friendly sender name (Steam PersonaName, OS username, or hostname)."""
    steam_name = _read_steam_persona()
    if steam_name:
        return steam_name
    user = os.environ.get("USERNAME") or os.environ.get("USER") or ""
    if user.strip():
        return user.strip()
    try:
        return socket.gethostname() or "Friend"
    except OSError:
        return "Friend"


def save_local_session_log(log_path, exit_code=None, max_keep=MAX_SESSION_LOGS):
    """Copy mewnbase_last_run.log to a timestamped rolling archive in app/session_logs/."""
    if not log_path or not os.path.isfile(log_path):
        return None
    try:
        os.makedirs(SESSION_LOGS_DIR, exist_ok=True)
        ts = time.strftime("%Y%m%d_%H%M%S")
        rc_label = "na" if exit_code is None else str(exit_code)
        dest = os.path.join(SESSION_LOGS_DIR, f"{ts}_rc{rc_label}.log")
        shutil.copy2(log_path, dest)
        _prune_dir(SESSION_LOGS_DIR, max_keep)
        return dest
    except OSError:
        return None


def _prune_dir(directory, max_keep):
    try:
        files = [
            os.path.join(directory, f)
            for f in os.listdir(directory)
            if f.endswith(".log") and os.path.isfile(os.path.join(directory, f))
        ]
        files.sort(key=lambda p: os.path.getmtime(p), reverse=True)
        for old in files[max_keep:]:
            try:
                os.remove(old)
            except OSError:
                pass
    except OSError:
        pass


def list_friend_logs():
    """List received friend logs sorted newest-first."""
    if not os.path.isdir(FRIEND_LOGS_DIR):
        return []
    items = []
    try:
        for fname in os.listdir(FRIEND_LOGS_DIR):
            if not fname.endswith(".log"):
                continue
            full = os.path.join(FRIEND_LOGS_DIR, fname)
            if not os.path.isfile(full):
                continue
            st = os.stat(full)
            items.append(
                {
                    "name": fname,
                    "size": st.st_size,
                    "mtime": time.strftime("%d.%m.%Y %H:%M:%S", time.localtime(st.st_mtime)),
                    "_ts": st.st_mtime,
                }
            )
    except OSError:
        return []
    items.sort(key=lambda x: x["_ts"], reverse=True)
    for it in items:
        it.pop("_ts", None)
    return items


def _read_tail_text(path, max_bytes):
    try:
        size = os.path.getsize(path)
        with open(path, "rb") as f:
            if size > max_bytes:
                f.seek(size - max_bytes)
                raw = f.read()
                return f"[... truncated {size - max_bytes} bytes ...]\n" + raw.decode("utf-8", errors="replace")
            return f.read().decode("utf-8", errors="replace")
    except OSError as exc:
        return f"[could not read {path}: {exc}]"


def collect_diagnostic_bundle(reason="manual", exit_code=None, launcher_logs=None):
    """Build a compact diagnostic bundle (metadata, settings, crashlog, game log tail, launcher logs)."""
    sender = get_sender_label()
    try:
        host = socket.gethostname()
    except OSError:
        host = "unknown"

    parts = [
        "=== MEWNBASE COOP DIAGNOSTIC BUNDLE ===",
        f"timestamp: {time.strftime('%Y-%m-%d %H:%M:%S')}",
        f"sender: {sender}",
        f"hostname: {host}",
        f"os: {platform.platform()}",
        f"launcher_version: {mewn_config.LAUNCHER_VERSION}",
        f"coop_version: {mewn_config.get_coop_patch_version()}",
        f"reason: {reason}",
        f"exit_code: {exit_code}",
        f"game_dir: {mewn_config.GAME_DIR}",
        "",
    ]

    for label, path in (
        ("settings.json", os.path.join(mewn_config.GAME_DIR, "settings.json")),
        ("launcher_settings.json", mewn_config.LAUNCHER_SETTINGS_PATH),
    ):
        if os.path.isfile(path):
            parts.append(f"=== {label} ===")
            parts.append(_read_tail_text(path, 8192).strip())
            parts.append("")

    # Latest crashlog if recent (6 hours) or on crash
    crashes = sorted(
        glob.glob(os.path.join(mewn_config.GAME_DIR, "crashlog*.txt")),
        key=lambda p: os.path.getmtime(p),
        reverse=True,
    )
    if crashes:
        newest = crashes[0]
        age_sec = time.time() - os.path.getmtime(newest)
        if age_sec <= 6 * 3600 or str(reason).lower() == "crash":
            parts.append(f"=== {os.path.basename(newest)} (age={int(age_sec)}s) ===")
            parts.append(_read_tail_text(newest, 65536).strip())
            parts.append("")

    game_log = os.path.join(mewn_config.GAME_DIR, "mewnbase_last_run.log")
    if os.path.isfile(game_log):
        parts.append("=== mewnbase_last_run.log (tail) ===")
        parts.append(_read_tail_text(game_log, GAME_LOG_TAIL_BYTES).strip())
        parts.append("")

    if launcher_logs:
        parts.append("=== launcher_logs (last 200) ===")
        for entry in list(launcher_logs)[-200:]:
            if isinstance(entry, dict):
                parts.append(f"[{entry.get('time', '')}] [{entry.get('tag', 'info')}] {entry.get('message', '')}")
            else:
                parts.append(str(entry))
        parts.append("")

    bundle = "\n".join(parts)
    encoded = bundle.encode("utf-8", errors="replace")
    if len(encoded) > MAX_BUNDLE_BYTES:
        encoded = encoded[-MAX_BUNDLE_BYTES:]
        bundle = "[... bundle capped at 1.2 MB ...]\n" + encoded.decode("utf-8", errors="replace")
    return bundle


def upload_log_to_host(host_ip, content, sender=None, reason="manual", timeout=5.0):
    """POST diagnostic bundle to host's FriendLogReceiverServer on port 7778."""
    host, port = _parse_host_port(host_ip, LOG_RECEIVER_PORT)
    if not host:
        return {"ok": False, "error": "Не указан IP хоста (например, из Radmin VPN)."}

    payload = {
        "sender": sender or get_sender_label(),
        "reason": str(reason or "manual"),
        "coop_version": mewn_config.get_coop_patch_version(),
        "content": str(content or ""),
    }
    raw = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    if len(raw) > MAX_UPLOAD_BYTES:
        return {"ok": False, "error": f"Размер лога превышает лимит ({len(raw)} байт)."}

    url = f"http://{host}:{port}/api/upload-log"
    req = urllib.request.Request(
        url,
        data=raw,
        method="POST",
        headers={
            "Content-Type": "application/json; charset=utf-8",
            "User-Agent": f"MewnBaseLauncher/{mewn_config.LAUNCHER_VERSION}",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            data = json.loads(resp.read().decode("utf-8", errors="replace"))
        if data.get("ok"):
            return {
                "ok": True,
                "filename": data.get("filename", ""),
                "bytes": data.get("bytes", len(raw)),
                "host": f"{host}:{port}",
            }
        return {"ok": False, "error": data.get("error") or "Хост отклонил лог."}
    except (urllib.error.URLError, TimeoutError, OSError, json.JSONDecodeError) as exc:
        return {"ok": False, "error": f"Нет связи с {host}:{port}: {exc}"}


class FriendLogReceiverServer:
    """Lightweight LAN/Radmin HTTP receiver saving friend logs into app/friend_logs/."""

    def __init__(self, port=LOG_RECEIVER_PORT, on_received=None, log_fn=None):
        self.port = int(port)
        self.on_received = on_received
        self.log_fn = log_fn
        self._server = None
        self._thread = None
        self._lock = threading.Lock()

    def _log(self, message, tag="info"):
        if self.log_fn:
            try:
                self.log_fn(message, tag)
            except Exception:
                pass

    def is_running(self):
        with self._lock:
            return self._server is not None and self._thread is not None and self._thread.is_alive()

    def start(self):
        with self._lock:
            if self._server is not None:
                return True
            receiver = self

            class Handler(BaseHTTPRequestHandler):
                def log_message(self, format, *args):  # noqa: A002
                    return

                def _send_json(self, payload, status=200):
                    body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
                    self.send_response(status)
                    self.send_header("Content-Type", "application/json; charset=utf-8")
                    self.send_header("Content-Length", str(len(body)))
                    self.end_headers()
                    self.wfile.write(body)

                def do_GET(self):
                    if self.path.split("?", 1)[0] == "/api/ping-logs":
                        self._send_json(
                            {
                                "ok": True,
                                "service": "mewnbase-log-receiver",
                                "coop_version": mewn_config.get_coop_patch_version(),
                            }
                        )
                        return
                    self._send_json({"ok": False, "error": "Not found"}, status=404)

                def do_POST(self):
                    if self.path.split("?", 1)[0] != "/api/upload-log":
                        self._send_json({"ok": False, "error": "Not found"}, status=404)
                        return
                    try:
                        length = int(self.headers.get("Content-Length", "0") or "0")
                    except ValueError:
                        length = -1
                    if length <= 0 or length > MAX_UPLOAD_BYTES:
                        self._send_json({"ok": False, "error": "Invalid content length"}, status=413)
                        return
                    raw = self.rfile.read(length)
                    try:
                        data = json.loads(raw.decode("utf-8", errors="replace"))
                    except json.JSONDecodeError:
                        self._send_json({"ok": False, "error": "Invalid JSON"}, status=400)
                        return
                    content = str(data.get("content") or "")
                    if not content:
                        self._send_json({"ok": False, "error": "Empty log content"}, status=400)
                        return

                    sender = _sanitize_token(data.get("sender"), fallback="friend")
                    reason = _sanitize_token(data.get("reason"), fallback="manual")
                    ts = time.strftime("%Y%m%d_%H%M%S")
                    os.makedirs(FRIEND_LOGS_DIR, exist_ok=True)
                    filename = f"{ts}_{sender}_{reason}.log"
                    dest = os.path.join(FRIEND_LOGS_DIR, filename)
                    content_bytes = content.encode("utf-8", errors="replace")
                    with open(dest, "wb") as f:
                        f.write(content_bytes)
                    _prune_dir(FRIEND_LOGS_DIR, MAX_FRIEND_LOGS)

                    remote_ip = self.client_address[0] if self.client_address else "?"
                    if receiver.on_received:
                        try:
                            receiver.on_received(filename, sender, reason, len(content_bytes), remote_ip)
                        except Exception:
                            pass
                    self._send_json({"ok": True, "filename": filename, "bytes": len(content_bytes)})

            try:
                srv = ThreadingHTTPServer(("0.0.0.0", self.port), Handler)
                srv.daemon_threads = True
            except OSError as exc:
                self._log(f"Не удалось открыть порт приёма логов {self.port}: {exc}", "warning")
                return False

            self._server = srv
            self._thread = threading.Thread(target=srv.serve_forever, name="FriendLogReceiver", daemon=True)
            self._thread.start()
            self._log(f"Приём логов от друзей активен (порт {self.port}).", "info")
            return True

    def stop(self):
        with self._lock:
            srv = self._server
            self._server = None
            self._thread = None
        if srv is not None:
            try:
                srv.shutdown()
                srv.server_close()
            except Exception:
                pass

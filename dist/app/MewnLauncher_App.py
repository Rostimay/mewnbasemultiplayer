"""MewnBase Launcher v5.0 — Local HTTP API + App Window (Edge/Chrome --app).

Zero third-party GUI dependencies (no pywebview required).
Runs a local loopback HTTP server, serves the redesigned Russian web UI from ./web,
manages clean JAR patching from vanilla backup, automatic ZIP world backups,
and Hardcore permadeath monitoring.
"""

import collections
import json
import mimetypes
import os
import subprocess
import sys
import threading
import time
import urllib.parse
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import mewn_config
from mewn_backup import (
    SaveAutoBackupWatcher,
    backup_all_worlds,
    backup_world,
    list_backups,
    list_worlds,
    restore_backup,
)
from mewn_config import APP_DIR, BACKUPS_DIR, DIFFICULTY_KEYS, ROOT_DIR
from mewn_sync import (
    apply_update_from_github,
    launch_exe_swap_and_restart,
)
from mewn_launcher_core import (
    DEATH_KEYWORDS,
    apply_borderless_window,
    extract_active_world_from_log,
    force_kill_game_process,
    get_detailed_status,
    is_death_log_line,
    is_game_running,
    launch_managed_process,
    load_launcher_settings,
    patch_jar,
    prepare_borderless_settings,
    restore_vanilla_state,
    save_launcher_settings,
    sync_external_data,
    wipe_latest_save_after_death,
    write_config,
)
from mewn_logs import (
    FRIEND_LOGS_DIR,
    LOG_RECEIVER_PORT,
    SESSION_LOGS_DIR,
    FriendLogReceiverServer,
    collect_diagnostic_bundle,
    detect_saved_host_ip,
    list_friend_logs,
    save_local_session_log,
    upload_log_to_host,
)


VERSION = mewn_config.LAUNCHER_VERSION
WEB_DIR = os.path.join(APP_DIR, "web")
HEARTBEAT_TIMEOUT_SEC = 120
STARTUP_GRACE_SEC = 35


class LauncherController:
    def __init__(self):
        self._lock = threading.Lock()
        self._logs = collections.deque(maxlen=1000)
        self._next_log_id = 1
        self.is_launching = False
        self.active_mode = None
        self.active_difficulty = None
        self.game_process = None
        self.backup_watcher = None
        self.last_heartbeat = time.monotonic()
        self.started_at = time.monotonic()
        self.shutdown_event = threading.Event()
        self.settings = load_launcher_settings()
        self.sync_update_state = {
            "running": False,
            "stage": "idle",
            "message": "",
            "current": 0,
            "total": 0,
            "updated_count": 0,
            "restart_required": False,
            "reload_ui": False,
            "error": "",
            "seq": 0,
        }

        saved_dir = self.settings.get("game_dir")
        if saved_dir and mewn_config.is_valid_game_dir(saved_dir):
            mewn_config.apply_game_dir(saved_dir)

        self.log(f"MewnBase Launcher v{VERSION} готов к работе.", "success")
        status = get_detailed_status()
        if status["steam_cloud_detected"]:
            self.log(
                "ВНИМАНИЕ: Обнаружены файлы Steam Cloud (steam_autocloud.vdf). "
                "Автобэкап миров в ZIP рекомендуется держать включённым!",
                "warning",
            )
        empty_worlds = [w["name"] for w in list_worlds(mewn_config.SAVES_DIR) if w["is_empty_warning"]]
        if empty_worlds:
            self.log(
                f"Обнаружены пустые папки миров (нет файлов сохранения): {', '.join(empty_worlds)}.",
                "warning",
            )

        self.log_receiver = FriendLogReceiverServer(
            port=LOG_RECEIVER_PORT,
            on_received=self._on_friend_log_received,
            log_fn=self.log,
        )
        if self.settings.get("receive_friend_logs", True):
            self.log_receiver.start()

    def _on_friend_log_received(self, filename, sender, reason, size, remote_ip):
        self.log(
            f"Получен лог от друга {sender} ({remote_ip}, {reason}, {size / 1024.0:.1f} КБ) → app/friend_logs/{filename}",
            "success",
        )

    def send_logs_to_host(self, host_ip=None, reason="manual", exit_code=None):
        target = str(host_ip or self.settings.get("log_host_ip") or detect_saved_host_ip() or "").strip()
        if not target:
            msg = "Не указан IP хоста для отправки логов (введите IP из Radmin VPN)."
            self.log(msg, "warning")
            return {"ok": False, "error": msg}
        with self._lock:
            logs_snapshot = list(self._logs)
        bundle = collect_diagnostic_bundle(
            reason=reason,
            exit_code=exit_code,
            launcher_logs=logs_snapshot,
        )
        res = upload_log_to_host(target, bundle, reason=reason, timeout=6.0)
        if res.get("ok"):
            self.log(
                f"Логи отправлены хосту {res.get('host', target)} ({res.get('bytes', 0) / 1024.0:.1f} КБ → {res.get('filename', '')}).",
                "success",
            )
        else:
            self.log(f"Не удалось отправить логи хосту {target}: {res.get('error', 'ошибка')}", "warning")
        return res

    def log(self, message, tag="info"):
        ts = time.strftime("%H:%M:%S")
        with self._lock:
            entry = {
                "id": self._next_log_id,
                "time": ts,
                "tag": tag,
                "message": str(message),
            }
            self._next_log_id += 1
            self._logs.append(entry)

    def clear_logs(self):
        with self._lock:
            self._logs.clear()
        self.log("Логи очищены.", "info")

    def touch_heartbeat(self):
        self.last_heartbeat = time.monotonic()

    def is_game_active(self):
        with self._lock:
            proc = self.game_process
            launching = self.is_launching
        if launching:
            return True
        if proc is not None and proc.poll() is None:
            return True
        return False

    def get_state(self, since=0):
        status = get_detailed_status()
        managed_running = self.is_game_active()
        status["game_running"] = bool(status["game_running"] or managed_running)
        worlds = list_worlds(mewn_config.SAVES_DIR)
        backups = list_backups(BACKUPS_DIR)
        with self._lock:
            new_logs = [entry for entry in self._logs if entry["id"] > since]
            last_id = self._next_log_id - 1
            is_launching = self.is_launching
            active_mode = self.active_mode
            active_difficulty = self.active_difficulty
            settings = dict(self.settings)

        return {
            "version": VERSION,
            "status": status,
            "settings": settings,
            "is_launching": is_launching,
            "managed_running": managed_running,
            "active_mode": active_mode,
            "active_difficulty": active_difficulty,
            "worlds_count": len(worlds),
            "empty_worlds_count": sum(1 for w in worlds if w["is_empty_warning"]),
            "backups_count": len(backups),
            "backups_dir": BACKUPS_DIR,
            "game_dir": mewn_config.GAME_DIR,
            "github_repo": mewn_config.GITHUB_UPDATE_REPO,
            "sync_update": dict(self.sync_update_state),
            "friend_logs_count": len(list_friend_logs()),
            "log_receiver_active": bool(self.log_receiver and self.log_receiver.is_running()),
            "log_receiver_port": LOG_RECEIVER_PORT,
            "detected_host_ip": detect_saved_host_ip(),
            "logs": new_logs,
            "last_log_id": last_id,
        }

    def get_worlds_payload(self):
        return {
            "worlds": list_worlds(mewn_config.SAVES_DIR),
            "backups": list_backups(BACKUPS_DIR),
            "backups_dir": BACKUPS_DIR,
            "saves_dir": mewn_config.SAVES_DIR,
            "steam_cloud_detected": get_detailed_status()["steam_cloud_detected"],
        }

    def run_sync_update(self):
        with self._lock:
            if self.sync_update_state.get("running"):
                return {"ok": False, "error": "Обновление уже выполняется."}
            next_seq = int(self.sync_update_state.get("seq", 0)) + 1
            self.sync_update_state = {
                "running": True,
                "stage": "checking",
                "message": "Проверяю GitHub…",
                "current": 0,
                "total": 0,
                "updated_count": 0,
                "restart_required": False,
                "reload_ui": False,
                "error": "",
                "seq": next_seq,
            }

        def _progress(stage, message, current=0, total=0):
            with self._lock:
                self.sync_update_state["stage"] = stage
                self.sync_update_state["message"] = message
                self.sync_update_state["current"] = int(current or 0)
                self.sync_update_state["total"] = int(total or 0)

        def _worker():
            try:
                res = apply_update_from_github(
                    target_root=ROOT_DIR,
                    log_fn=self.log,
                    progress_cb=_progress,
                )
                with self._lock:
                    if res.get("ok"):
                        done_msg = (
                            f"Готово! Обновлено файлов: {res.get('updated_count', 0)}. Перезапуск…"
                            if res.get("restart_required")
                            else (
                                f"Готово! Обновлено файлов: {res.get('updated_count', 0)}."
                                if res.get("updated_count", 0) > 0
                                else "Уже последняя версия."
                            )
                        )
                        self.sync_update_state.update(
                            {
                                "running": False,
                                "stage": "done",
                                "message": done_msg,
                                "updated_count": int(res.get("updated_count", 0)),
                                "restart_required": bool(res.get("restart_required", False)),
                                "reload_ui": bool(res.get("reload_ui", False)),
                                "error": "",
                            }
                        )
                    else:
                        err_msg = str(res.get("error") or "Не удалось обновиться.")
                        self.sync_update_state.update(
                            {
                                "running": False,
                                "stage": "error",
                                "message": err_msg,
                                "error": err_msg,
                            }
                        )
                if res.get("ok") and res.get("restart_required") and res.get("exe_path") and res.get("exe_new_path"):
                    time.sleep(1.5)
                    launch_exe_swap_and_restart(res["exe_path"], res["exe_new_path"], os.getpid())
                    self.shutdown_event.set()
                    time.sleep(0.4)
                    os._exit(0)
            except Exception as exc:
                err_msg = f"Ошибка обновления: {exc}"
                self.log(err_msg, "error")
                with self._lock:
                    self.sync_update_state.update(
                        {
                            "running": False,
                            "stage": "error",
                            "message": err_msg,
                            "error": err_msg,
                        }
                    )

        threading.Thread(target=_worker, name="SyncUpdateWorker", daemon=True).start()
        return {"ok": True, "started": True}

    def set_game_dir(self, new_path):
        clean = str(new_path or "").strip().strip('"')
        if not mewn_config.is_valid_game_dir(clean):
            msg = "В этой папке не найден game/desktop-1.0.jar."
            self.log(msg, "error")
            return {"ok": False, "error": msg}
        applied = mewn_config.apply_game_dir(clean)
        self.update_settings({"game_dir": applied})
        self.log(f"Путь к игре обновлён: {applied}", "success")
        return {"ok": True, "game_dir": applied}

    def update_settings(self, patch):
        with self._lock:
            prev_recv = bool(self.settings.get("receive_friend_logs", True))
            merged = dict(self.settings)
            if isinstance(patch, dict):
                merged.update(patch)
            saved = save_launcher_settings(merged)
            self.settings = saved
            new_recv = bool(saved.get("receive_friend_logs", True))
        if new_recv != prev_recv and self.log_receiver is not None:
            if new_recv:
                self.log_receiver.start()
            else:
                self.log_receiver.stop()
                self.log("Приём логов от друзей отключён.", "info")
        return dict(saved)

    def create_backup(self, world_name=None):
        max_backups = int(self.settings.get("max_backups_per_world", 20))
        if world_name:
            path = backup_world(
                world_name,
                reason="manual",
                saves_dir=mewn_config.SAVES_DIR,
                backups_dir=BACKUPS_DIR,
                max_backups=max_backups,
                log_fn=self.log,
            )
            return {"ok": bool(path), "created": [path] if path else []}
        created = backup_all_worlds(
            reason="manual",
            only_changed=False,
            saves_dir=mewn_config.SAVES_DIR,
            backups_dir=BACKUPS_DIR,
            max_backups=max_backups,
            log_fn=self.log,
        )
        if not created:
            self.log("Нет непустых миров для создания ZIP-бэкапа.", "warning")
        return {"ok": bool(created), "created": created}

    def restore_world_backup(self, rel_path):
        if is_game_running():
            msg = "Сначала закройте MewnBase перед восстановлением мира из бэкапа."
            self.log(msg, "error")
            return {"ok": False, "error": msg}
        try:
            return restore_backup(
                rel_path,
                saves_dir=mewn_config.SAVES_DIR,
                backups_dir=BACKUPS_DIR,
                log_fn=self.log,
            )
        except Exception as exc:
            self.log(f"Ошибка восстановления: {exc}", "error")
            return {"ok": False, "error": str(exc)}

    def restore_vanilla(self):
        if self.is_game_active() or is_game_running():
            msg = "Сначала закройте MewnBase перед восстановлением ваниллы."
            self.log(msg, "error")
            return {"ok": False, "error": msg}
        ok = restore_vanilla_state(self.log)
        return {"ok": ok}

    def launch(self, mode="modded", difficulty=None, hardcore=None, use_agent=None):
        with self._lock:
            if self.is_launching or (self.game_process is not None and self.game_process.poll() is None):
                return {"ok": False, "error": "Игра уже запускается или запущена."}
            if is_game_running():
                return {"ok": False, "error": "Обнаружен уже запущенный процесс MewnBase."}

            diff = difficulty if difficulty in DIFFICULTY_KEYS else self.settings.get("difficulty", "easy")
            hc = bool(self.settings.get("hardcore", False) if hardcore is None else hardcore)
            agent = bool(self.settings.get("use_agent", False) if use_agent is None else use_agent)
            auto_backup = bool(self.settings.get("auto_backup", True))
            interval_min = int(self.settings.get("backup_interval_min", 5))
            max_backups = int(self.settings.get("max_backups_per_world", 20))
            if mode == "vanilla":
                mode_clean = "vanilla"
            elif mode == "coop":
                mode_clean = "coop"
            else:
                mode_clean = "modded"

            if mode_clean == "coop":
                agent = False

            self.settings = save_launcher_settings(
                {
                    **self.settings,
                    "difficulty": diff,
                    "hardcore": hc,
                    "use_agent": agent,
                }
            )
            self.is_launching = True
            self.active_mode = mode_clean
            self.active_difficulty = "easy" if mode_clean == "vanilla" else diff

        def _worker():
            log_file = None
            watcher = None
            proc = None
            try:
                self.log("─" * 44, "info")
                if mode_clean == "vanilla":
                    self.log(f"Запуск ВАНИЛЛЫ (без патча){' | ХАРДКОР' if hc else ''}", "info")
                elif mode_clean == "coop":
                    self.log(
                        f"Запуск COOP (MewnBaseMP TCP 7777) — сложность: {diff.upper()}{' | ХАРДКОР' if hc else ''}",
                        "info",
                    )
                else:
                    self.log(
                        f"Запуск MewnBase — сложность: {diff.upper()}{' | ХАРДКОР' if hc else ''}",
                        "info",
                    )

                if auto_backup:
                    self.log("Выполняю бэкап миров перед запуском...", "info")
                    created = backup_all_worlds(
                        reason="pre_launch",
                        only_changed=False,
                        saves_dir=mewn_config.SAVES_DIR,
                        backups_dir=BACKUPS_DIR,
                        max_backups=max_backups,
                        log_fn=self.log,
                    )
                    if not created:
                        self.log("Непустых миров для бэкапа не найдено — продолжаю запуск.", "info")

                if mode_clean == "vanilla":
                    if not restore_vanilla_state(self.log):
                        return
                    write_config("easy", hc)
                elif mode_clean == "coop":
                    if not patch_jar(diff, self.log, include_coop=True, apply_tech_tree=(diff != "easy")):
                        return
                    sync_external_data(diff, self.log)
                    write_config(diff, hc)
                else:
                    if not patch_jar(diff, self.log, include_coop=False, apply_tech_tree=True):
                        return
                    sync_external_data(diff, self.log)
                    write_config(diff, hc)

                if self.settings.get("borderless_fullscreen", True):
                    prepare_borderless_settings(self.log)

                log_path = os.path.join(mewn_config.GAME_DIR, "mewnbase_last_run.log")
                log_file = open(log_path, "wb")
                proc = launch_managed_process(use_agent=agent, log_fn=self.log)
                with self._lock:
                    self.game_process = proc

                if self.settings.get("borderless_fullscreen", True):
                    threading.Thread(
                        target=apply_borderless_window,
                        args=(proc.pid, self.log),
                        name="BorderlessWindowFix",
                        daemon=True,
                    ).start()

                if auto_backup:
                    watcher = SaveAutoBackupWatcher(
                        interval_minutes=interval_min,
                        max_backups=max_backups,
                        log_fn=self.log,
                        saves_dir=mewn_config.SAVES_DIR,
                        backups_dir=BACKUPS_DIR,
                    )
                    watcher.start()
                    with self._lock:
                        self.backup_watcher = watcher

                self.log("Игра запущена!", "success")
                if hc:
                    self.log("ХАРДКОР АКТИВЕН — слежу за логом смерти.", "warning")

                death_triggered = False
                active_world = None
                while True:
                    raw_line = proc.stdout.readline()
                    if not raw_line:
                        break
                    try:
                        log_file.write(raw_line)
                        log_file.flush()
                    except OSError:
                        pass
                    line_str = raw_line.decode("utf-8", errors="ignore").strip()
                    if not line_str:
                        continue
                    self.log(f"[Игра] {line_str}", "game")

                    detected_world = extract_active_world_from_log(line_str)
                    if detected_world and detected_world != active_world:
                        active_world = detected_world
                        self.log(f"Активный мир: {active_world}", "info")

                    if hc and not death_triggered and is_death_log_line(line_str):
                        death_triggered = True
                        self.log(f"СМЕРТЬ ОБНАРУЖЕНА: {line_str}", "death")
                        if watcher is not None:
                            watcher.stop(do_final_backup=False)
                            watcher = None
                        force_kill_game_process(proc, self.log)
                        wipe_latest_save_after_death(self.log, world_name=active_world)
                        break

                rc = proc.wait()
                self.log(f"Процесс игры завершён (код {rc}).", "info")
                if log_file is not None:
                    try:
                        log_file.close()
                    except OSError:
                        pass
                    log_file = None
                saved_sess = save_local_session_log(log_path, exit_code=rc)
                if saved_sess:
                    self.log(f"Лог сессии сохранён: app/session_logs/{os.path.basename(saved_sess)}", "info")
                if self.settings.get("auto_send_logs", True):
                    target_ip = str(self.settings.get("log_host_ip") or detect_saved_host_ip() or "").strip()
                    low_ip = target_ip.split(":", 1)[0].strip().lower()
                    if target_ip and low_ip not in ("127.0.0.1", "localhost", "0.0.0.0"):
                        send_reason = "crash" if rc != 0 else "exit"
                        threading.Thread(
                            target=self.send_logs_to_host,
                            kwargs={"host_ip": target_ip, "reason": send_reason, "exit_code": rc},
                            name="AutoSendLogs",
                            daemon=True,
                        ).start()
            except Exception as exc:
                self.log(f"Ошибка запуска игры: {exc}", "error")
            finally:
                if watcher is not None:
                    watcher.stop(do_final_backup=not death_triggered)
                if log_file is not None:
                    try:
                        log_file.close()
                    except OSError:
                        pass
                with self._lock:
                    self.game_process = None
                    self.backup_watcher = None
                    self.is_launching = False
                    self.active_mode = None
                    self.active_difficulty = None

        threading.Thread(target=_worker, name="MewnBaseRunner", daemon=True).start()
        return {"ok": True}

    def open_folder(self, target):
        mapping = {
            "backups": BACKUPS_DIR,
            "saves": mewn_config.SAVES_DIR,
            "game": mewn_config.GAME_DIR,
            "friend_logs": FRIEND_LOGS_DIR,
            "session_logs": SESSION_LOGS_DIR,
        }
        path = mapping.get(target)
        if not path:
            return {"ok": False, "error": "Неизвестная папка."}
        os.makedirs(path, exist_ok=True)
        try:
            if os.name == "nt":
                os.startfile(path)  # noqa: S606
            else:
                subprocess.Popen(["xdg-open", path])
            return {"ok": True, "path": path}
        except Exception as exc:
            self.log(f"Не удалось открыть папку {path}: {exc}", "error")
            return {"ok": False, "error": str(exc)}


def make_handler(controller):
    class LauncherHandler(BaseHTTPRequestHandler):
        def log_message(self, format, *args):  # noqa: A002
            return

        def _send_json(self, payload, status=200):
            body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Cache-Control", "no-store")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def _read_json(self):
            length = int(self.headers.get("Content-Length", "0") or "0")
            if length <= 0:
                return {}
            raw = self.rfile.read(length)
            try:
                return json.loads(raw.decode("utf-8"))
            except (UnicodeDecodeError, json.JSONDecodeError):
                return {}

        def _serve_static(self, req_path):
            rel = "index.html" if req_path in ("/", "") else req_path.lstrip("/")
            web_root = os.path.realpath(WEB_DIR)
            candidate = os.path.realpath(os.path.join(web_root, rel.replace("/", os.sep)))
            if os.path.commonpath([web_root, candidate]) != web_root or not os.path.isfile(candidate):
                self.send_error(404, "Not found")
                return
            mime, _ = mimetypes.guess_type(candidate)
            if not mime:
                mime = "application/octet-stream"
            if mime.startswith("text/") or mime in ("application/javascript", "application/json"):
                mime += "; charset=utf-8"
            with open(candidate, "rb") as f:
                data = f.read()
            self.send_response(200)
            self.send_header("Content-Type", mime)
            self.send_header("Cache-Control", "no-store")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def do_GET(self):
            parsed = urllib.parse.urlparse(self.path)
            path = parsed.path
            if path == "/api/state":
                qs = urllib.parse.parse_qs(parsed.query)
                try:
                    since = int((qs.get("since") or ["0"])[0])
                except ValueError:
                    since = 0
                controller.touch_heartbeat()
                self._send_json(controller.get_state(since=since))
                return
            if path == "/api/worlds":
                controller.touch_heartbeat()
                self._send_json(controller.get_worlds_payload())
                return
            self._serve_static(path)

        def do_POST(self):
            parsed = urllib.parse.urlparse(self.path)
            path = parsed.path
            data = self._read_json()

            if path == "/api/heartbeat":
                controller.touch_heartbeat()
                self._send_json({"ok": True})
                return
            if path == "/api/shutdown":
                if not controller.is_game_active():
                    controller.shutdown_event.set()
                self._send_json({"ok": True})
                return
            if path == "/api/settings":
                saved = controller.update_settings(data)
                self._send_json({"ok": True, "settings": saved})
                return
            if path == "/api/launch":
                res = controller.launch(
                    mode=data.get("mode", "modded"),
                    difficulty=data.get("difficulty"),
                    hardcore=data.get("hardcore"),
                    use_agent=data.get("use_agent"),
                )
                self._send_json(res, status=200 if res.get("ok") else 409)
                return
            if path == "/api/backup":
                res = controller.create_backup(world_name=data.get("world"))
                self._send_json(res)
                return
            if path == "/api/restore":
                res = controller.restore_world_backup(data.get("rel_path", ""))
                self._send_json(res, status=200 if res.get("ok") else 400)
                return
            if path == "/api/restore-vanilla":
                res = controller.restore_vanilla()
                self._send_json(res, status=200 if res.get("ok") else 409)
                return
            if path == "/api/open-folder":
                res = controller.open_folder(data.get("target", "backups"))
                self._send_json(res, status=200 if res.get("ok") else 400)
                return
            if path == "/api/clear-logs":
                controller.clear_logs()
                self._send_json({"ok": True})
                return
            if path == "/api/sync/update":
                res = controller.run_sync_update()
                self._send_json(res, status=200 if res.get("ok") else 400)
                return
            if path == "/api/game-dir":
                res = controller.set_game_dir(data.get("path", ""))
                self._send_json(res, status=200 if res.get("ok") else 400)
                return
            if path == "/api/logs/send":
                res = controller.send_logs_to_host(host_ip=data.get("host_ip"), reason="manual")
                self._send_json(res, status=200 if res.get("ok") else 400)
                return
            self.send_error(404, "Not found")

    return LauncherHandler


def create_server(controller=None, host="127.0.0.1", port=0):
    ctrl = controller or LauncherController()
    server = ThreadingHTTPServer((host, port), make_handler(ctrl))
    return server, ctrl


def _find_app_browser():
    candidates = [
        r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
    ]
    for path in candidates:
        if os.path.exists(path):
            return path
    return None


def _open_ui_window(url):
    browser = _find_app_browser()
    if browser:
        profile_dir = os.path.join(
            os.environ.get("LOCALAPPDATA", ROOT_DIR),
            "MewnBaseLauncher",
            "AppProfile",
        )
        os.makedirs(profile_dir, exist_ok=True)
        flags = 0
        if os.name == "nt":
            flags = subprocess.DETACHED_PROCESS | subprocess.CREATE_NEW_PROCESS_GROUP
        try:
            subprocess.Popen(
                [
                    browser,
                    f"--app={url}",
                    "--window-size=1080,760",
                    f"--user-data-dir={profile_dir}",
                    "--disable-extensions",
                    "--disable-background-timer-throttling",
                ],
                creationflags=flags,
            )
            return
        except Exception:
            pass
    webbrowser.open(url)


def main():
    no_browser = "--no-browser" in sys.argv
    server, controller = create_server(port=0)
    port = server.server_address[1]
    url = f"http://127.0.0.1:{port}/"

    server_thread = threading.Thread(target=server.serve_forever, daemon=True)
    server_thread.start()

    if not no_browser:
        _open_ui_window(url)
    else:
        print(f"MewnBase Launcher v{VERSION} listening on {url}", flush=True)

    try:
        while not controller.shutdown_event.is_set():
            time.sleep(1.0)
            if no_browser:
                continue
            now = time.monotonic()
            if (now - controller.started_at) < STARTUP_GRACE_SEC:
                continue
            if (now - controller.last_heartbeat) > HEARTBEAT_TIMEOUT_SEC:
                if not controller.is_game_active():
                    break
    except KeyboardInterrupt:
        pass
    finally:
        if getattr(controller, "log_receiver", None) is not None:
            controller.log_receiver.stop()
        server.shutdown()
        server.server_close()


if __name__ == "__main__":
    main()

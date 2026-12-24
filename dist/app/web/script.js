const DIFFICULTIES = [
    {
        id: "easy",
        label: "Easy",
        color: "var(--diff-easy)",
        desc: "Оригинальный баланс.",
        tech: "×1",
        craft: "×1",
        extra: "Норма",
    },
    {
        id: "medium",
        label: "Medium",
        color: "var(--diff-medium)",
        desc: "Чуть сложнее старт.",
        tech: "×2",
        craft: "×1.5",
        extra: "ХП −25%",
    },
    {
        id: "hard",
        label: "Hard",
        color: "var(--diff-hard)",
        desc: "Строже ресурсы и износ.",
        tech: "×3",
        craft: "×2",
        extra: "Инстр. ×0.5",
    },
    {
        id: "nightmare",
        label: "Nightmare",
        color: "var(--diff-nightmare)",
        desc: "Жёсткое выживание.",
        tech: "×4",
        craft: "×2.5",
        extra: "Высокий риск",
    },
    {
        id: "hell",
        label: "Hell",
        color: "var(--diff-hell)",
        desc: "Максимум сложности.",
        tech: "×5",
        craft: "×3",
        extra: "Экстрим",
    },
];

const REASON_LABELS = {
    manual: "вручную",
    pre_launch: "до запуска",
    autosave: "автосейв",
    post_exit: "после выхода",
    pre_restore: "до отката",
    auto: "авто",
};

let lastLogId = 0;
let currentSettings = {
    difficulty: "easy",
    hardcore: false,
    auto_backup: true,
    backup_interval_min: 5,
    max_backups_per_world: 20,
    use_agent: false,
    vehicle_push_enabled: true,
};
let cachedWorlds = [];
let cachedBackups = [];
let settingsInitialized = false;
let isGameBusy = false;
let coopPatchAvailable = false;
let lastHandledUpdateSeq = 0;

function $(id) {
    return document.getElementById(id);
}

function escapeHtml(text) {
    return String(text ?? "")
        .replace(/&/g, "&amp;")
        .replace(/</g, "&lt;")
        .replace(/>/g, "&gt;")
        .replace(/"/g, "&quot;");
}

function formatBytes(bytes) {
    const n = Number(bytes || 0);
    if (n < 1024) return `${n} Б`;
    if (n < 1024 * 1024) return `${(n / 1024).toFixed(1)} КБ`;
    return `${(n / (1024 * 1024)).toFixed(2)} МБ`;
}

function showToast(message, type = "info") {
    const box = $("toast-container");
    const el = document.createElement("div");
    el.className = `toast ${type}`;
    el.textContent = message;
    box.appendChild(el);
    setTimeout(() => el.remove(), 3200);
}

async function apiGet(url) {
    const res = await fetch(url, { cache: "no-store" });
    return res.json();
}

async function apiPost(url, body = {}) {
    const res = await fetch(url, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(body),
    });
    return { ok: res.ok, status: res.status, data: await res.json().catch(() => ({})) };
}

function updateTabGlider(activeBtn) {
    const glider = $("tab-glider");
    const pill = $("tabs-pill");
    const target = activeBtn || pill?.querySelector(".tab-btn.active");
    if (!glider || !target) return;
    glider.style.left = `${target.offsetLeft}px`;
    glider.style.width = `${target.offsetWidth}px`;
}

function switchTab(tabId) {
    let activeBtn = null;
    document.querySelectorAll(".tab-btn").forEach((btn) => {
        const active = btn.dataset.tab === tabId;
        btn.classList.toggle("active", active);
        btn.setAttribute("aria-selected", active ? "true" : "false");
        if (active) activeBtn = btn;
    });
    document.querySelectorAll(".tab-panel").forEach((panel) => {
        panel.classList.toggle("active", panel.id === `tab-${tabId}`);
    });
    updateTabGlider(activeBtn);
    if (tabId === "saves") {
        loadWorldsAndBackups();
    }
}

function attachSpecularTracking(el) {
    if (!el || el.dataset.specularBound === "1") return;
    el.dataset.specularBound = "1";
    el.addEventListener("pointermove", (e) => {
        const rect = el.getBoundingClientRect();
        if (!rect.width || !rect.height) return;
        const x = ((e.clientX - rect.left) / rect.width) * 100;
        const y = ((e.clientY - rect.top) / rect.height) * 100;
        el.style.setProperty("--mx", `${x.toFixed(1)}%`);
        el.style.setProperty("--my", `${y.toFixed(1)}%`);
    });
}

function bindAllSpecular() {
    document.querySelectorAll(".glass-track").forEach(attachSpecularTracking);
}

function renderDifficultyGrid() {
    const grid = $("difficulty-grid");
    grid.innerHTML = DIFFICULTIES.map(
        (d) => `
        <button type="button" class="diff-card glass-track ${d.id === currentSettings.difficulty ? "active" : ""}"
                data-diff="${d.id}" style="--diff-color: ${d.color}">
            <div class="diff-title">${d.label}</div>
            <div class="diff-desc">${d.desc}</div>
            <div class="diff-stats">
                <div class="stat-row"><span>Наука</span><span>${d.tech}</span></div>
                <div class="stat-row"><span>Крафт</span><span>${d.craft}</span></div>
                <div class="stat-row"><span>Баланс</span><span>${d.extra}</span></div>
            </div>
        </button>`
    ).join("");

    grid.querySelectorAll(".diff-card").forEach((card) => {
        attachSpecularTracking(card);
        card.addEventListener("click", () => {
            const diff = card.dataset.diff;
            currentSettings.difficulty = diff;
            renderDifficultyGrid();
            saveSettings({ difficulty: diff, use_agent: false });
        });
    });
}

function syncSettingsUI() {
    renderDifficultyGrid();
    $("toggle-hardcore").checked = Boolean(currentSettings.hardcore);
    $("toggle-autobackup").checked = Boolean(currentSettings.auto_backup);
    const borderlessToggle = $("toggle-borderless");
    if (borderlessToggle) {
        borderlessToggle.checked = currentSettings.borderless_fullscreen !== false;
    }
    const vpushToggle = $("toggle-vehicle-push");
    const vpushToggle2 = $("toggle-vehicle-push-2");
    const vpushVal = Boolean(currentSettings.vehicle_push_enabled);
    if (vpushToggle) {
        vpushToggle.checked = vpushVal;
    }
    if (vpushToggle2) {
        vpushToggle2.checked = vpushVal;
    }
    const autoSendToggle = $("toggle-auto-send-logs");
    if (autoSendToggle) {
        autoSendToggle.checked = currentSettings.auto_send_logs !== false;
    }
    const recvLogsToggle = $("toggle-receive-friend-logs");
    if (recvLogsToggle) {
        recvLogsToggle.checked = currentSettings.receive_friend_logs !== false;
    }
    const logHostInput = $("input-log-host-ip");
    if (logHostInput && document.activeElement !== logHostInput && currentSettings.log_host_ip) {
        logHostInput.value = currentSettings.log_host_ip;
    }
    $("select-interval").value = String(currentSettings.backup_interval_min || 5);
    $("select-max-backups").value = String(currentSettings.max_backups_per_world || 20);
    $("autobackup-hint").textContent = currentSettings.auto_backup
        ? `Каждые ${currentSettings.backup_interval_min} мин и после выхода`
        : "Выключено";
    const diffLabel = DIFFICULTIES.find((d) => d.id === currentSettings.difficulty)?.label || currentSettings.difficulty;
    const coopBtnText = $("btn-launch-coop-text");
    if (coopBtnText) {
        coopBtnText.textContent = `Запустить COOP · ${diffLabel}`;
    }
}

async function saveSettings(patch) {
    const { data } = await apiPost("/api/settings", { ...patch, use_agent: false });
    if (data && data.settings) {
        currentSettings = data.settings;
        syncSettingsUI();
    }
}

function setStatus(mode, text, title = "") {
    const pill = $("pill-state");
    pill.className = `status-pill ${mode}`;
    pill.title = title;
    $("pill-state-text").textContent = text;
}

function appendLogs(entries) {
    if (!entries || entries.length === 0) return;
    const container = $("log-container");
    const autoScroll = $("toggle-autoscroll").checked;

    for (const entry of entries) {
        lastLogId = Math.max(lastLogId, entry.id);
        const div = document.createElement("div");
        div.className = `log-line log-${entry.tag || "info"}`;
        div.innerHTML = `<span class="log-time">[${escapeHtml(entry.time)}]</span>${escapeHtml(entry.message)}`;
        container.appendChild(div);
    }

    while (container.childNodes.length > 800) {
        container.removeChild(container.firstChild);
    }
    if (autoScroll) {
        container.scrollTop = container.scrollHeight;
    }
}

async function pollState() {
    try {
        const state = await apiGet(`/api/state?since=${lastLogId}`);
        const st = state.status || {};

        isGameBusy = Boolean(state.is_launching || st.game_running);
        if (!st.game_jar || !st.java_ok) {
            const missing = [];
            if (!st.game_jar) missing.push("не найден desktop-1.0.jar");
            if (!st.java_ok) missing.push("не найдена Java");
            setStatus("err", "Ошибка", missing.join(", "));
        } else if (state.is_launching && !state.managed_running) {
            setStatus("running", "Запуск…");
        } else if (st.game_running) {
            if (state.active_mode === "coop") {
                setStatus("running", `В игре · COOP (${state.active_difficulty || "easy"})`);
            } else {
                setStatus("running", state.active_difficulty ? `В игре · ${state.active_difficulty}` : "В игре");
            }
        } else {
            setStatus("ok", "Готов");
        }

        const coopInfo = st.coop_patch || {};
        coopPatchAvailable = Boolean(coopInfo.available);
        const coopBadge = $("coop-patch-badge");
        if (coopBadge) {
            coopBadge.textContent = coopPatchAvailable
                ? `${coopInfo.version || "v1.0.4"} · Готов`
                : "Патч не найден";
            coopBadge.className = `soon-badge ${coopPatchAvailable ? "ready" : "missing"}`;
        }

        $("btn-launch").disabled = isGameBusy;
        $("btn-launch-vanilla").disabled = isGameBusy;
        $("btn-restore-vanilla").disabled = isGameBusy;
        $("btn-launch-coop").disabled = isGameBusy || !coopPatchAvailable;
        $("btn-launch-coop-vanilla").disabled = isGameBusy || !coopPatchAvailable;
        const newBadge = String(state.backups_count ?? 0);
        if ($("badge-backups").textContent !== newBadge) {
            $("badge-backups").textContent = newBadge;
            requestAnimationFrame(() => updateTabGlider());
        }

        const banner = $("cloud-alert");
        const emptyCount = Number(state.empty_worlds_count || 0);
        if (st.steam_cloud_detected || emptyCount > 0) {
            banner.classList.remove("hidden");
            const parts = [];
            if (st.steam_cloud_detected) {
                parts.push("Активен Steam Cloud — он может перезаписать миры.");
            }
            if (emptyCount > 0) {
                parts.push(`Пустых папок миров: ${emptyCount}.`);
            }
            $("cloud-alert-text").textContent = parts.join(" ");
        } else {
            banner.classList.add("hidden");
        }

        if (!settingsInitialized && state.settings) {
            currentSettings = state.settings;
            settingsInitialized = true;
            syncSettingsUI();
        }

        const dirInput = $("input-game-dir");
        if (dirInput && document.activeElement !== dirInput && state.game_dir) {
            dirInput.value = state.game_dir;
        }

        const logHostInput = $("input-log-host-ip");
        if (logHostInput && document.activeElement !== logHostInput && !logHostInput.value) {
            const fallbackIp = (state.settings && state.settings.log_host_ip) || state.detected_host_ip || "";
            if (fallbackIp) logHostInput.value = fallbackIp;
        }

        const friendLogsBtnText = $("btn-open-friend-logs-text");
        if (friendLogsBtnText) {
            friendLogsBtnText.textContent = `Логи друзей (${Number(state.friend_logs_count || 0)})`;
        }

        const ghBadge = $("github-repo-badge");
        if (ghBadge && state.github_repo) {
            ghBadge.textContent = state.github_repo;
            ghBadge.className = "soon-badge ready";
        }

        const su = state.sync_update || {};
        const updateBtn = $("btn-sync-update");
        const progressBox = $("sync-progress");
        const progressFill = $("sync-progress-fill");
        const statusText = $("sync-status-text");
        if (updateBtn && progressBox && progressFill && statusText) {
            const running = Boolean(su.running);
            updateBtn.disabled = running;
            const btnSpan = updateBtn.querySelector("span");
            if (btnSpan) btnSpan.textContent = running ? "Обновляю…" : "Обновить с GitHub";

            if (su.stage && su.stage !== "idle") {
                progressBox.classList.remove("hidden");
                statusText.textContent = su.message || "";
                statusText.className = "sync-status-text" + (su.stage === "done" ? " ok" : (su.stage === "error" ? " err" : ""));

                if (running) {
                    if (su.total > 0) {
                        progressFill.classList.remove("indeterminate");
                        const pct = Math.max(4, Math.min(100, Math.round((su.current / su.total) * 100)));
                        progressFill.style.width = `${pct}%`;
                    } else {
                        progressFill.classList.add("indeterminate");
                    }
                } else {
                    progressFill.classList.remove("indeterminate");
                    progressFill.style.width = su.stage === "done" ? "100%" : "0%";
                }

                if (!running && su.seq && su.seq !== lastHandledUpdateSeq) {
                    lastHandledUpdateSeq = su.seq;
                    if (su.stage === "done") {
                        showToast(su.message || "Обновление завершено", "success");
                        if (su.reload_ui && !su.restart_required) {
                            setTimeout(() => location.reload(), 1200);
                        }
                    } else if (su.stage === "error") {
                        showToast(su.error || su.message || "Ошибка обновления", "error");
                    }
                }
            } else {
                progressBox.classList.add("hidden");
            }
        }

        appendLogs(state.logs);
    } catch {
        setStatus("err", "Офлайн");
    }
}

async function loadWorldsAndBackups() {
    try {
        const data = await apiGet("/api/worlds");
        cachedWorlds = data.worlds || [];
        cachedBackups = data.backups || [];
        renderWorlds();
        renderBackupsFilter();
        renderBackupsTable();
    } catch {
        showToast("Не удалось загрузить миры.", "error");
    }
}

function renderWorlds() {
    const grid = $("worlds-grid");
    if (!cachedWorlds.length) {
        grid.innerHTML = `<div class="lg-panel"><span style="color:var(--text-dim);font-size:13px;">В папке saves пока нет миров.</span></div>`;
        return;
    }
    grid.innerHTML = cachedWorlds
        .map((w) => {
            const isEmpty = Boolean(w.is_empty_warning);
            const tag = isEmpty
                ? `<span class="world-tag empty">Пусто</span>`
                : `<span class="world-tag ok">OK</span>`;
            const meta = isEmpty
                ? `<span>Нет файлов сохранения</span>`
                : `<span>${w.file_count} ф. · ${formatBytes(w.size_bytes)}</span>
                   <span>${escapeHtml(w.last_modified || "—")}</span>`;
            return `
            <div class="world-card glass-track ${isEmpty ? "empty" : ""}">
                <div class="world-head">
                    <span class="world-name" title="${escapeHtml(w.name)}">${escapeHtml(w.name)}</span>
                    ${tag}
                </div>
                <div class="world-meta">${meta}</div>
                <button class="btn btn-glass btn-sm glass-track" data-backup-world="${escapeHtml(w.name)}" ${isEmpty ? "disabled" : ""}>
                    <span>В ZIP</span>
                </button>
            </div>`;
        })
        .join("");

    grid.querySelectorAll(".glass-track").forEach(attachSpecularTracking);
    grid.querySelectorAll("[data-backup-world]").forEach((btn) => {
        btn.addEventListener("click", async () => {
            const world = btn.dataset.backupWorld;
            btn.disabled = true;
            const { data } = await apiPost("/api/backup", { world });
            btn.disabled = false;
            if (data.ok) {
                showToast(`Архив «${world}» создан`, "success");
                loadWorldsAndBackups();
            } else {
                showToast(`Ошибка бэкапа «${world}»`, "error");
            }
        });
    });
}

function renderBackupsFilter() {
    const sel = $("filter-world");
    const prev = sel.value;
    const names = Array.from(new Set(cachedBackups.map((b) => b.world))).sort();
    sel.innerHTML = `<option value="">Все миры</option>` +
        names.map((n) => `<option value="${escapeHtml(n)}">${escapeHtml(n)}</option>`).join("");
    if (names.includes(prev)) sel.value = prev;
}

function renderBackupsTable() {
    const tbody = $("backups-tbody");
    const filter = $("filter-world").value;
    const rows = filter ? cachedBackups.filter((b) => b.world === filter) : cachedBackups;

    if (!rows.length) {
        tbody.innerHTML = `<tr class="empty-row"><td colspan="5">Архивов пока нет.</td></tr>`;
        return;
    }

    tbody.innerHTML = rows
        .map((b) => {
            const reason = REASON_LABELS[b.reason] || b.reason;
            return `
            <tr>
                <td><strong>${escapeHtml(b.world)}</strong></td>
                <td>${escapeHtml(b.created_at)}</td>
                <td><span class="reason-tag">${escapeHtml(reason)}</span></td>
                <td>${formatBytes(b.size_bytes)}</td>
                <td style="text-align:right;">
                    <button class="btn btn-danger-ghost btn-sm" data-restore="${escapeHtml(b.rel_path)}" data-world="${escapeHtml(b.world)}" data-time="${escapeHtml(b.created_at)}">
                        Восстановить
                    </button>
                </td>
            </tr>`;
        })
        .join("");

    tbody.querySelectorAll("[data-restore]").forEach((btn) => {
        btn.addEventListener("click", async () => {
            const world = btn.dataset.world;
            const timeStr = btn.dataset.time;
            const relPath = btn.dataset.restore;
            if (!confirm(`Восстановить «${world}» от ${timeStr}?`)) return;
            const { data } = await apiPost("/api/restore", { rel_path: relPath });
            if (data.ok) {
                showToast(`Мир «${world}» восстановлен`, "success");
                loadWorldsAndBackups();
            } else {
                showToast(data.error || "Ошибка восстановления", "error");
            }
        });
    });
}

function bindEvents() {
    document.querySelectorAll(".tab-btn").forEach((btn) => {
        btn.addEventListener("click", () => switchTab(btn.dataset.tab));
    });
    $("btn-goto-saves").addEventListener("click", () => switchTab("saves"));
    window.addEventListener("resize", () => updateTabGlider());

    $("toggle-hardcore").addEventListener("change", (e) => {
        saveSettings({ hardcore: e.target.checked });
    });
    $("toggle-autobackup").addEventListener("change", (e) => {
        saveSettings({ auto_backup: e.target.checked });
    });
    const borderlessToggle = $("toggle-borderless");
    if (borderlessToggle) {
        borderlessToggle.addEventListener("change", (e) => {
            saveSettings({ borderless_fullscreen: e.target.checked });
        });
    }
    const vpushToggle = $("toggle-vehicle-push");
    const vpushToggle2 = $("toggle-vehicle-push-2");
    const onVpushChange = (e) => {
        const val = e.target.checked;
        if (vpushToggle) vpushToggle.checked = val;
        if (vpushToggle2) vpushToggle2.checked = val;
        saveSettings({ vehicle_push_enabled: val });
    };
    if (vpushToggle) {
        vpushToggle.addEventListener("change", onVpushChange);
    }
    if (vpushToggle2) {
        vpushToggle2.addEventListener("change", onVpushChange);
    }
    $("select-interval").addEventListener("change", (e) => {
        saveSettings({ backup_interval_min: Number(e.target.value) });
    });
    $("select-max-backups").addEventListener("change", (e) => {
        saveSettings({ max_backups_per_world: Number(e.target.value) });
    });
    $("filter-world").addEventListener("change", renderBackupsTable);

    $("btn-launch").addEventListener("click", async () => {
        const { ok, data } = await apiPost("/api/launch", {
            mode: "modded",
            difficulty: currentSettings.difficulty,
            hardcore: currentSettings.hardcore,
            use_agent: false,
        });
        if (!ok) {
            showToast(data.error || "Не удалось запустить", "error");
        } else {
            showToast(`Запуск · ${currentSettings.difficulty}`, "success");
            pollState();
        }
    });

    $("btn-launch-vanilla").addEventListener("click", async () => {
        const { ok, data } = await apiPost("/api/launch", {
            mode: "vanilla",
            difficulty: "easy",
            hardcore: currentSettings.hardcore,
            use_agent: false,
        });
        if (!ok) {
            showToast(data.error || "Не удалось запустить ваниллу", "error");
        } else {
            showToast("Запуск ваниллы…", "success");
            pollState();
        }
    });

    $("btn-launch-coop").addEventListener("click", async () => {
        const { ok, data } = await apiPost("/api/launch", {
            mode: "coop",
            difficulty: currentSettings.difficulty,
            hardcore: currentSettings.hardcore,
            use_agent: false,
        });
        if (!ok) {
            showToast(data.error || "Не удалось запустить COOP", "error");
        } else {
            showToast(`Запуск COOP · ${currentSettings.difficulty}`, "success");
            pollState();
        }
    });

    $("btn-launch-coop-vanilla").addEventListener("click", async () => {
        const { ok, data } = await apiPost("/api/launch", {
            mode: "coop",
            difficulty: "easy",
            hardcore: false,
            use_agent: false,
        });
        if (!ok) {
            showToast(data.error || "Не удалось запустить COOP (Ванилла)", "error");
        } else {
            showToast("Запуск COOP (Ванилла)…", "success");
            pollState();
        }
    });

    $("btn-backup-all").addEventListener("click", async () => {
        const { data } = await apiPost("/api/backup", { world: null });
        if (data.ok) {
            showToast(`Создано архивов: ${data.created.length}`, "success");
        } else {
            showToast("Нет непустых миров для бэкапа", "error");
        }
        loadWorldsAndBackups();
    });

    $("btn-open-backups").addEventListener("click", () => apiPost("/api/open-folder", { target: "backups" }));
    $("btn-open-game").addEventListener("click", () => apiPost("/api/open-folder", { target: "game" }));
    $("btn-refresh-worlds").addEventListener("click", loadWorldsAndBackups);

    $("btn-restore-vanilla").addEventListener("click", async () => {
        if (!confirm("Откатить игру к оригинальной ванильной версии?")) return;
        const { ok, data } = await apiPost("/api/restore-vanilla");
        if (ok && data.ok) {
            showToast("Ванилла восстановлена", "success");
        } else {
            showToast(data.error || "Не удалось откатить", "error");
        }
        pollState();
    });

    $("btn-clear-logs").addEventListener("click", async () => {
        await apiPost("/api/clear-logs");
        $("log-container").innerHTML = "";
        lastLogId = 0;
        pollState();
    });

    $("btn-sync-update").addEventListener("click", async () => {
        const btn = $("btn-sync-update");
        btn.disabled = true;
        const btnSpan = btn.querySelector("span");
        if (btnSpan) btnSpan.textContent = "Обновляю…";
        try {
            const { ok, data } = await apiPost("/api/sync/update", {});
            if (!ok || !data.ok) {
                btn.disabled = false;
                if (btnSpan) btnSpan.textContent = "Обновить с GitHub";
                showToast(data.error || "Ошибка запуска обновления", "error");
            }
        } catch {
            btn.disabled = false;
            if (btnSpan) btnSpan.textContent = "Обновить с GitHub";
            showToast("Нет связи с сервером лаунчера", "error");
        } finally {
            pollState();
        }
    });

    $("btn-save-gamedir").addEventListener("click", async () => {
        const path = ($("input-game-dir").value || "").trim();
        const { ok, data } = await apiPost("/api/game-dir", { path });
        if (ok && data.ok) {
            showToast("Путь к игре сохранён", "success");
            loadWorldsAndBackups();
            pollState();
        } else {
            showToast(data.error || "Неверный путь к игре", "error");
        }
    });

    const autoSendToggle = $("toggle-auto-send-logs");
    if (autoSendToggle) {
        autoSendToggle.addEventListener("change", (e) => {
            saveSettings({ auto_send_logs: e.target.checked });
        });
    }
    const recvLogsToggle = $("toggle-receive-friend-logs");
    if (recvLogsToggle) {
        recvLogsToggle.addEventListener("change", (e) => {
            saveSettings({ receive_friend_logs: e.target.checked });
        });
    }
    const logHostInput = $("input-log-host-ip");
    if (logHostInput) {
        logHostInput.addEventListener("blur", () => {
            saveSettings({ log_host_ip: (logHostInput.value || "").trim() });
        });
    }
    const openFriendLogsBtn = $("btn-open-friend-logs");
    if (openFriendLogsBtn) {
        openFriendLogsBtn.addEventListener("click", () => {
            apiPost("/api/open-folder", { target: "friend_logs" });
        });
    }
    const sendLogsBtn = $("btn-send-logs");
    if (sendLogsBtn) {
        sendLogsBtn.addEventListener("click", async () => {
            const hostIp = ($("input-log-host-ip")?.value || "").trim();
            await saveSettings({ log_host_ip: hostIp });
            sendLogsBtn.disabled = true;
            const span = sendLogsBtn.querySelector("span");
            if (span) span.textContent = "Отправка…";
            try {
                const { ok, data } = await apiPost("/api/logs/send", { host_ip: hostIp });
                if (ok && data.ok) {
                    showToast(`Логи отправлены хосту (${data.filename || "OK"})`, "success");
                } else {
                    showToast(data.error || "Не удалось отправить логи", "error");
                }
            } catch {
                showToast("Ошибка связи с лаунчером", "error");
            } finally {
                sendLogsBtn.disabled = false;
                if (span) span.textContent = "Отправить логи хосту";
                pollState();
            }
        });
    }
}

document.addEventListener("DOMContentLoaded", () => {
    renderDifficultyGrid();
    syncSettingsUI();
    bindEvents();
    bindAllSpecular();
    requestAnimationFrame(() => updateTabGlider());
    pollState();
    loadWorldsAndBackups();

    setInterval(pollState, 1200);
    setInterval(() => {
        apiPost("/api/heartbeat").catch(() => {});
    }, 3000);
});

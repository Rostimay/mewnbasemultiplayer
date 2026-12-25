const I18N = {
    ru: {
        tab_launch: "Игра",
        tab_saves: "Сейвы",
        tab_coop: "COOP",
        tab_logs: "Логи",
        status_ready: "Готов",
        status_offline: "Офлайн",
        status_error: "Ошибка",
        status_launching: "Запуск…",
        status_in_game: "В игре",
        cloud_alert_title: "Риск потери сохранений",
        hardcore_title: "Хардкор",
        hardcore_desc: "Удаление сейва при смерти",
        autobackup_title: "Автобэкап в ZIP",
        autobackup_off: "Выключено",
        autobackup_every: (m) => `Каждые ${m} мин и после выхода`,
        btn_launch: "Запустить игру",
        btn_vanilla: "Ванилла",
        label_interval: "Интервал",
        label_limit: "Лимит на мир",
        min_3: "3 мин",
        min_5: "5 мин",
        min_10: "10 мин",
        min_15: "15 мин",
        min_30: "30 мин",
        btn_backup_now: "Бэкап сейчас",
        btn_zip_folder: "Папка ZIP",
        btn_refresh: "Обновить",
        section_archives: "Архивы ZIP",
        all_worlds: "Все миры",
        th_world: "Мир",
        th_date: "Дата",
        th_type: "Тип",
        th_size: "Размер",
        coop_title: "Кооператив · MewnBaseMP",
        coop_sub: "Совместное выживание по TCP (порт 7777). Собирается поверх чистого JAR 1.0.2 с выбранной сложностью.",
        coop_checking: "Проверка…",
        coop_patch_ready: "Готов",
        coop_patch_missing: "Патч не найден",
        coop_host_title: "Хост (порт 7777)",
        coop_host_desc: "В меню игры: MULTIPLAYER → Create Server (7777) → выбрать сохранение.",
        coop_join_title: "Подключение",
        coop_join_desc: "MULTIPLAYER → IP хоста (LAN или Radmin VPN) → порт 7777 → Connect.",
        coop_compat_title: "Совместимость",
        coop_compat_desc: "У всех игроков должна быть одинаковая сложность. Автобэкап ZIP защитит мир перед входом.",
        vpush_title: "Толкание и столкновения машин (+2× прочность)",
        vpush_desc: "(фановый режим — не использовать для ванильного эффекта) Сильное отталкивание машин друг от друга + удвоенная прочность транспорта",
        btn_launch_coop: (diff) => `Запустить COOP · ${diff}`,
        btn_coop_vanilla: "COOP (Ванилла)",
        gh_title: "Обновление с GitHub",
        gh_desc: "Автоматическая загрузка свежих фиксов COOP, модов сложности и лаунчера из форка Rostimay/mewnbasemultiplayer.",
        btn_update_github: "Обновить с GitHub",
        btn_updating: "Обновляю…",
        logs_tools_title: "Журнал и сервис",
        btn_restore_vanilla: "Откатить ваниллу",
        btn_game_folder: "Папка игры",
        btn_clear: "Очистить",
        borderless_title: "Без рамок (фикс курсора и мигания)",
        borderless_desc: "Запускает игру в оконном режиме на весь экран без рамок — курсор всегда виден и не мигает",
        logs_net_label: "Отправка и приём логов (порт 7778)",
        ph_log_host_ip: "26.x.x.x — IP хоста из Radmin VPN",
        btn_send_logs: "Отправить логи хосту",
        btn_sending: "Отправка…",
        auto_send_title: "Авто-отправка логов хосту после вылета / выхода",
        auto_send_desc: "Если указан IP хоста (или сохранён в игре), лог улетит хосту автоматически",
        recv_logs_title: "Принимать логи от друзей (порт 7778)",
        recv_logs_desc: "Сохраняются в app/friend_logs/ для быстрой проверки",
        btn_friend_logs: (n) => `Логи друзей (${n})`,
        label_game_dir: "Папка игры",
        btn_save: "Сохранить",
        terminal_title: "Вывод лаунчера",
        label_autoscroll: "Автопрокрутка",
        stat_tech: "Наука",
        stat_craft: "Крафт",
        stat_balance: "Баланс",
        no_worlds: "В папке saves пока нет миров.",
        world_empty: "Пусто",
        no_save_files: "Нет файлов сохранения",
        btn_to_zip: "В ZIP",
        no_archives: "Архивов пока нет.",
        btn_restore: "Восстановить",
        diff_desc: {
            easy: "Оригинальный баланс.",
            medium: "Чуть сложнее старт.",
            hard: "Строже ресурсы и износ.",
            nightmare: "Жёсткое выживание.",
            hell: "Максимум сложности.",
        },
        diff_extra: {
            easy: "Норма",
            medium: "ХП −25%",
            hard: "Инстр. ×0.5",
            nightmare: "Высокий риск",
            hell: "Экстрим",
        },
        reasons: {
            manual: "вручную",
            pre_launch: "до запуска",
            autosave: "автосейв",
            post_exit: "после выхода",
            pre_restore: "до отката",
            auto: "авто",
        },
    },
    en: {
        tab_launch: "Play",
        tab_saves: "Saves",
        tab_coop: "COOP",
        tab_logs: "Logs",
        status_ready: "Ready",
        status_offline: "Offline",
        status_error: "Error",
        status_launching: "Starting…",
        status_in_game: "In Game",
        cloud_alert_title: "Save loss risk",
        hardcore_title: "Hardcore",
        hardcore_desc: "Delete save on death",
        autobackup_title: "Auto ZIP backup",
        autobackup_off: "Disabled",
        autobackup_every: (m) => `Every ${m} min and on exit`,
        btn_launch: "Launch Game",
        btn_vanilla: "Vanilla",
        label_interval: "Interval",
        label_limit: "Limit per world",
        min_3: "3 min",
        min_5: "5 min",
        min_10: "10 min",
        min_15: "15 min",
        min_30: "30 min",
        btn_backup_now: "Backup Now",
        btn_zip_folder: "ZIP Folder",
        btn_refresh: "Refresh",
        section_archives: "ZIP Archives",
        all_worlds: "All worlds",
        th_world: "World",
        th_date: "Date",
        th_type: "Type",
        th_size: "Size",
        coop_title: "Co-op · MewnBaseMP",
        coop_sub: "Multiplayer survival over TCP (port 7777). Built on clean JAR 1.0.2 with your selected difficulty.",
        coop_checking: "Checking…",
        coop_patch_ready: "Ready",
        coop_patch_missing: "Patch missing",
        coop_host_title: "Host (port 7777)",
        coop_host_desc: "In-game menu: MULTIPLAYER → Create Server (7777) → pick save.",
        coop_join_title: "Join",
        coop_join_desc: "MULTIPLAYER → host IP (LAN or Radmin VPN) → port 7777 → Connect.",
        coop_compat_title: "Compatibility",
        coop_compat_desc: "All players should use the same difficulty. Auto ZIP backup protects your world before joining.",
        vpush_title: "Vehicle collisions & push (+2× durability)",
        vpush_desc: "(fun mode — do not use for vanilla feel) Strong knockback between vehicles + doubled vehicle durability",
        btn_launch_coop: (diff) => `Launch COOP · ${diff}`,
        btn_coop_vanilla: "COOP (Vanilla)",
        gh_title: "GitHub Update",
        gh_desc: "Automatically downloads the latest COOP fixes, difficulty mods, and launcher from Rostimay/mewnbasemultiplayer.",
        btn_update_github: "Update from GitHub",
        btn_updating: "Updating…",
        logs_tools_title: "Logs & Maintenance",
        btn_restore_vanilla: "Restore Vanilla",
        btn_game_folder: "Game Folder",
        btn_clear: "Clear",
        borderless_title: "Borderless (cursor & flicker fix)",
        borderless_desc: "Launches in borderless fullscreen window — cursor stays visible with no flicker",
        logs_net_label: "Send & receive logs (port 7778)",
        ph_log_host_ip: "26.x.x.x — Host Radmin VPN IP",
        btn_send_logs: "Send Logs to Host",
        btn_sending: "Sending…",
        auto_send_title: "Auto-send logs to host on crash / exit",
        auto_send_desc: "If a host IP is set (or saved in-game), the log is sent automatically",
        recv_logs_title: "Receive friend logs (port 7778)",
        recv_logs_desc: "Saved in app/friend_logs/ for quick troubleshooting",
        btn_friend_logs: (n) => `Friend Logs (${n})`,
        label_game_dir: "Game Folder",
        btn_save: "Save",
        terminal_title: "Launcher Output",
        label_autoscroll: "Autoscroll",
        stat_tech: "Tech",
        stat_craft: "Craft",
        stat_balance: "Balance",
        no_worlds: "No worlds in saves folder yet.",
        world_empty: "Empty",
        no_save_files: "No save files",
        btn_to_zip: "Zip",
        no_archives: "No archives yet.",
        btn_restore: "Restore",
        diff_desc: {
            easy: "Original balance.",
            medium: "Slightly tougher start.",
            hard: "Stricter resources & wear.",
            nightmare: "Harsh survival.",
            hell: "Maximum difficulty.",
        },
        diff_extra: {
            easy: "Normal",
            medium: "HP −25%",
            hard: "Tools ×0.5",
            nightmare: "High risk",
            hell: "Extreme",
        },
        reasons: {
            manual: "manual",
            pre_launch: "pre-launch",
            autosave: "autosave",
            post_exit: "post-exit",
            pre_restore: "pre-restore",
            auto: "auto",
        },
    },
};

let currentLang = "ru";
let langModalShownOnce = false;

function t(key) {
    const dict = I18N[currentLang] || I18N.ru;
    return dict[key] !== undefined ? dict[key] : (I18N.ru[key] ?? key);
}

function applyLanguage(lang) {
    currentLang = lang === "en" ? "en" : "ru";
    document.documentElement.lang = currentLang;
    const sw = $("btn-lang-switch");
    if (sw) sw.textContent = currentLang === "en" ? "EN" : "RU";
    document.querySelectorAll("[data-i18n]").forEach((el) => {
        const key = el.getAttribute("data-i18n");
        const val = t(key);
        if (typeof val === "string") el.textContent = val;
    });
    document.querySelectorAll("[data-i18n-placeholder]").forEach((el) => {
        const key = el.getAttribute("data-i18n-placeholder");
        const val = t(key);
        if (typeof val === "string") el.setAttribute("placeholder", val);
    });
    syncSettingsUI();
    if (cachedWorlds.length || cachedBackups.length) {
        renderWorlds();
        renderBackupsFilter();
        renderBackupsTable();
    }
    requestAnimationFrame(() => updateTabGlider());
}

async function chooseLanguage(lang) {
    const normalized = lang === "en" ? "en" : "ru";
    try { localStorage.setItem("mewn_lang", normalized); } catch {}
    currentSettings.language = normalized;
    const modal = $("lang-modal");
    if (modal) modal.classList.add("hidden");
    applyLanguage(normalized);
    await saveSettings({ language: normalized });
}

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
    const langSwitchBtn = $("btn-lang-switch");
    if (langSwitchBtn) {
        langSwitchBtn.addEventListener("click", () => {
            chooseLanguage(currentLang === "ru" ? "en" : "ru");
        });
    }
    const pickRu = $("btn-pick-ru");
    if (pickRu) pickRu.addEventListener("click", () => chooseLanguage("ru"));
    const pickEn = $("btn-pick-en");
    if (pickEn) pickEn.addEventListener("click", () => chooseLanguage("en"));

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
    const dict = I18N[currentLang] || I18N.ru;
    grid.innerHTML = DIFFICULTIES.map(
        (d) => `
        <button type="button" class="diff-card glass-track ${d.id === currentSettings.difficulty ? "active" : ""}"
                data-diff="${d.id}" style="--diff-color: ${d.color}">
            <div class="diff-title">${d.label}</div>
            <div class="diff-desc">${dict.diff_desc[d.id] || d.desc}</div>
            <div class="diff-stats">
                <div class="stat-row"><span>${t("stat_tech")}</span><span>${d.tech}</span></div>
                <div class="stat-row"><span>${t("stat_craft")}</span><span>${d.craft}</span></div>
                <div class="stat-row"><span>${t("stat_balance")}</span><span>${dict.diff_extra[d.id] || d.extra}</span></div>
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
        ? t("autobackup_every")(currentSettings.backup_interval_min)
        : t("autobackup_off");
    const diffLabel = DIFFICULTIES.find((d) => d.id === currentSettings.difficulty)?.label || currentSettings.difficulty;
    const coopBtnText = $("btn-launch-coop-text");
    if (coopBtnText) {
        coopBtnText.textContent = t("btn_launch_coop")(diffLabel);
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
            if (!st.game_jar) missing.push("desktop-1.0.jar");
            if (!st.java_ok) missing.push("Java");
            setStatus("err", t("status_error"), missing.join(", "));
        } else if (state.is_launching && !state.managed_running) {
            setStatus("running", t("status_launching"));
        } else if (st.game_running) {
            if (state.active_mode === "coop") {
                setStatus("running", `${t("status_in_game")} · COOP (${state.active_difficulty || "easy"})`);
            } else {
                setStatus("running", state.active_difficulty ? `${t("status_in_game")} · ${state.active_difficulty}` : t("status_in_game"));
            }
        } else {
            setStatus("ok", t("status_ready"));
        }

        const coopInfo = st.coop_patch || {};
        coopPatchAvailable = Boolean(coopInfo.available);
        const coopBadge = $("coop-patch-badge");
        if (coopBadge) {
            coopBadge.textContent = coopPatchAvailable
                ? `${coopInfo.version || "v1.0.4"} · ${t("coop_patch_ready")}`
                : t("coop_patch_missing");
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
            let savedLang = state.settings.language || "";
            if (!savedLang) {
                try { savedLang = localStorage.getItem("mewn_lang") || ""; } catch {}
            }
            if (savedLang === "ru" || savedLang === "en") {
                applyLanguage(savedLang);
            } else if (!langModalShownOnce) {
                langModalShownOnce = true;
                applyLanguage("ru");
                const modal = $("lang-modal");
                if (modal) modal.classList.remove("hidden");
            }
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
            friendLogsBtnText.textContent = t("btn_friend_logs")(Number(state.friend_logs_count || 0));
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
            if (btnSpan) btnSpan.textContent = running ? t("btn_updating") : t("btn_update_github");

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
        grid.innerHTML = `<div class="lg-panel"><span style="color:var(--text-dim);font-size:13px;">${escapeHtml(t("no_worlds"))}</span></div>`;
        return;
    }
    grid.innerHTML = cachedWorlds
        .map((w) => {
            const isEmpty = Boolean(w.is_empty_warning);
            const tag = isEmpty
                ? `<span class="world-tag empty">${escapeHtml(t("world_empty"))}</span>`
                : `<span class="world-tag ok">OK</span>`;
            const meta = isEmpty
                ? `<span>${escapeHtml(t("no_save_files"))}</span>`
                : `<span>${w.file_count} · ${formatBytes(w.size_bytes)}</span>
                   <span>${escapeHtml(w.last_modified || "—")}</span>`;
            return `
            <div class="world-card glass-track ${isEmpty ? "empty" : ""}">
                <div class="world-head">
                    <span class="world-name" title="${escapeHtml(w.name)}">${escapeHtml(w.name)}</span>
                    ${tag}
                </div>
                <div class="world-meta">${meta}</div>
                <button class="btn btn-glass btn-sm glass-track" data-backup-world="${escapeHtml(w.name)}" ${isEmpty ? "disabled" : ""}>
                    <span>${escapeHtml(t("btn_to_zip"))}</span>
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
    sel.innerHTML = `<option value="">${escapeHtml(t("all_worlds"))}</option>` +
        names.map((n) => `<option value="${escapeHtml(n)}">${escapeHtml(n)}</option>`).join("");
    if (names.includes(prev)) sel.value = prev;
}

function renderBackupsTable() {
    const tbody = $("backups-tbody");
    const filter = $("filter-world").value;
    const rows = filter ? cachedBackups.filter((b) => b.world === filter) : cachedBackups;

    if (!rows.length) {
        tbody.innerHTML = `<tr class="empty-row"><td colspan="5">${escapeHtml(t("no_archives"))}</td></tr>`;
        return;
    }

    tbody.innerHTML = rows
        .map((b) => {
            const reason = (I18N[currentLang]?.reasons || REASON_LABELS)[b.reason] || b.reason;
            return `
            <tr>
                <td><strong>${escapeHtml(b.world)}</strong></td>
                <td>${escapeHtml(b.created_at)}</td>
                <td><span class="reason-tag">${escapeHtml(reason)}</span></td>
                <td>${formatBytes(b.size_bytes)}</td>
                <td style="text-align:right;">
                    <button class="btn btn-danger-ghost btn-sm" data-restore="${escapeHtml(b.rel_path)}" data-world="${escapeHtml(b.world)}" data-time="${escapeHtml(b.created_at)}">
                        ${escapeHtml(t("btn_restore"))}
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
    const langSwitchBtn = $("btn-lang-switch");
    if (langSwitchBtn) {
        langSwitchBtn.addEventListener("click", () => {
            chooseLanguage(currentLang === "ru" ? "en" : "ru");
        });
    }
    const pickRu = $("btn-pick-ru");
    if (pickRu) pickRu.addEventListener("click", () => chooseLanguage("ru"));
    const pickEn = $("btn-pick-en");
    if (pickEn) pickEn.addEventListener("click", () => chooseLanguage("en"));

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

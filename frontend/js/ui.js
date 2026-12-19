// SB-10 [FE-2][FE-3]: Hiển thị Nhật ký trận đấu (Battle Log)
const battleLogList = document.getElementById("battle-log");

// Chọn class màu cho 1 dòng log (xem CSS mục "6. NHẬT KÝ TRẬN ĐẤU")
function getLogClass(message, state, isLastLog) {
    const isBattleOver =
        state?.status === "player_win" || state?.status === "bot_win";

    // Dòng cuối của trận đã kết thúc là thông báo thắng / thua
    if (isBattleOver && isLastLog) return "log-system";

    // Backend viết mỗi dòng log bắt đầu bằng tên bên hành động
    if (state?.player?.name && message.startsWith(state.player.name)) {
        return "log-player";
    }
    if (state?.bot?.name && message.startsWith(state.bot.name)) {
        return "log-bot";
    }
    return "log-system";
}

// Tạo 1 dòng <li> rồi thêm vào cuối khung log
function appendLogEntry(message, logClass) {
    const entry = document.createElement("li");
    entry.className = `log-entry ${logClass}`;
    // Dùng textContent (không dùng innerHTML) để tên người chơi không chèn được HTML
    entry.textContent = message;
    battleLogList.append(entry);
}

// Nhận mảng logs từ response, thêm từng dòng vào #battle-log rồi tự cuộn tới dòng mới nhất
export function renderBattleLogs(logs, state) {
    if (!battleLogList || !Array.isArray(logs) || logs.length === 0) return;

    logs.forEach((message, index) => {
        const isLastLog = index === logs.length - 1;
        appendLogEntry(message, getLogClass(message, state, isLastLog));
    });

    battleLogList.scrollTop = battleLogList.scrollHeight;
}

// Thêm 1 thông báo chung (ví dụ lỗi từ backend) và cuộn tới dòng đó
export function addSystemLog(message) {
    if (!battleLogList || !message) return;

    appendLogEntry(message, "log-system");
    battleLogList.scrollTop = battleLogList.scrollHeight;
}

// Xóa hết log khi bắt đầu trận mới / chơi lại
export function clearBattleLogs() {
    if (!battleLogList) return;
    battleLogList.replaceChildren();
}

function calcBarPercent(current, max) {
    if (!max || max <= 0) return 0;
    return Math.max(0, Math.min(100, (current / max) * 100));
}

const bossBannerEl = document.getElementById("boss-banner");
const bossEmblemEl = document.getElementById("boss-emblem");
const bossSkillInfoEl = document.getElementById("boss-skill-info");
const bossSkillToggleEl = document.getElementById("boss-skill-toggle");
const bossDetailsEl = document.getElementById("boss-details");
let shownBossStage = null;

function setBossDetailsOpen(open) {
    bossDetailsEl?.classList.toggle("hidden", !open);
    bossSkillToggleEl?.setAttribute("aria-expanded", String(open));
}

function hideBossBanner() {
    bossBannerEl?.classList.remove("is-active");
    bossBannerEl?.setAttribute("aria-hidden", "true");
}

export function resetBossPresentation() {
    shownBossStage = null;
    hideBossBanner();
    setBossDetailsOpen(false);
}

bossBannerEl?.addEventListener("animationend", (event) => {
    if (event.target === bossBannerEl) hideBossBanner();
});

bossSkillToggleEl?.addEventListener("pointerenter", (event) => {
    if (event.pointerType === "mouse") setBossDetailsOpen(true);
});
bossSkillInfoEl?.addEventListener("pointerleave", (event) => {
    if (event.pointerType === "mouse") setBossDetailsOpen(false);
});
bossSkillToggleEl?.addEventListener("click", (event) => {
    setBossDetailsOpen(event.pointerType === "mouse" || bossDetailsEl.classList.contains("hidden"));
});
for (const eventName of ["pointerdown", "focusin"]) {
    document.addEventListener(eventName, (event) => {
        if (bossSkillInfoEl && !bossSkillInfoEl.contains(event.target)) setBossDetailsOpen(false);
    });
}
document.addEventListener("keydown", (event) => {
    if (event.key === "Escape") setBossDetailsOpen(false);
});

function showBossBanner(state, themeColor) {
    if (!bossBannerEl) return;

    const skillName = state.bot.signature_skill?.name;
    bossBannerEl.querySelector("#boss-banner-eyebrow-text").textContent =
        `BOSS · MÀN ${state.stage}`;
    bossBannerEl.querySelector("#boss-banner-title").textContent = state.bot.name;
    bossBannerEl.querySelector("#boss-banner-skill-name").textContent = skillName || "";
    bossBannerEl.querySelector("#boss-banner-skill").classList.toggle("hidden", !skillName);
    bossBannerEl.style.setProperty("--boss-theme", themeColor || "#ef4444");
    bossBannerEl.setAttribute("aria-hidden", "false");
    bossBannerEl.classList.add("is-active");
}

function renderBossDetails(state, enemyHudEl) {
    const bot = state.bot;
    const arenaEl = document.getElementById("battle-arena");
    const isBoss = Boolean(bot?.is_boss);

    enemyHudEl?.classList.toggle("is-boss", isBoss);
    arenaEl?.classList.toggle("is-boss-arena", isBoss);
    bossEmblemEl?.classList.toggle("hidden", !isBoss);

    const color = isBoss && /^#[0-9a-f]{6}$/i.test(bot.theme_color) ? bot.theme_color : "";
    for (const element of [enemyHudEl, arenaEl]) {
        if (!element) continue;

        if (color) {
            element.style.setProperty("--boss-theme-color", color);
        } else {
            element.style.removeProperty("--boss-theme-color");
        }
    }

    if (!isBoss) {
        resetBossPresentation();
        return;
    }

    const stageKey = `${state.battle_id}:${state.stage}`;
    if (shownBossStage !== stageKey) {
        resetBossPresentation();
        shownBossStage = stageKey;
        showBossBanner(state, color);
    }

    if (!bossDetailsEl) return;
    for (const [id, ability] of [["signature", bot.signature_skill], ["passive", bot.passive]]) {
        bossDetailsEl.querySelector(`#boss-${id}-name`).textContent =
            ability?.name || "Chưa có thông tin";
        const descriptionEl = bossDetailsEl.querySelector(`#boss-${id}-description`);
        descriptionEl.textContent = ability?.description || "";
        descriptionEl.classList.toggle("hidden", !ability?.description);
    }
}

// Cập nhật số màn, nhãn Boss, tên và chỉ số địch.
export function renderEnemyAndStageHUD(state) {
    if (!state) return;

    const stageEl = document.getElementById("current-stage");
    const difficultyBadgeEl = document.getElementById("difficulty-badge");
    const enemyHudEl = document.getElementById("enemy-hud");
    const bossTagEl = document.getElementById("boss-tag");
    const botNameEl = document.getElementById("bot-name");
    const botHpFillEl = document.getElementById("bot-hp-fill");
    const botHpTextEl = document.getElementById("bot-hp-text");
    const botMpFillEl = document.getElementById("bot-mp-fill");
    const botMpTextEl = document.getElementById("bot-mp-text");
    const botAtkEl = document.getElementById("bot-atk");
    const botDefEl = document.getElementById("bot-def");
    const botSkillLevelEl = document.getElementById("bot-skill-level");
    const botPotionsEl = document.getElementById("bot-potions");

    if (stageEl) {
        stageEl.textContent = String(state.stage ?? 1);
    }

    const difficulty = ["easy", "normal", "nightmare"].includes(state.difficulty)
        ? state.difficulty
        : "normal";
    const difficultyLabels = {
        easy: "DỄ",
        normal: "THƯỜNG",
        nightmare: "ÁC MỘNG",
    };
    if (difficultyBadgeEl) {
        difficultyBadgeEl.textContent = `ĐỘ KHÓ · ${difficultyLabels[difficulty]}`;
        difficultyBadgeEl.classList.remove(
            "difficulty-easy",
            "difficulty-normal",
            "difficulty-nightmare"
        );
        difficultyBadgeEl.classList.add(`difficulty-${difficulty}`);
    }

    const bot = state.bot;
    renderBossDetails(state, enemyHudEl);
    if (!bot) return;

    const isBoss = Boolean(bot.is_boss);
    if (bossTagEl) bossTagEl.classList.toggle("hidden", !isBoss);

    if (botNameEl) botNameEl.textContent = bot.name;

    if (botHpFillEl) botHpFillEl.style.width = `${calcBarPercent(bot.hp, bot.max_hp)}%`;
    if (botHpTextEl) botHpTextEl.textContent = `${bot.hp} / ${bot.max_hp}`;

    if (botMpFillEl) botMpFillEl.style.width = `${calcBarPercent(bot.mp, bot.max_mp)}%`;
    if (botMpTextEl) botMpTextEl.textContent = `${bot.mp} / ${bot.max_mp}`;

    if (botAtkEl) botAtkEl.textContent = String(bot.atk ?? 0);
    if (botDefEl) botDefEl.textContent = String(bot.def_ ?? 0);
    if (botSkillLevelEl) botSkillLevelEl.textContent = String(bot.skill_level ?? 1);
    if (botPotionsEl) botPotionsEl.textContent = String(bot.potions ?? 0);
}

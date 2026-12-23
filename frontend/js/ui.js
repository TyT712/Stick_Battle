import { DEFAULT_ENEMY_AVATAR_SVG, getBossAvatarSvg } from "./boss_avatars.js";
import {
    ENEMY_AVATAR_BUILDERS,
    getNormalEnemyAvatarSvg,
} from "./enemy_avatars.js";

// SB-10 [FE-2][FE-3]: Hiển thị Nhật ký trận đấu (Battle Log)
const battleLogList = document.getElementById("battle-log");

// Khớp câu log backend: "<Tên> bị thiêu đốt, mất N HP." (battle_engine.apply_burn_effect)
const BURN_TICK_LOG_PATTERN = /bị thiêu đốt, mất \d+ HP/iu;

// Chọn class màu cho 1 dòng log (xem CSS mục "6. NHẬT KÝ TRẬN ĐẤU")
function getLogClass(message, state, isLastLog) {
    const isBattleOver =
        state?.status === "player_win" || state?.status === "bot_win";

    // Dòng cuối của trận đã kết thúc là thông báo thắng / thua
    if (isBattleOver && isLastLog) return "log-system";

    // Sát thương Thiêu đốt mỗi lượt là hiệu ứng hệ thống, dù câu log bắt đầu bằng tên nhân vật bị thiêu
    if (BURN_TICK_LOG_PATTERN.test(message)) return "log-system";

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

// Danh hiệu Boss từ backend (vd: "Đại Tội Kiêu Ngạo"); quái thường không có danh hiệu
export function getBossTitle(bot) {
    if (!bot?.is_boss || typeof bot.title !== "string") return "";
    return bot.title.trim();
}

// Chu kỳ Boss: Màn 3-21 là Chu kỳ 1, Màn 24-42 là Chu kỳ 2, ... Thiếu dữ liệu thì coi là Chu kỳ 1
export function getBossCycle(bot) {
    const cycle = bot?.cycle;
    return Number.isInteger(cycle) && cycle >= 1 ? cycle : 1;
}

// Nhãn Chu kỳ chỉ hiện từ Chu kỳ 2 trở đi (sau khi vượt Màn 21)
export function getBossCycleLabel(bot) {
    if (!bot?.is_boss) return "";
    const cycle = getBossCycle(bot);
    return cycle >= 2 ? `CHU KỲ ${cycle}` : "";
}

// Tên Boss để hiển thị: bỏ hậu tố " (Vòng N)" của backend vì chu kỳ đã có nhãn riêng
export function getBossDisplayName(bot) {
    const name = String(bot?.name ?? "");
    if (!bot?.is_boss || !Number.isInteger(bot.cycle) || bot.cycle < 1) return name;
    return name.replace(/\s*\(Vòng \d+\)$/, "");
}

// Tên ngắn của Boss (không kèm danh hiệu), vd: "Valkov"; danh hiệu hiển thị ở dòng riêng
export function getBossShortName(bot) {
    const displayName = getBossDisplayName(bot);
    const title = getBossTitle(bot);
    const suffix = ` - ${title}`;
    return title && displayName.endsWith(suffix)
        ? displayName.slice(0, -suffix.length)
        : displayName;
}

const BOSS_BANNER_DURATION_MS = 1900;
const bossBannerEl = document.getElementById("boss-banner");
const bossBannerEyebrowEl = bossBannerEl?.querySelector("#boss-banner-eyebrow-text");
const bossBannerTitleEl = bossBannerEl?.querySelector("#boss-banner-title");
const bossBannerSkillNameEl = bossBannerEl?.querySelector("#boss-banner-skill-name");
const bossBannerSkillEl = bossBannerEl?.querySelector("#boss-banner-skill");
const bossEmblemEl = document.getElementById("boss-emblem");
const bossSkillInfoEl = document.getElementById("boss-skill-info");
const bossSkillToggleEl = document.getElementById("boss-skill-toggle");
const bossDetailsEl = document.getElementById("boss-details");
let bossBannerTimer;
let lastIntroducedBossStage = null;
let currentEnemyAvatarMarkup = null;

function setBossDetailsOpen(open) {
    bossDetailsEl?.classList.toggle("hidden", !open);
    bossSkillToggleEl?.setAttribute("aria-expanded", String(open));
}

function hideBossBanner() {
    clearTimeout(bossBannerTimer);
    bossBannerEl?.classList.remove("is-active");
    bossBannerEl?.setAttribute("aria-hidden", "true");
    for (const text of [bossBannerEyebrowEl, bossBannerTitleEl, bossBannerSkillNameEl]) {
        if (text) text.textContent = "";
    }
    bossBannerSkillEl?.classList.add("hidden");
}

export function resetBossPresentation() {
    hideBossBanner();
    setBossDetailsOpen(false);
    lastIntroducedBossStage = null;
}

export const resetBossIntroduction = resetBossPresentation;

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
    setBossDetailsOpen(
        event.pointerType === "mouse" || Boolean(bossDetailsEl?.classList.contains("hidden"))
    );
});
for (const eventName of ["pointerdown", "focusin"]) {
    document.addEventListener(eventName, (event) => {
        if (bossSkillInfoEl && !bossSkillInfoEl.contains(event.target)) {
            setBossDetailsOpen(false);
        }
    });
}
document.addEventListener("keydown", (event) => {
    if (event.key === "Escape") setBossDetailsOpen(false);
});

function renderBossIntroduction(state, isBoss, color) {
    if (!isBoss) {
        resetBossPresentation();
        return;
    }
    if (!bossBannerEl) return;

    const stageKey = `${state.battle_id}:${state.stage}`;
    if (stageKey === lastIntroducedBossStage) return;

    hideBossBanner();
    setBossDetailsOpen(false);
    lastIntroducedBossStage = stageKey;
    bossBannerEl.style.setProperty("--boss-theme", color || "#ef4444");
    bossBannerEl.style.setProperty("--boss-banner-duration", `${BOSS_BANNER_DURATION_MS}ms`);

    // Ép reflow sau khi gỡ .is-active để animation chạy lại từ đầu khi gắn lại
    void bossBannerEl.offsetWidth;
    // Bỏ aria-hidden và hiện banner TRƯỚC khi đổi nội dung: banner ẩn bằng visibility: hidden,
    // và vùng role="status" chỉ được screen reader đọc khi nội dung đổi lúc nó đang hiển thị.
    bossBannerEl.setAttribute("aria-hidden", "false");
    bossBannerEl.classList.add("is-active");
    // Reflow lần 2 để trình duyệt ghi nhận trạng thái hiển thị trước khi cập nhật chữ
    void bossBannerEl.offsetWidth;

    const skillName = state.bot.signature_skill?.name || "";
    const cycleLabel = getBossCycleLabel(state.bot);
    bossBannerEyebrowEl.textContent =
        `CẢNH BÁO BOSS · MÀN ${state.stage}${cycleLabel ? ` · ${cycleLabel}` : ""}`;
    bossBannerTitleEl.textContent = getBossDisplayName(state.bot);
    bossBannerSkillNameEl.textContent = skillName;
    bossBannerSkillEl.classList.toggle("hidden", !skillName);
    bossBannerTimer = setTimeout(hideBossBanner, BOSS_BANNER_DURATION_MS);
}

function replaceEnemyAvatarSvg(avatarWrap, markup) {
    if (!avatarWrap || !markup || markup === currentEnemyAvatarMarkup) return;

    // Chỉ thay SVG để giữ các phần tử hiệu ứng chiến đấu trong cùng khung.
    const svg = avatarWrap.querySelector(":scope > svg");
    if (svg) {
        svg.outerHTML = markup;
    } else {
        avatarWrap.insertAdjacentHTML("afterbegin", markup);
    }
    currentEnemyAvatarMarkup = markup;
}

function renderBossAvatar(avatarWrap, bot, isBoss) {
    if (!avatarWrap) return;
    avatarWrap.classList.toggle("is-boss-avatar", isBoss);
    if (!isBoss) return;

    const bossAvatar = getBossAvatarSvg(bot) || DEFAULT_ENEMY_AVATAR_SVG;
    replaceEnemyAvatarSvg(avatarWrap, bossAvatar);
}

function renderBossDetails(bot, isBoss, color) {
    const enemyHudEl = document.getElementById("enemy-hud");
    const arenaEl = document.getElementById("battle-arena");

    enemyHudEl?.classList.toggle("is-boss", isBoss);
    arenaEl?.classList.toggle("is-boss-arena", isBoss);
    bossEmblemEl?.classList.toggle("hidden", !isBoss);

    for (const element of [enemyHudEl, arenaEl]) {
        if (!element) continue;

        if (color) {
            element.style.setProperty("--boss-theme-color", color);
        } else {
            element.style.removeProperty("--boss-theme-color");
        }
    }

    if (!isBoss) {
        setBossDetailsOpen(false);
        return;
    }

    if (!bossDetailsEl) return;
    for (const [id, ability] of [["signature", bot.signature_skill], ["passive", bot.passive]]) {
        bossDetailsEl.querySelector(`#boss-${id}-name`).textContent =
            ability?.name || "Chưa có thông tin";
        const descriptionEl = bossDetailsEl.querySelector(`#boss-${id}-description`);
        if (descriptionEl) {
            descriptionEl.textContent = ability?.description || "";
            descriptionEl.classList.toggle("hidden", !ability?.description);
        }
    }
}

export function renderBossPresentation(state, avatarWrap) {
    const bot = state.bot;
    const isBoss = bot?.is_boss === true;
    const themeColor = isBoss ? bot.theme_color : null;
    const color = typeof themeColor === "string" && /^#[0-9a-f]{6}$/i.test(themeColor)
        ? themeColor
        : null;

    renderBossAvatar(avatarWrap, bot, isBoss);
    renderBossDetails(bot, isBoss, color);
    renderBossIntroduction(state, isBoss, color);
}

function getNormalEnemyThemeTargets(avatarWrap) {
    return [
        document.getElementById("enemy-hud"),
        document.getElementById("battle-arena"),
        document.getElementById("arena-bot-box"),
        avatarWrap || document.getElementById("bot-avatar-wrap"),
    ].filter(Boolean);
}

function setEnemyTextBadge(element, text) {
    if (!element) return;
    element.textContent = text;
    element.classList.toggle("hidden", !text);
}

function clearNormalEnemyInfo(avatarWrap) {
    for (const element of getNormalEnemyThemeTargets(avatarWrap)) {
        element.removeAttribute("data-enemy-variant");
        element.classList.remove("has-enemy-theme");
        element.style.removeProperty("--enemy-theme-color");
    }

    setEnemyTextBadge(document.getElementById("bot-archetype"), "");
    setEnemyTextBadge(document.getElementById("arena-bot-archetype"), "");
    setEnemyTextBadge(document.getElementById("bot-passive-desc"), "");
    setEnemyTextBadge(document.getElementById("arena-bot-passive-desc"), "");
}

export function resetNormalEnemyPresentation(avatarWrap = document.getElementById("bot-avatar-wrap")) {
    clearNormalEnemyInfo(avatarWrap);
    currentEnemyAvatarMarkup = null;
}

// SB-68 [FE-5]: Render SVG Quái thường (có fallback SVG mặc định) & cập nhật theme, archetype, nội tại
export function renderNormalEnemyAvatar(bot, avatarWrap = document.getElementById("bot-avatar-wrap")) {
    if (!bot || bot.is_boss === true) {
        clearNormalEnemyInfo(avatarWrap);
        return;
    }

    const svgMarkup = getNormalEnemyAvatarSvg(bot, { idPrefix: "arena" });
    replaceEnemyAvatarSvg(avatarWrap, svgMarkup);

    const rawVariant = String(bot.avatar_variant || bot.enemy_id || "")
        .trim()
        .toLowerCase();
    const knownVariant = Object.prototype.hasOwnProperty.call(
        ENEMY_AVATAR_BUILDERS,
        rawVariant
    )
        ? rawVariant
        : "";
    const themeColor =
        typeof bot.theme_color === "string" && /^#[0-9a-f]{6}$/i.test(bot.theme_color.trim())
            ? bot.theme_color.trim()
            : "";
    const hasTheme = Boolean(knownVariant || themeColor);

    for (const element of getNormalEnemyThemeTargets(avatarWrap)) {
        if (knownVariant) {
            element.dataset.enemyVariant = knownVariant;
        } else {
            element.removeAttribute("data-enemy-variant");
        }
        element.classList.toggle("has-enemy-theme", hasTheme);

        if (themeColor) {
            element.style.setProperty("--enemy-theme-color", themeColor);
        } else {
            element.style.removeProperty("--enemy-theme-color");
        }
    }

    const archetype = typeof bot.archetype === "string" ? bot.archetype.trim() : "";
    const passiveDesc =
        (typeof bot.passive_desc === "string" && bot.passive_desc.trim()) ||
        (typeof bot.passive?.description === "string" && bot.passive.description.trim()) ||
        "";

    setEnemyTextBadge(document.getElementById("bot-archetype"), archetype);
    setEnemyTextBadge(document.getElementById("arena-bot-archetype"), archetype);
    setEnemyTextBadge(document.getElementById("bot-passive-desc"), passiveDesc);
    setEnemyTextBadge(document.getElementById("arena-bot-passive-desc"), passiveDesc);
}

// Cập nhật số màn, nhãn Boss, tên và chỉ số địch.
export function renderEnemyAndStageHUD(state) {
    if (!state) return;

    const stageEl = document.getElementById("current-stage");
    const difficultyBadgeEl = document.getElementById("difficulty-badge");
    const bossTagEl = document.getElementById("boss-tag");
    const bossCycleEl = document.getElementById("boss-cycle");
    const bossTitleEl = document.getElementById("boss-title");
    const arenaBossBadgeEl = document.getElementById("arena-boss-badge");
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
    if (!bot) return;

    const isBoss = Boolean(bot.is_boss);
    if (bossTagEl) bossTagEl.classList.toggle("hidden", !isBoss);

    const cycleLabel = getBossCycleLabel(bot);
    setEnemyTextBadge(bossCycleEl, cycleLabel);
    setEnemyTextBadge(bossTitleEl, getBossTitle(bot));
    if (arenaBossBadgeEl) {
        arenaBossBadgeEl.textContent = cycleLabel ? `BOSS · ${cycleLabel}` : "BOSS";
    }

    if (botNameEl) botNameEl.textContent = getBossShortName(bot);

    if (botHpFillEl) botHpFillEl.style.width = `${calcBarPercent(bot.hp, bot.max_hp)}%`;
    if (botHpTextEl) botHpTextEl.textContent = `${bot.hp} / ${bot.max_hp}`;

    if (botMpFillEl) botMpFillEl.style.width = `${calcBarPercent(bot.mp, bot.max_mp)}%`;
    if (botMpTextEl) botMpTextEl.textContent = `${bot.mp} / ${bot.max_mp}`;

    if (botAtkEl) botAtkEl.textContent = String(bot.atk ?? 0);
    if (botDefEl) botDefEl.textContent = String(bot.def_ ?? 0);
    if (botSkillLevelEl) botSkillLevelEl.textContent = String(bot.skill_level ?? 1);
    if (botPotionsEl) botPotionsEl.textContent = String(bot.potions ?? 0);
}

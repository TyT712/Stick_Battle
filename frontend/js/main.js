// Điều phối màn hình chọn nhân vật, sân đấu 1v1, nâng cấp giữa màn & kết nối API
import {
    fetchCharacters,
    startBattle,
    sendAction,
    upgradeBattle,
    submitLeaderboard,
} from "./api.js";
import {
    renderBattleLogs,
    clearBattleLogs,
    addSystemLog,
    renderEnemyAndStageHUD,
    getBossDisplayName,
    renderBossPresentation,
    renderNormalEnemyAvatar,
    resetBossIntroduction,
    resetNormalEnemyPresentation,
} from "./ui.js";
import {
    bindLeaderboardModalEvents,
    renderRunSummary,
} from "./leaderboard_ui.js";
import {
    clearCombatEffects,
    playCombatEffect as playCombatVisual,
    playSkillEffect,
    showFloatingText as renderFloatingText,
} from "./combat_fx.js";
import { renderBattleStatusEffects } from "./status_ui.js";
import { getPlayerAvatarSvg } from "./player_avatars.js";
import {
    getSelectedRelicId,
    renderOwnedRelics,
    renderRelicChoices,
} from "./relic_ui.js";
import {
    getVolume,
    isMuted,
    playSound,
    setMuted,
    setVolume,
    toggleMute,
} from "./audio.js";

const DEFAULT_SKILL_MP_COST = 25;
const ATTACK_ANIMATION_MS = 550;
const SKILL_ANIMATION_MS = 650;
const BOT_COUNTER_DELAY_MS = 450;
const RESULT_POPUP_DELAY_MS = 500;
const STAT_GAIN_PER_POINT = {
    hp: 15,
    atk: 3,
    def: 3,
    mp: 10,
};

const DEFAULT_SKILL_NAMES = {
    warrior: "Chém Xoáy",
    archer: "Tên Xuyên Phá",
    mage: "Cầu Lửa",
};

let characterCatalog = {};
let selectedCharacterId = "warrior";
let selectedDifficulty = "normal";
let currentBattleId = null;
let currentBattleState = null;
let isRequestPending = false;
let pendingBattleStart = null;
let pendingBattleUpgrade = null;
const relicCatalog = new Map();

let upgradeState = {
    reward: null,
    hp: 0,
    atk: 0,
    def: 0,
    mp: 0,
    upgradeSkill: false,
};

let runStats = {
    stagesCleared: 0,
    bossesDefeated: 0,
    totalDamageDealt: 0,
    totalDamageTaken: 0,
    totalHpHealed: 0,
    totalTurns: 0,
};

let isLeaderboardSubmitting = false;
let hasSavedLeaderboardEntry = false;
let leaderboardRunToken = 0;

const elements = {
    // Màn hình chọn nhân vật
    selectScreen: document.getElementById("character-select-screen"),
    battleScreen: document.getElementById("battle-screen"),
    playerNameInput: document.getElementById("player-name-input"),
    playerNameError: document.getElementById("player-name-error"),
    btnStartGame: document.getElementById("btn-start-game"),
    startGameStatus: document.getElementById("start-game-status"),
    btnExitBattle: document.getElementById("btn-exit-battle"),
    exitBattleDialog: document.getElementById("exit-battle-dialog"),

    // Sân đấu 1v1 - Phe Người chơi
    playerName: document.getElementById("player-name"),
    playerHpFill: document.getElementById("player-hp-fill"),
    playerHpText: document.getElementById("player-hp-text"),
    playerMpFill: document.getElementById("player-mp-fill"),
    playerMpText: document.getElementById("player-mp-text"),
    playerAtk: document.getElementById("player-atk"),
    playerDef: document.getElementById("player-def"),
    playerSkillLevel: document.getElementById("player-skill-level"),
    playerAvatarWrap: document.getElementById("player-avatar-wrap"),
    battleArena: document.getElementById("battle-arena"),
    bossSkillWarning: document.getElementById("boss-skill-warning"),

    // Sân đấu 1v1 - Phe Máy / Boss
    arenaBossBadge: document.getElementById("arena-boss-badge"),
    arenaBotName: document.getElementById("arena-bot-name"),
    arenaBotHpFill: document.getElementById("arena-bot-hp-fill"),
    arenaBotHpText: document.getElementById("arena-bot-hp-text"),
    arenaBotMpFill: document.getElementById("arena-bot-mp-fill"),
    arenaBotMpText: document.getElementById("arena-bot-mp-text"),
    arenaBotAtk: document.getElementById("arena-bot-atk"),
    arenaBotDef: document.getElementById("arena-bot-def"),
    arenaBotPotions: document.getElementById("arena-bot-potions"),
    botAvatarWrap: document.getElementById("bot-avatar-wrap"),
    bossSkillWarningName: document.getElementById("boss-skill-warning-name"),

    // Nút điều khiển chiến đấu
    skillBtnLabel: document.getElementById("skill-btn-label"),
    potionCount: document.getElementById("potion-count"),
    btnAttack: document.getElementById("btn-attack"),
    btnSkill: document.getElementById("btn-skill"),
    btnDefend: document.getElementById("btn-defend"),
    btnHeal: document.getElementById("btn-heal"),
    healAmountLabel: document.getElementById("heal-amount-label"),

    // Popup nâng cấp giữa màn (SB-13)
    upgradeDialog: document.getElementById("upgrade-dialog"),
    upgradeDialogScroll: document.querySelector("#upgrade-dialog .upgrade-dialog-scroll"),
    upgradeClearedStage: document.getElementById("upgrade-cleared-stage"),
    upgradeRewardSummary: document.getElementById("upgrade-reward-summary"),
    upgradeNightmareBonus: document.getElementById("upgrade-nightmare-bonus"),
    upgradePointsRemaining: document.getElementById("upgrade-points-remaining"),
    upgradeSkillPointsRemaining: document.getElementById("upgrade-skill-points-remaining"),
    upgradeHpPreview: document.getElementById("upgrade-hp-preview"),
    upgradeAtkPreview: document.getElementById("upgrade-atk-preview"),
    upgradeDefPreview: document.getElementById("upgrade-def-preview"),
    upgradeMpPreview: document.getElementById("upgrade-mp-preview"),
    upgradeHpAllocated: document.getElementById("upgrade-hp-allocated"),
    upgradeAtkAllocated: document.getElementById("upgrade-atk-allocated"),
    upgradeDefAllocated: document.getElementById("upgrade-def-allocated"),
    upgradeMpAllocated: document.getElementById("upgrade-mp-allocated"),
    upgradeHpMinus: document.getElementById("upgrade-hp-minus"),
    upgradeHpPlus: document.getElementById("upgrade-hp-plus"),
    upgradeAtkMinus: document.getElementById("upgrade-atk-minus"),
    upgradeAtkPlus: document.getElementById("upgrade-atk-plus"),
    upgradeDefMinus: document.getElementById("upgrade-def-minus"),
    upgradeDefPlus: document.getElementById("upgrade-def-plus"),
    upgradeMpMinus: document.getElementById("upgrade-mp-minus"),
    upgradeMpPlus: document.getElementById("upgrade-mp-plus"),
    btnUpgradeSkill: document.getElementById("btn-upgrade-skill"),
    upgradeSkillLevelPreview: document.getElementById("upgrade-skill-level-preview"),
    upgradeSkillHint: document.getElementById("upgrade-skill-hint"),
    upgradeConfirmHint: document.getElementById("upgrade-confirm-hint"),
    upgradeError: document.getElementById("upgrade-error"),
    btnConfirmUpgrade: document.getElementById("btn-confirm-upgrade"),
    btnExitUpgrade: document.getElementById("btn-exit-upgrade"),

    // Popup kết quả Thắng / Thua
    resultDialog: document.getElementById("result-dialog"),
    resultTitle: document.getElementById("result-title"),
    resultMessage: document.getElementById("result-message"),
    resultRecord: document.getElementById("result-record"),
    highestStageCleared: document.getElementById("highest-stage-cleared"),
    leaderboardSaveForm: document.getElementById("leaderboard-save-form"),
    leaderboardPlayerName: document.getElementById("leaderboard-player-name"),
    leaderboardSaveStatus: document.getElementById("leaderboard-save-status"),
    btnSaveRecord: document.getElementById("btn-save-record"),
    btnOpenLeaderboardResult: document.getElementById("btn-open-leaderboard-result"),
    btnReplay: document.getElementById("btn-replay"),
    replayStatus: document.getElementById("replay-status"),
    btnBackSelect: document.getElementById("btn-back-select"),

    // Nút tắt/bật tiếng và thanh âm lượng (SB-67 [FE-4])
    audioControls: document.getElementById("audio-controls"),
    selectAudioSlot: document.getElementById("select-audio-slot"),
    battleTopbarLeft: document.getElementById("battle-topbar-left"),
    btnMute: document.getElementById("btn-mute"),
    volumeSlider: document.getElementById("volume-slider"),
    volumeValue: document.getElementById("volume-value"),
};

const startGameControls = {
    button: elements.btnStartGame,
    status: elements.startGameStatus,
    errorBanner: document.getElementById("start-game-error"),
};
const replayControls = {
    button: elements.btnReplay,
    status: elements.replayStatus,
    errorBanner: document.getElementById("replay-error"),
};

const actionButtons = [
    elements.btnAttack,
    elements.btnSkill,
    elements.btnDefend,
    elements.btnHeal,
].filter(Boolean);

function calcPercent(current, max) {
    if (!max || max <= 0) return 0;
    return Math.max(0, Math.min(100, (current / max) * 100));
}

function getSkillMpCost(state) {
    return (
        state?.player?.skill_mp_cost ??
        state?.skill_mp_cost ??
        DEFAULT_SKILL_MP_COST
    );
}

function getSkillName(charType) {
    return (
        characterCatalog[charType]?.skill?.name ||
        DEFAULT_SKILL_NAMES[charType] ||
        "Kỹ năng"
    );
}

function getPotionCount(state) {
    if (typeof state?.player?.potions === "number") {
        return state.player.potions;
    }
    if (typeof state?.potions === "number") {
        return state.potions;
    }
    if (!elements.potionCount) return 0;
    const parsed = Number.parseInt(elements.potionCount.textContent, 10);
    return Number.isNaN(parsed) ? 0 : parsed;
}

function setActionButtonState(button, { disabled = false, reason = "", hint = "" } = {}) {
    if (!button) return;
    button.disabled = disabled;
    const control = button.parentElement;
    const description = control?.querySelector(".action-lock-reason");
    if (description && description.textContent !== reason) description.textContent = reason;
    if (control) control.title = reason || hint;
}

function setBattleRequestPending(pending) {
    isRequestPending = pending;
    if (elements.btnExitBattle) elements.btnExitBattle.disabled = pending;
}

function updateHealButtonLabel(state, reason) {
    const healAmount = Number(state?.heal_amount);
    const amount = Number.isFinite(healAmount) && healAmount > 0 ? `(+${healAmount} HP)` : "";
    if (elements.healAmountLabel) {
        elements.healAmountLabel.textContent = amount;
        elements.healAmountLabel.hidden = !amount;
    }

    const label = amount ? `Hồi máu +35% HP ${amount}` : "Hồi máu +35% HP";
    elements.btnHeal?.setAttribute("aria-label", reason ? `${label} — ${reason}` : label);
}

function updateActionButtons(state) {
    if (actionButtons.length === 0) return;

    if (isRequestPending || state?.status !== "ongoing") {
        const reason = isRequestPending ? "Đang xử lý lượt" : state ? "Trận đấu đã kết thúc" : "";
        for (const button of actionButtons) {
            setActionButtonState(button, { disabled: true, reason });
        }
        updateHealButtonLabel(state, reason);
        return;
    }

    const missingMp = Math.max(0, getSkillMpCost(state) - (state.player?.mp ?? 0));
    const potions = getPotionCount(state);
    const playerHp = Number(state.player?.hp);
    const maxHp = Number(state.player?.max_hp);
    const isHpFull = Number.isFinite(playerHp) && Number.isFinite(maxHp)
        && maxHp > 0 && playerHp >= maxHp;
    const healDisabledReason = isHpFull
        ? "HP đã đầy"
        : potions <= 0
            ? "Hết bình"
            : "";

    setActionButtonState(elements.btnAttack);
    setActionButtonState(elements.btnDefend);
    setActionButtonState(elements.btnSkill, {
        disabled: missingMp > 0,
        reason: missingMp > 0 ? `Thiếu ${missingMp} MP` : "",
    });
    setActionButtonState(elements.btnHeal, {
        disabled: Boolean(healDisabledReason),
        reason: healDisabledReason,
        hint: state.heal_amount > 0 ? `Hồi tối đa ${state.heal_amount} HP` : "",
    });
    updateHealButtonLabel(state, healDisabledReason);
}

function waitForCombatBeat(milliseconds) {
    if (window.matchMedia?.("(prefers-reduced-motion: reduce)").matches) {
        return Promise.resolve();
    }

    return new Promise((resolve) => window.setTimeout(resolve, milliseconds));
}

// Mỗi lần chạy hiệu ứng rung khi trúng đòn ("hit-shake") thì phát luôn tiếng trúng đòn (SB-67 [FE-5])
function playCombatEffect(target, ...effects) {
    if (!target) return;
    if (effects.includes("hit-shake")) playSound("hit");
    playCombatVisual(target, ...effects);
}

function showFloatingText(target, ...args) {
    if (!target) return;
    renderFloatingText(target, ...args);
}

// Gỡ mọi class hiệu ứng chiến đấu còn sót và hủy timer dọn dẹp của chúng,
// để trận mới / màn chọn nhân vật không bắt đầu với hiệu ứng của trận trước.
function resetCombatEffects() {
    for (const target of [
        elements.playerAvatarWrap,
        elements.botAvatarWrap,
        elements.battleArena,
    ]) {
        if (target) clearCombatEffects(target);
    }
}

const PLAYER_TURN_EFFECTS = {
    attack: "attack-lunge-player",
    defend: "shield-glow",
    heal: "heal-aura",
};
const END_TURN_EFFECT_DELAY_MS = 180;

function playPlayerSkill(player) {
    const type = player?.character_type || selectedCharacterId;
    const kind = Object.hasOwn(DEFAULT_SKILL_NAMES, type) ? type : "warrior";
    return playSkillEffect(
        elements.battleArena, elements.playerAvatarWrap, elements.botAvatarWrap, kind, SKILL_ANIMATION_MS
    );
}

function usesBossSkill(bot, logs, events = []) {
    if (!bot?.is_boss) return false;
    // Paid skills emit a bot MP event. Wrath can cast for free and logs the burst.
    const actionPrefix = bot.name + " ";
    return events.some(({ target, type, amount }) => target === "bot" && type === "mp" && amount < 0)
        || logs.some((message) => {
            if (typeof message !== "string") return false;
            let actionStart = 0;
            if (!message.startsWith(actionPrefix)) {
                if (!message.startsWith(bot.name + ":")) return false;
                const actionIndex = message.indexOf(" " + actionPrefix);
                if (actionIndex === -1) return false;
                actionStart = actionIndex + 1;
            }
            return /^(?:dùng kỹ năng|đầy Nộ tung kỹ năng|tung kỹ năng|bùng nổ kỹ năng)/iu.test(
                message.slice(actionStart + actionPrefix.length)
            );
        });
}

async function playBotAttack(bot, logs, events) {
    if (usesBossSkill(bot, logs, events)) {
        await playSkillEffect(
            elements.battleArena, elements.botAvatarWrap, elements.playerAvatarWrap, "boss", SKILL_ANIMATION_MS
        );
    } else {
        playCombatEffect(elements.botAvatarWrap, "attack-lunge-bot");
        await waitForCombatBeat(ATTACK_ANIMATION_MS);
    }
}

function playDamageEffect(target, text, isCrit, offsetY = 0) {
    playCombatEffect(target, "hit-shake", "damage-flash");
    playCombatEffect(elements.battleArena, "arena-shake");
    showFloatingText(target, text, "damage", { offsetY });
    if (isCrit) {
        showFloatingText(target, "CHÍ MẠNG!", "crit", { offsetX: 12, offsetY: offsetY - 24 });
    }
}

function playCombatEvent(event, target, offsetY) {
    const { amount, type } = event;
    if (amount === 0) return;
    const sign = amount > 0 ? "+" : "";

    switch (type) {
        case "damage":
            playDamageEffect(target, `-${amount}`, event.is_crit, offsetY);
            break;
        case "burn":
            playDamageEffect(target, `-${amount} Thiêu đốt`, false, offsetY);
            break;
        case "recoil":
            playDamageEffect(target, `-${amount} Phản đòn`, false, offsetY);
            break;
        case "heal":
            playCombatEffect(target, "heal-aura");
            showFloatingText(target, `+${amount} HP`, "heal", { offsetY });
            break;
        case "mp":
            showFloatingText(target, `${sign}${amount} MP`, "mana", { offsetY });
            break;
        case "shield":
            playCombatEffect(target, "shield-glow");
            showFloatingText(target, `${sign}${amount} Khiên`, "mana", { offsetY });
            break;
        case "defend":
            playCombatEffect(target, "shield-glow");
            break;
    }
}

function applyFallbackHudEvent(fighter, { type, amount }) {
    switch (type) {
        case "damage":
        case "burn":
        case "recoil":
            fighter.hp = Math.max(0, fighter.hp - amount);
            break;
        case "heal":
            fighter.hp = Math.min(fighter.max_hp, fighter.hp + amount);
            break;
        case "mp":
            fighter.mp = Math.max(0, Math.min(fighter.max_mp, fighter.mp + amount));
            break;
    }
}

async function playTurnEffects(action, previousState, nextState) {
    const events = nextState.events;
    const phases = nextState.hud_phases ?? {};
    const playerEvents = Array.isArray(events) ? events.filter(({ phase }) => phase === "player") : [];
    const playerMpEvents = playerEvents.filter(({ target, type }) => target === "player" && type === "mp");
    const playerMpChange = playerMpEvents.reduce((total, { amount }) => total + amount, 0);
    const playerAtStart = {
        ...previousState.player,
        mp: phases.player?.player.mp ?? (
            Array.isArray(events) ? previousState.player.mp + playerMpChange : nextState.player.mp
        ),
        potions: phases.player?.player.potions ?? nextState.player.potions,
    };
    renderPlayerCombatHud(previousState, playerAtStart);

    if (!Array.isArray(events)) {
        await playLegacyTurnEffects(action, previousState, nextState, playerAtStart);
        return;
    }

    const targets = { player: elements.playerAvatarWrap, bot: elements.botAvatarWrap };
    const labels = { player: 0, bot: 0 };
    let hud = { player: { ...previousState.player }, bot: { ...previousState.bot } };
    const playEvent = (event) => {
        const offsetY = (labels[event.target] % 3) * 28;
        playCombatEvent(event, targets[event.target], offsetY);
        if (event.amount !== 0 && event.type !== "defend") labels[event.target] += 1;
    };
    const renderPhase = (phaseEvents, snapshot) => {
        for (const event of phaseEvents) {
            if (!playerMpEvents.includes(event)) playEvent(event);
            if (!snapshot) applyFallbackHudEvent(hud[event.target], event);
        }
        if (snapshot) hud = { player: { ...snapshot.player }, bot: { ...snapshot.bot } };
        renderCombatHud(previousState, hud);
    };

    if (action === "attack") {
        playCombatEffect(elements.playerAvatarWrap, PLAYER_TURN_EFFECTS.attack);
    }
    for (const event of playerMpEvents) playEvent(event);
    if (action === "skill") {
        await playPlayerSkill(previousState.player);
    } else if (action === "attack") {
        await waitForCombatBeat(ATTACK_ANIMATION_MS);
    }
    hud.player.potions = playerAtStart.potions;
    renderPhase(playerEvents, phases.player);

    const botEvents = events.filter(({ phase }) => phase === "bot");
    // Thiêu đốt có thể kết liễu mục tiêu trước khi Máy phản công.
    const burnEvents = events.filter(({ phase, type }) => phase === "end_turn" && type === "burn");
    if (burnEvents.length > 0 || phases.before_bot) {
        await waitForCombatBeat(END_TURN_EFFECT_DELAY_MS);
        renderPhase(burnEvents, phases.before_bot ?? (phases.player && !phases.bot ? nextState : null));
    }

    if (botEvents.length > 0 || phases.bot) {
        await waitForCombatBeat(BOT_COUNTER_DELAY_MS);
        if (botEvents.some(({ target, type }) => target === "player" && type === "damage")) {
            await playBotAttack(previousState.bot, nextState.logs ?? [], botEvents);
        }
        renderPhase(botEvents, phases.bot);
    }

    const regeneration = events.filter(({ phase, type }) => phase === "end_turn" && type !== "burn");
    if (regeneration.length > 0) {
        await waitForCombatBeat(END_TURN_EFFECT_DELAY_MS);
        renderPhase(regeneration, nextState);
    }
}

function hasLegacyCriticalHit(logs, name) {
    return logs.some((message) => {
        if (typeof message !== "string") return false;
        const prefix = name ? `${name} ` : "";
        if (!message.startsWith(prefix)) return false;
        const detail = message.slice(prefix.length);
        return /(?:chí mạng|\bcritical\b|\bcrit\b)/iu.test(detail)
            && !/vô hiệu hóa chí mạng/iu.test(detail);
    });
}

async function playLegacyTurnEffects(action, previousState, nextState, playerAtStart) {
    const playerEffect = PLAYER_TURN_EFFECTS[action];
    if (playerEffect) playCombatEffect(elements.playerAvatarWrap, playerEffect);

    const botHpLost = (previousState.bot?.hp ?? 0) - (nextState.bot?.hp ?? 0);
    const playerHpLost = (previousState.player?.hp ?? 0) - (nextState.player?.hp ?? 0);
    const botHpGained = (nextState.bot?.hp ?? 0) - (previousState.bot?.hp ?? 0);
    const playerHpGained = (nextState.player?.hp ?? 0) - (previousState.player?.hp ?? 0);
    const playerMpChange =
        (nextState.player?.mp ?? previousState.player?.mp ?? 0) -
        (previousState.player?.mp ?? 0);
    const logs = Array.isArray(nextState.logs) ? nextState.logs : [];
    const botName = nextState.bot?.name;
    const playerName = nextState.player?.name ?? previousState.player?.name;
    const playerCrit = hasLegacyCriticalHit(logs, playerName);
    const botCrit = hasLegacyCriticalHit(logs, botName);
    const botAttacked = Boolean(
        botName &&
        logs.some(
            (message) =>
                typeof message === "string" &&
                message.includes(botName) &&
                /(đánh thường|dùng kỹ năng|tung kỹ năng|bùng nổ kỹ năng)/iu.test(message)
        )
    );

    if (playerHpGained > 0) {
        showFloatingText(elements.playerAvatarWrap, `+${playerHpGained} HP`, "heal");
    }
    if (playerMpChange > 0) {
        showFloatingText(
            elements.playerAvatarWrap,
            `+${playerMpChange} MP`,
            "mana",
            { offsetY: 28 }
        );
    } else if (playerMpChange < 0) {
        showFloatingText(
            elements.playerAvatarWrap,
            `${playerMpChange} MP`,
            "mana",
            { offsetY: 28 }
        );
    }
    if (botHpGained > 0) {
        showFloatingText(elements.botAvatarWrap, `+${botHpGained} HP`, "heal");
    }

    if (action === "skill") {
        await playPlayerSkill(previousState.player);
    } else {
        await waitForCombatBeat(ATTACK_ANIMATION_MS);
    }
    if (botHpLost > 0) {
        playDamageEffect(elements.botAvatarWrap, `-${botHpLost}`, playerCrit);
    }
    renderCombatHud(previousState, { player: playerAtStart, bot: nextState.bot });

    if (!botAttacked) {
        if (playerHpLost > 0) {
            playDamageEffect(elements.playerAvatarWrap, `-${playerHpLost}`, botCrit);
        }
        return;
    }

    await waitForCombatBeat(BOT_COUNTER_DELAY_MS);
    await playBotAttack(previousState.bot, logs);

    if (playerHpLost > 0) {
        playDamageEffect(elements.playerAvatarWrap, `-${playerHpLost}`, botCrit);
    }
}

function syncPlayerAvatar(charType) {
    if (!elements.playerAvatarWrap) return;
    // BUG-C4: dùng SVG chiến đấu riêng (ID battle-player-*) thay vì clone SVG màn chọn nhân vật
    const markup = getPlayerAvatarSvg(charType);

    // Chỉ thay SVG để giữ các phần tử hiệu ứng chiến đấu trong cùng khung.
    const currentSvg = elements.playerAvatarWrap.querySelector(":scope > svg");
    if (currentSvg) {
        currentSvg.outerHTML = markup;
    } else {
        elements.playerAvatarWrap.insertAdjacentHTML("afterbegin", markup);
    }
}

function renderFighterBars(fighter, nameEl, hpFillEl, hpTextEl, mpFillEl, mpTextEl) {
    if (!fighter) return;

    if (nameEl) nameEl.textContent = fighter.name;

    const hpPercent = calcPercent(fighter.hp, fighter.max_hp);
    if (hpFillEl) hpFillEl.style.width = `${hpPercent}%`;
    if (hpTextEl) hpTextEl.textContent = `${fighter.hp} / ${fighter.max_hp} HP`;

    const mpPercent = calcPercent(fighter.mp, fighter.max_mp);
    if (mpFillEl) mpFillEl.style.width = `${mpPercent}%`;
    if (mpTextEl) mpTextEl.textContent = `${fighter.mp} / ${fighter.max_mp} MP`;
}

function getBossSkillTurnsUntil(state) {
    if (!state || typeof state !== "object") return null;

    const candidates = [
        state.boss_turns_until_skill,
        state.bot?.boss_turns_until_skill,
        state.bot?.turns_until_skill,
        state.turns_until_skill,
        state.boss?.boss_turns_until_skill,
        state.bossSkill?.turnsUntilSkill,
        state.telegraph?.boss_turns_until_skill,
    ];

    for (const value of candidates) {
        if (value === null || value === undefined || value === "") continue;
        const parsed = Number(value);
        if (Number.isFinite(parsed)) return parsed;
    }

    return null;
}

function renderBossSkillWarning(state) {
    const warning = elements.bossSkillWarning;
    if (!warning) return;

    const skillName = state?.bot?.signature_skill?.name;
    if (elements.bossSkillWarningName) {
        elements.bossSkillWarningName.textContent = skillName || "CHIÊU CUỐI";
    }

    const turns = getBossSkillTurnsUntil(state);
    const shouldShow = Boolean(state?.status === "ongoing" && state?.bot?.is_boss && turns === 1);
    warning.hidden = !shouldShow;
    warning.classList.toggle("is-active", shouldShow);
    warning.setAttribute("aria-hidden", String(!shouldShow));
}

function renderPlayerCombatHud(state, player = state.player) {
    renderFighterBars(
        player,
        elements.playerName,
        elements.playerHpFill,
        elements.playerHpText,
        elements.playerMpFill,
        elements.playerMpText
    );
    if (elements.potionCount) {
        const potions = player?.potions ?? state.potions;
        if (typeof potions === "number") elements.potionCount.textContent = String(potions);
    }
}

function renderCombatHud(state, fighters = state) {
    const player = state.player && { ...state.player, ...fighters.player };
    const bot = state.bot && { ...state.bot, ...fighters.bot };
    renderPlayerCombatHud(state, player);
    renderEnemyAndStageHUD({ ...state, bot });
    renderFighterBars(
        bot && { ...bot, name: getBossDisplayName(bot) },
        elements.arenaBotName,
        elements.arenaBotHpFill,
        elements.arenaBotHpText,
        elements.arenaBotMpFill,
        elements.arenaBotMpText
    );
    if (elements.arenaBotPotions && bot) {
        elements.arenaBotPotions.textContent = String(bot.potions ?? 0);
    }
    renderBattleStatusEffects(fighters);
}

// Tiêu đề tab lúc ở màn chọn nhân vật (lấy từ <title> trong index.html)
const SELECT_SCREEN_TITLE = document.title;

function updateDocumentTitle(state) {
    const stage = Number(state?.stage);
    document.title = Number.isFinite(stage) && stage >= 1
        ? `Stick-Battle - Màn ${stage}`
        : SELECT_SCREEN_TITLE;
}

function renderBattleState(state) {
    if (!state) return;

    updateDocumentTitle(state);

    // 1. Cập nhật HUD số màn & HUD địch góc trên
    renderCombatHud(state);
    renderBossPresentation(state, elements.botAvatarWrap);
    renderNormalEnemyAvatar(state.bot, elements.botAvatarWrap);
    renderBossSkillWarning(state);

    // 2. Cập nhật Phe Người chơi trên sân đấu 1v1
    const player = state.player;
    if (player) {
        const ownedRelics = Array.isArray(player.relics)
            ? player.relics.map((relic) => {
                if (typeof relic !== "string") return relic;
                return relicCatalog.get(relic) || { id: relic, name: relic };
            })
            : [];
        renderOwnedRelics(ownedRelics);

        if (elements.playerAtk) elements.playerAtk.textContent = String(player.atk ?? 0);
        if (elements.playerDef) elements.playerDef.textContent = String(player.def_ ?? 0);

        const skillLevel = player.skill_level ?? 1;
        if (elements.playerSkillLevel) {
            elements.playerSkillLevel.textContent = String(skillLevel);
        }

        const charType = player.character_type || selectedCharacterId || "warrior";
        const skillName = getSkillName(charType);
        const skillCost = getSkillMpCost(state);
        if (elements.skillBtnLabel) {
            elements.skillBtnLabel.textContent = `${skillName} Lv.${skillLevel} · ${skillCost} MP`;
        }
    }

    // 3. Cập nhật Phe Máy / Boss trên sân đấu 1v1
    const bot = state.bot;
    if (bot) {
        const isBoss = Boolean(bot.is_boss);
        elements.arenaBossBadge?.classList.toggle("hidden", !isBoss);

        if (elements.arenaBotAtk) elements.arenaBotAtk.textContent = String(bot.atk ?? 0);
        if (elements.arenaBotDef) elements.arenaBotDef.textContent = String(bot.def_ ?? 0);
    }
}

// Tính fallback điểm thưởng khớp với stage_generator.py nếu response không kèm reward
function buildStageReward(state) {
    if (state?.reward) {
        return state.reward;
    }
    const stage = state?.stage ?? 1;
    const isBoss = stage % 3 === 0;
    const hp = state?.player?.hp ?? 0;
    const maxHp = state?.player?.max_hp ?? 1;
    const hasHighHpBonus = hp * 10 > maxHp * 7;
    const basePotential = isBoss ? 5 : 3;
    const hpBonus = hasHighHpBonus ? 1 : 0;
    const nightmareBonus = isBoss && state?.difficulty === "nightmare" ? 1 : 0;

    return {
        stage,
        is_boss: isBoss,
        base_potential_points: basePotential,
        hp_bonus_potential_points: hpBonus,
        difficulty_bonus_potential_points: nightmareBonus,
        potential_points: basePotential + hpBonus + nightmareBonus,
        skill_points: isBoss ? 1 : 0,
        has_high_hp_bonus: hasHighHpBonus,
    };
}

function getSpentPotentialPoints() {
    return upgradeState.hp + upgradeState.atk + upgradeState.def + upgradeState.mp;
}

function getUpgradeConfirmationHint(reward, remainingPotential) {
    const hints = [];
    if (Array.isArray(reward.relic_choices) && reward.relic_choices.length > 0 && !getSelectedRelicId()) {
        hints.push("Hãy chọn 1 Cổ vật trước khi tiếp tục");
    }
    if (remainingPotential > 0) {
        hints.push(`Còn ${remainingPotential} Điểm Tiềm Năng chưa phân bổ. Hãy cộng hết điểm trước khi xác nhận.`);
    } else if (reward.skill_points > 0 && !upgradeState.upgradeSkill) {
        hints.push("Hãy nâng cấp Kỹ năng trước khi xác nhận.");
    }
    return hints.join("\n");
}

function formatStatPreview(baseValue, points, gainPerPoint) {
    const added = points * gainPerPoint;
    if (added <= 0) return `${baseValue}`;
    return `${baseValue} → ${baseValue + added} (+${added})`;
}

function renderUpgradeDialog() {
    const player = currentBattleState?.player;
    const reward = upgradeState.reward;
    if (!player || !reward) return;

    const spent = getSpentPotentialPoints();
    const remainingPotential = Math.max(0, reward.potential_points - spent);
    const hasSkillPoint = reward.skill_points >= 1;
    const remainingSkill = hasSkillPoint ? (upgradeState.upgradeSkill ? 0 : 1) : 0;
    const currentSkillLevel = player.skill_level ?? 1;

    if (elements.upgradeClearedStage) {
        elements.upgradeClearedStage.textContent = String(reward.stage);
    }

    if (elements.upgradeRewardSummary) {
        const parts = [
            reward.is_boss
                ? `Hạ gục BOSS (+${reward.base_potential_points} Tiềm Năng, +${reward.skill_points} Kỹ Năng)`
                : `Vượt màn thường (+${reward.base_potential_points} Tiềm Năng)`,
        ];
        if (reward.has_high_hp_bonus) {
            parts.push(`Thưởng còn >70% HP (+${reward.hp_bonus_potential_points} Tiềm Năng)`);
        }
        elements.upgradeRewardSummary.textContent = parts.join(" · ");
    }
    if (elements.upgradeNightmareBonus) {
        const nightmareBonus = reward.difficulty_bonus_potential_points ??
            (reward.is_boss && currentBattleState?.difficulty === "nightmare" ? 1 : 0);
        elements.upgradeNightmareBonus.textContent =
            nightmareBonus > 0 ? `+${nightmareBonus} thưởng Ác Mộng (Điểm Tiềm Năng)` : "";
        elements.upgradeNightmareBonus.classList.toggle("hidden", !(nightmareBonus > 0));
    }

    if (elements.upgradePointsRemaining) {
        elements.upgradePointsRemaining.textContent = String(remainingPotential);
    }
    if (elements.upgradeSkillPointsRemaining) {
        elements.upgradeSkillPointsRemaining.textContent = String(remainingSkill);
    }

    // Hiển thị số điểm đã phân bổ & chỉ số dự kiến
    if (elements.upgradeHpAllocated) elements.upgradeHpAllocated.textContent = String(upgradeState.hp);
    if (elements.upgradeAtkAllocated) elements.upgradeAtkAllocated.textContent = String(upgradeState.atk);
    if (elements.upgradeDefAllocated) elements.upgradeDefAllocated.textContent = String(upgradeState.def);
    if (elements.upgradeMpAllocated) elements.upgradeMpAllocated.textContent = String(upgradeState.mp);

    if (elements.upgradeHpPreview) {
        elements.upgradeHpPreview.textContent = formatStatPreview(
            player.max_hp,
            upgradeState.hp,
            STAT_GAIN_PER_POINT.hp
        );
    }
    if (elements.upgradeAtkPreview) {
        elements.upgradeAtkPreview.textContent = formatStatPreview(
            player.atk,
            upgradeState.atk,
            STAT_GAIN_PER_POINT.atk
        );
    }
    if (elements.upgradeDefPreview) {
        elements.upgradeDefPreview.textContent = formatStatPreview(
            player.def_,
            upgradeState.def,
            STAT_GAIN_PER_POINT.def
        );
    }
    if (elements.upgradeMpPreview) {
        elements.upgradeMpPreview.textContent = formatStatPreview(
            player.max_mp,
            upgradeState.mp,
            STAT_GAIN_PER_POINT.mp
        );
    }

    // Khóa/mở các nút + / -
    const lockAll = isRequestPending;
    if (elements.upgradeHpMinus) elements.upgradeHpMinus.disabled = lockAll || upgradeState.hp <= 0;
    if (elements.upgradeAtkMinus) elements.upgradeAtkMinus.disabled = lockAll || upgradeState.atk <= 0;
    if (elements.upgradeDefMinus) elements.upgradeDefMinus.disabled = lockAll || upgradeState.def <= 0;
    if (elements.upgradeMpMinus) elements.upgradeMpMinus.disabled = lockAll || upgradeState.mp <= 0;

    const noMorePoints = lockAll || remainingPotential <= 0;
    if (elements.upgradeHpPlus) elements.upgradeHpPlus.disabled = noMorePoints;
    if (elements.upgradeAtkPlus) elements.upgradeAtkPlus.disabled = noMorePoints;
    if (elements.upgradeDefPlus) elements.upgradeDefPlus.disabled = noMorePoints;
    if (elements.upgradeMpPlus) elements.upgradeMpPlus.disabled = noMorePoints;

    // Nút Nâng cấp Skill (chỉ bật khi có Điểm Kỹ Năng từ Boss)
    if (elements.upgradeSkillLevelPreview) {
        elements.upgradeSkillLevelPreview.textContent = `Lv.${currentSkillLevel} → Lv.${currentSkillLevel + 1}`;
    }
    if (elements.btnUpgradeSkill) {
        elements.btnUpgradeSkill.disabled = lockAll || !hasSkillPoint;
        elements.btnUpgradeSkill.classList.toggle("is-selected", upgradeState.upgradeSkill);
        elements.btnUpgradeSkill.setAttribute("aria-pressed", String(upgradeState.upgradeSkill));
    }
    if (elements.upgradeSkillHint) {
        if (!hasSkillPoint) {
            elements.upgradeSkillHint.textContent =
                "Chỉ mở khóa khi đánh bại Boss (Màn 3, 6, 9...).";
        } else if (upgradeState.upgradeSkill) {
            elements.upgradeSkillHint.textContent =
                `Đã chọn nâng cấp Kỹ năng lên Lv.${currentSkillLevel + 1}! (Bấm lại để bỏ chọn)`;
        } else {
            elements.upgradeSkillHint.textContent =
                "Bạn có 1 Điểm Kỹ Năng từ Boss — bấm nút trên để nâng cấp Skill!";
        }
    }

    const confirmationHint = getUpgradeConfirmationHint(reward, remainingPotential);
    if (elements.btnConfirmUpgrade) {
        elements.btnConfirmUpgrade.disabled = lockAll || Boolean(confirmationHint);
    }
    if (elements.upgradeConfirmHint) {
        elements.upgradeConfirmHint.textContent = confirmationHint;
        elements.upgradeConfirmHint.classList.toggle("hidden", !confirmationHint);
    }
}

function openUpgradeDialog(state) {
    if (!elements.upgradeDialog) {
        showResultPopup("player_win", state);
        return;
    }

    const reward = buildStageReward(state);
    if (Array.isArray(reward.relic_choices)) {
        for (const relic of reward.relic_choices) {
            if (typeof relic?.id === "string" && typeof relic.name === "string") {
                relicCatalog.set(relic.id, relic);
            }
        }
    }
    renderRelicChoices(reward.relic_choices);

    upgradeState = {
        reward,
        hp: 0,
        atk: 0,
        def: 0,
        mp: 0,
        upgradeSkill: false,
    };

    if (elements.upgradeError) {
        elements.upgradeError.textContent = "";
        elements.upgradeError.classList.add("hidden");
    }

    renderUpgradeDialog();

    if (!elements.upgradeDialog.open) {
        elements.upgradeDialog.showModal();
        if (elements.upgradeDialogScroll) elements.upgradeDialogScroll.scrollTop = 0;
        // Vượt màn: phát tiếng thắng (SB-67 [FE-5])
        playSound("win");
    }
}

function adjustUpgradeStat(statKey, delta) {
    if (isRequestPending || !upgradeState.reward) return;

    const current = upgradeState[statKey];
    const remaining = upgradeState.reward.potential_points - getSpentPotentialPoints();

    if (delta > 0 && remaining <= 0) return;
    if (delta < 0 && current <= 0) return;

    upgradeState[statKey] = current + delta;
    renderUpgradeDialog();
}

async function handleConfirmUpgrade() {
    if (isRequestPending || !currentBattleId || !upgradeState.reward) return;

    const remainingPotential =
        upgradeState.reward.potential_points - getSpentPotentialPoints();
    if (getUpgradeConfirmationHint(upgradeState.reward, remainingPotential)) {
        renderUpgradeDialog();
        return;
    }

    const controller = new AbortController();
    pendingBattleUpgrade = controller;
    setBattleRequestPending(true);
    if (elements.upgradeError) {
        elements.upgradeError.textContent = "";
        elements.upgradeError.classList.add("hidden");
    }
    renderUpgradeDialog();

    try {
        const nextStageState = await upgradeBattle({
            battle_id: currentBattleId,
            hp_points: upgradeState.hp,
            atk_points: upgradeState.atk,
            def_points: upgradeState.def,
            mp_points: upgradeState.mp,
            upgrade_skill: upgradeState.upgradeSkill,
            selected_relic_id: getSelectedRelicId() ?? undefined,
        }, controller.signal);

        if (controller.signal.aborted) return;

        currentBattleState = nextStageState;
        // Nâng cấp xong, sang màn mới: phát tiếng nâng cấp (SB-67 [FE-5])
        playSound("upgrade");
        if (elements.upgradeDialog?.open) {
            elements.upgradeDialog.close();
        }

        renderBattleState(nextStageState);
        renderBattleLogs(nextStageState.logs, nextStageState);
    } catch (error) {
        if (controller.signal.aborted) return;
        console.error("Lỗi khi nâng cấp và sang màn tiếp theo:", error);
        if (elements.upgradeError) {
            elements.upgradeError.textContent = getErrorText(error);
            elements.upgradeError.classList.remove("hidden");
        }
    } finally {
        if (pendingBattleUpgrade === controller) {
            pendingBattleUpgrade = null;
            setBattleRequestPending(false);
            if (elements.upgradeDialog?.open) {
                renderUpgradeDialog();
            }
            updateActionButtons(currentBattleState);
        }
    }
}

const HIGHEST_STAGE_STORAGE_KEY = "stick_battle_highest_stage_cleared";

function resolveHighestStageCleared(state) {
    const currentStage = state?.stage ?? 1;
    const clearedThisRun = Math.max(0, currentStage - 1);

    const backendHighest =
        typeof state?.highest_stage_cleared === "number"
            ? state.highest_stage_cleared
            : null;

    let previousHighest = 0;
    try {
        const saved = Number.parseInt(
            globalThis.localStorage.getItem(HIGHEST_STAGE_STORAGE_KEY) || "0",
            10
        );
        previousHighest = Number.isNaN(saved) ? 0 : saved;
    } catch {
        // Dùng 0 khi không đọc được kỷ lục đã lưu.
    }

    const highest = Math.max(previousHighest, backendHighest ?? clearedThisRun);
    try {
        globalThis.localStorage.setItem(HIGHEST_STAGE_STORAGE_KEY, String(highest));
    } catch {
        // Vẫn hiển thị kỷ lục đã tính khi không ghi được.
    }
    return { clearedThisRun, highest };
}

function showResultPopup(status, state = currentBattleState) {
    if (!elements.resultDialog) return;

    const isWin = status === "player_win";
    const currentStage = state?.stage ?? 1;
    const { clearedThisRun, highest } = resolveHighestStageCleared(state);

    const backendStats = state?.stats ?? state?.run_stats ?? state?.runStats ?? {};
    const summaryStats = {
        stagesCleared:
            backendStats.stagesCleared ??
            backendStats.stages_cleared ??
            backendStats.highest_stage_cleared ??
            state?.highest_stage_cleared ??
            runStats.stagesCleared ??
            clearedThisRun,
        bossesDefeated:
            backendStats.bossesDefeated ??
            backendStats.bosses_defeated ??
            runStats.bossesDefeated,
        totalDamageDealt:
            backendStats.totalDamageDealt ??
            backendStats.total_damage_dealt ??
            runStats.totalDamageDealt,
        totalHpHealed:
            backendStats.totalHpHealed ??
            backendStats.total_hp_healed ??
            runStats.totalHpHealed,
        totalTurns:
            backendStats.totalTurns ??
            backendStats.total_turns ??
            state?.turn_count ??
            runStats.totalTurns,
    };
    renderRunSummary(summaryStats);

    elements.resultDialog.classList.toggle("is-win", isWin);
    elements.resultDialog.classList.toggle("is-lose", !isWin);

    if (elements.resultTitle) {
        elements.resultTitle.textContent = isWin ? "CHIẾN THẮNG!" : "THẤT BẠI!";
    }
    if (elements.resultMessage) {
        elements.resultMessage.textContent = isWin
            ? `Bạn đã hạ gục đối thủ ở Màn ${currentStage}!`
            : `Bạn đã gục ngã tại Màn ${currentStage} (vượt qua ${clearedThisRun} màn).`;
    }
    if (elements.resultRecord) {
        elements.resultRecord.classList.toggle("hidden", isWin);
    }
    if (elements.highestStageCleared && !isWin) {
        elements.highestStageCleared.textContent = String(highest);
    }

    if (!elements.resultDialog.open) {
        elements.resultDialog.showModal();
        // Hiện popup kết quả: phát tiếng thắng hoặc thua (SB-67 [FE-5])
        playSound(isWin ? "win" : "lose");
        // Thua (bot_win) = kết thúc lượt chơi: tự lưu kết quả lên bảng xếp hạng
        if (status === "bot_win") {
            saveLeaderboardEntry();
        }
    }
}

function setLeaderboardNavigationDisabled(disabled) {
    const lockReplay = disabled || Boolean(pendingBattleStart);
    if (elements.btnReplay) {
        elements.btnReplay.disabled = lockReplay;
    }
    if (elements.btnBackSelect) {
        elements.btnBackSelect.disabled = disabled;
    }
    // Khóa nút xem Top 10 khi đang lưu để không đọc bảng cũ thiếu lượt vừa chơi
    if (elements.btnOpenLeaderboardResult) {
        elements.btnOpenLeaderboardResult.disabled = disabled;
    }
    const retryReplayButton = elements.replayError?.querySelector("[data-retry-start]");
    if (retryReplayButton) {
        retryReplayButton.disabled = lockReplay;
    }
}

function resetLeaderboardSaveForm(playerName = "") {
    leaderboardRunToken += 1;
    isLeaderboardSubmitting = false;
    hasSavedLeaderboardEntry = false;
    setLeaderboardNavigationDisabled(false);
    if (elements.leaderboardPlayerName) {
        elements.leaderboardPlayerName.value = playerName.slice(0, 20);
        elements.leaderboardPlayerName.disabled = false;
    }
    if (elements.btnSaveRecord) {
        elements.btnSaveRecord.disabled = false;
        elements.btnSaveRecord.textContent = "Thử lưu lại";
        elements.btnSaveRecord.classList.add("hidden");
    }
    if (elements.leaderboardSaveStatus) {
        elements.leaderboardSaveStatus.textContent = "";
        elements.leaderboardSaveStatus.classList.remove("is-success", "is-loading");
    }
}

function handleSaveLeaderboard(event) {
    event.preventDefault();
    return saveLeaderboardEntry();
}

// Tự động lưu kỷ lục khi Game Over; nút "Thử lại" chỉ hiện khi lưu thất bại.
async function saveLeaderboardEntry() {
    if (isLeaderboardSubmitting || hasSavedLeaderboardEntry || pendingBattleStart) return;

    const playerName = (
        elements.leaderboardPlayerName?.value ||
        currentBattleState?.player?.name ||
        elements.playerNameInput?.value ||
        ""
    ).trim().slice(0, PLAYER_NAME_MAX_LENGTH);
    if (!playerName) {
        if (elements.leaderboardSaveStatus) {
            elements.leaderboardSaveStatus.textContent =
                "Không tìm thấy tên người chơi để lưu kỷ lục.";
            elements.leaderboardSaveStatus.classList.remove("is-success", "is-loading");
        }
        return;
    }

    if (!currentBattleState) {
        if (elements.leaderboardSaveStatus) {
            elements.leaderboardSaveStatus.textContent =
                "Không tìm thấy dữ liệu lượt chơi để lưu.";
            elements.leaderboardSaveStatus.classList.remove("is-success", "is-loading");
        }
        return;
    }

    const runToken = leaderboardRunToken;
    isLeaderboardSubmitting = true;
    setLeaderboardNavigationDisabled(true);
    if (elements.btnSaveRecord) {
        elements.btnSaveRecord.disabled = true;
        elements.btnSaveRecord.classList.add("hidden");
    }
    if (elements.leaderboardPlayerName) {
        elements.leaderboardPlayerName.disabled = true;
    }
    if (elements.leaderboardSaveStatus) {
        elements.leaderboardSaveStatus.textContent = "Đang tự động lưu kết quả...";
        elements.leaderboardSaveStatus.classList.remove("is-success");
        elements.leaderboardSaveStatus.classList.add("is-loading");
    }

    const state = currentBattleState;
    const backendStats = state.stats ?? state.run_stats ?? state.runStats ?? {};
    const stats = {
        total_damage_dealt:
            backendStats.total_damage_dealt ??
            backendStats.totalDamageDealt ??
            runStats.totalDamageDealt,
        total_damage_taken:
            backendStats.total_damage_taken ??
            backendStats.totalDamageTaken ??
            runStats.totalDamageTaken,
        total_hp_healed:
            backendStats.total_hp_healed ??
            backendStats.totalHpHealed ??
            runStats.totalHpHealed,
        bosses_defeated:
            backendStats.bosses_defeated ??
            backendStats.bossesDefeated ??
            runStats.bossesDefeated,
        total_turns:
            backendStats.total_turns ??
            backendStats.totalTurns ??
            state.turn_count ??
            runStats.totalTurns,
    };

    try {
        const battleId = currentBattleId || state.battle_id || undefined;
        const response = await submitLeaderboard({
            battle_id: battleId,
            player_name: playerName,
            character_type:
                state.player?.character_type ?? selectedCharacterId ?? "warrior",
            difficulty: state.difficulty ?? "normal",
            highest_stage_cleared:
                backendStats.highest_stage_cleared ??
                backendStats.highestStageCleared ??
                state.highest_stage_cleared ??
                runStats.stagesCleared,
            stats,
        });

        if (runToken !== leaderboardRunToken) return;

        hasSavedLeaderboardEntry = true;
        const rank = Number(response?.rank);
        const successMessage =
            Number.isInteger(rank) && rank > 0
                ? `Đã lưu kỷ lục thành công! Bạn đạt hạng #${rank}.`
                : "Đã lưu kỷ lục thành công! Chưa có thông tin thứ hạng.";
        if (elements.leaderboardSaveStatus) {
            elements.leaderboardSaveStatus.textContent = successMessage;
            elements.leaderboardSaveStatus.classList.remove("is-loading");
            elements.leaderboardSaveStatus.classList.add("is-success");
        }
        if (elements.btnSaveRecord) {
            elements.btnSaveRecord.classList.add("hidden");
        }
    } catch (error) {
        if (runToken !== leaderboardRunToken) return;

        if (elements.leaderboardSaveStatus) {
            elements.leaderboardSaveStatus.textContent =
                `Không thể lưu kỷ lục: ${getErrorText(error)}`;
            elements.leaderboardSaveStatus.classList.remove("is-success", "is-loading");
        }
        if (elements.btnSaveRecord) {
            elements.btnSaveRecord.disabled = false;
            elements.btnSaveRecord.textContent = "Thử lưu lại";
            elements.btnSaveRecord.classList.remove("hidden");
        }
        if (elements.leaderboardPlayerName) {
            elements.leaderboardPlayerName.disabled = false;
        }
    } finally {
        if (runToken === leaderboardRunToken) {
            isLeaderboardSubmitting = false;
            setLeaderboardNavigationDisabled(false);
        }
    }
}

function getErrorText(error) {
    if (error instanceof TypeError) {
        return "Không kết nối được máy chủ. Hãy kiểm tra backend đã chạy chưa.";
    }
    return error?.message || "Đã xảy ra lỗi không xác định.";
}

function setBattleStartError(banner, message = "") {
    if (!banner) return;
    banner.classList.toggle("hidden", !message);
    banner.querySelector(".battle-start-error-message").textContent = message;
}

const PLAYER_NAME_STORAGE_KEY = "stick_battle_player_name";
const PLAYER_NAME_MAX_LENGTH = 20;
const DEFAULT_PLAYER_NAME = "Stickman";
const PLAYER_NAME_REQUIRED_MESSAGE = "Vui lòng nhập tên người chơi trước khi vào trận.";

// Lưu tên để lần mở trang sau tự điền lại. Bọc try/catch vì trình duyệt có thể chặn localStorage (Private Mode).
function savePlayerName(name) {
    try {
        globalThis.localStorage.setItem(PLAYER_NAME_STORAGE_KEY, name);
    } catch {
        // Không ghi được thì lần sau người chơi nhập lại tên.
    }
}

// Điền sẵn tên đã lưu vào ô tên (bỏ qua nếu trống hoặc là tên mặc định cũ "Stickman").
function restoreSavedPlayerName() {
    const input = elements.playerNameInput;
    if (!input || input.value.trim()) return;
    try {
        const saved = globalThis.localStorage.getItem(PLAYER_NAME_STORAGE_KEY)?.trim() ?? "";
        if (saved && saved !== DEFAULT_PLAYER_NAME) {
            input.value = saved.slice(0, PLAYER_NAME_MAX_LENGTH);
        }
    } catch {
        // Không đọc được thì để trống ô tên.
    }
}

// Thiếu tên: hiện lỗi inline rồi đưa con trỏ về ô tên.
// Màn chọn tướng dùng banner ngay dưới ô tên; popup Chơi lại dùng banner riêng của nó.
function showPlayerNameRequiredError(errorBanner) {
    const banner =
        errorBanner === startGameControls.errorBanner
            ? elements.playerNameError ?? errorBanner
            : errorBanner;
    setBattleStartError(banner, PLAYER_NAME_REQUIRED_MESSAGE);
    elements.playerNameInput?.setAttribute("aria-invalid", "true");
    elements.playerNameInput?.focus();
}

function clearPlayerNameError() {
    elements.playerNameInput?.removeAttribute("aria-invalid");
    setBattleStartError(elements.playerNameError);
}

function resetBattleStartControls() {
    for (const { button, status, errorBanner } of [startGameControls, replayControls]) {
        if (button) button.disabled = false;
        if (status) status.textContent = "";
        setBattleStartError(errorBanner);
    }
}

async function initBattle({ button, status, errorBanner }) {
    if (pendingBattleStart || isRequestPending || isLeaderboardSubmitting) return;

    const name = (elements.playerNameInput?.value ?? "").trim().slice(0, PLAYER_NAME_MAX_LENGTH);
    if (!name) {
        showPlayerNameRequiredError(errorBanner);
        return;
    }
    clearPlayerNameError();
    savePlayerName(name);

    const controller = new AbortController();
    pendingBattleStart = controller;
    const charType = selectedCharacterId || "warrior";
    if (button) button.disabled = true;
    if (status) status.textContent = "Đang tạo trận mới...";
    setBattleStartError(errorBanner);

    let battleState;
    try {
        battleState = await startBattle(name, charType, selectedDifficulty, controller.signal);
    } catch (error) {
        if (!controller.signal.aborted) {
            setBattleStartError(errorBanner, `Không thể tạo trận mới. ${getErrorText(error)}`);
        }
        return;
    } finally {
        if (pendingBattleStart === controller) {
            pendingBattleStart = null;
            if (button) button.disabled = isLeaderboardSubmitting;
            if (status) status.textContent = "";
        }
    }

    if (controller.signal.aborted) return;

    currentBattleId = battleState.battle_id;
    currentBattleState = battleState;
    runStats = {
        stagesCleared: 0,
        bossesDefeated: 0,
        totalDamageDealt: 0,
        totalDamageTaken: 0,
        totalHpHealed: 0,
        totalTurns: 0,
    };
    resetLeaderboardSaveForm(name);
    resetBattleStartControls();

    if (elements.resultDialog?.open) {
        elements.resultDialog.close();
    }
    if (elements.upgradeDialog?.open) {
        elements.upgradeDialog.close();
    }

    clearBattleLogs();
    resetCombatEffects();
    syncPlayerAvatar(charType);
    if (elements.selectScreen) elements.selectScreen.style.display = "none";
    elements.battleScreen?.classList.remove("hidden");
    syncAudioControlsPlacement(true);
    renderBattleState(battleState);
    renderBattleLogs(battleState.logs, battleState);
    updateActionButtons(battleState);
}

async function handleAction(action) {
    if (
        isRequestPending ||
        !currentBattleId ||
        currentBattleState?.status !== "ongoing"
    ) {
        return;
    }

    setBattleRequestPending(true);
    updateActionButtons(currentBattleState);
    // Phát tiếng ngay khi bấm nút hành động (SB-67 [FE-5])
    playSound(action);
    const previousState = currentBattleState;
    const previousPlayerHp = previousState.player?.hp;
    const previousBotHp = previousState.bot?.hp;

    try {
        const nextState = await sendAction(currentBattleId, action);
        await playTurnEffects(action, previousState, nextState);
        currentBattleState = nextState;
        runStats.totalTurns += 1;

        if (typeof previousBotHp === "number" && typeof nextState.bot?.hp === "number") {
            runStats.totalDamageDealt += Math.max(0, previousBotHp - nextState.bot.hp);
        }
        if (typeof previousPlayerHp === "number" && typeof nextState.player?.hp === "number") {
            let loggedHealing = 0;
            if (Array.isArray(nextState.logs)) {
                for (const message of nextState.logs) {
                    if (typeof message !== "string") continue;
                    for (const match of message.matchAll(/hồi\s+phục\s+(\d+)\s*HP/giu)) {
                        loggedHealing += Number.parseInt(match[1], 10);
                    }
                }
            }
            runStats.totalDamageTaken += Math.max(
                0,
                previousPlayerHp + loggedHealing - nextState.player.hp
            );
            runStats.totalHpHealed += loggedHealing > 0
                ? loggedHealing
                : Math.max(0, nextState.player.hp - previousPlayerHp);
        }

        if (nextState.status === "player_win") {
            const clearedStage = nextState.stage ?? currentBattleState.stage ?? 1;
            runStats.stagesCleared = Math.max(runStats.stagesCleared, clearedStage);
            if (nextState.bot?.is_boss) {
                runStats.bossesDefeated += 1;
            }
        }
        renderBattleState(nextState);
        renderBattleLogs(nextState.logs, nextState);

        if (nextState.status !== "ongoing") {
            // Giữ thanh HP ở mốc kết liễu trước khi hộp thoại che sân đấu.
            await new Promise((resolve) => window.setTimeout(resolve, RESULT_POPUP_DELAY_MS));
        }
        if (nextState.status === "player_win") {
            openUpgradeDialog(nextState);
        } else if (nextState.status === "bot_win") {
            showResultPopup("bot_win", nextState);
        }
    } catch (error) {
        console.error(`Lỗi khi thực hiện hành động "${action}":`, error);
        addSystemLog(`⚠️ ${getErrorText(error)}`);
    } finally {
        setBattleRequestPending(false);
        updateActionButtons(currentBattleState);
        if (elements.upgradeDialog?.open) {
            renderUpgradeDialog();
        }
    }
}

function returnToCharacterSelect() {
    if ((isRequestPending && !pendingBattleUpgrade) || isLeaderboardSubmitting) return;

    if (pendingBattleUpgrade) {
        pendingBattleUpgrade.abort();
        pendingBattleUpgrade = null;
        setBattleRequestPending(false);
    }

    pendingBattleStart?.abort();
    pendingBattleStart = null;
    resetBattleStartControls();
    resetLeaderboardSaveForm(elements.playerNameInput?.value.trim() || "");
    if (elements.resultDialog?.open) {
        elements.resultDialog.close();
    }
    if (elements.upgradeDialog?.open) {
        elements.upgradeDialog.close();
    }
    currentBattleId = null;
    currentBattleState = null;
    resetBossIntroduction();
    resetNormalEnemyPresentation(elements.botAvatarWrap);
    resetCombatEffects();
    elements.battleScreen?.classList.add("hidden");
    if (elements.selectScreen) {
        elements.selectScreen.style.display = "";
    }
    syncAudioControlsPlacement(false);
    document.title = SELECT_SCREEN_TITLE;
    elements.btnStartGame?.focus();
}

function requestBattleExit() {
    if (
        (isRequestPending && !pendingBattleUpgrade) ||
        isLeaderboardSubmitting ||
        !elements.exitBattleDialog
    ) {
        return;
    }

    elements.exitBattleDialog.returnValue = "";
    elements.exitBattleDialog.showModal();
}

function handleBattleDialogCancel(event) {
    event.preventDefault();
    requestBattleExit();
}

function bindBattleStartControls(controls) {
    const { button, errorBanner } = controls;
    const start = () => initBattle(controls);
    button?.addEventListener("click", start);
    errorBanner?.querySelector("[data-retry-start]")?.addEventListener("click", start);
    errorBanner?.querySelector("[data-dismiss-start-error]")?.addEventListener("click", () => {
        setBattleStartError(errorBanner);
        button?.focus();
    });
}

function bindCharacterSelectEvents() {
    const cards = Array.from(document.querySelectorAll(".character-card"));
    const selectCard = (card) => {
        for (const item of cards) {
            const isSelected = item === card;
            item.classList.toggle("active", isSelected);
            item.setAttribute("aria-checked", String(isSelected));
            item.tabIndex = isSelected ? 0 : -1;
        }
        selectedCharacterId = card.dataset.class || "warrior";
    };

    for (const [index, card] of cards.entries()) {
        card.addEventListener("click", () => selectCard(card));
        card.addEventListener("keydown", (event) => {
            if (event.key === " " || event.key === "Enter") {
                event.preventDefault();
                selectCard(card);
                return;
            }

            let nextIndex;
            if (event.key === "ArrowRight" || event.key === "ArrowDown") {
                nextIndex = (index + 1) % cards.length;
            } else if (event.key === "ArrowLeft" || event.key === "ArrowUp") {
                nextIndex = (index - 1 + cards.length) % cards.length;
            } else if (event.key === "Home") {
                nextIndex = 0;
            } else if (event.key === "End") {
                nextIndex = cards.length - 1;
            } else {
                return;
            }

            event.preventDefault();
            const nextCard = cards[nextIndex];
            nextCard.focus();
            selectCard(nextCard);
        });
    }

    const difficultyOptions = document.querySelectorAll(".difficulty-option");
    for (const option of difficultyOptions) {
        option.addEventListener("click", () => {
            selectedDifficulty = option.dataset.difficulty || "normal";
            for (const item of difficultyOptions) {
                const isSelected = item === option;
                item.classList.toggle("active", isSelected);
                item.setAttribute("aria-pressed", String(isSelected));
            }
        });
    }

    bindBattleStartControls(startGameControls);

    // Nhấn Enter trong ô tên = bấm "VÀO TRẬN ĐẤU".
    // Bỏ qua khi đang gõ tiếng Việt bằng bộ gõ (Enter lúc đó chỉ để xác nhận từ đang soạn).
    elements.playerNameInput?.addEventListener("keydown", (event) => {
        if (event.key !== "Enter" || event.isComposing || event.keyCode === 229) return;
        event.preventDefault();
        initBattle(startGameControls);
    });
    elements.playerNameInput?.addEventListener("input", clearPlayerNameError);
}

// Đặt cụm điều khiển âm thanh vào thanh đỉnh của màn đang hiển thị
function syncAudioControlsPlacement(inBattle) {
    if (!elements.audioControls) return;
    const target = inBattle ? elements.battleTopbarLeft : elements.selectAudioSlot;
    if (target && elements.audioControls.parentElement !== target) {
        target.prepend(elements.audioControls);
    }
}

// Cập nhật nút tắt/bật tiếng và thanh âm lượng theo trạng thái đang lưu trong audio.js (SB-67 [FE-5])
function renderAudioControls() {
    const volume = getVolume();
    const muted = isMuted();
    const silent = muted || volume === 0;
    const muteLabel = muted
        ? "Bật tiếng (đang tắt tiếng)"
        : volume === 0
            ? "Tắt tiếng (âm lượng đang ở 0%)"
            : "Tắt tiếng (đang bật tiếng)";
    elements.btnMute?.setAttribute("aria-pressed", String(muted));
    elements.btnMute?.setAttribute("data-silent", String(silent));
    elements.btnMute?.setAttribute("aria-label", muteLabel);
    elements.btnMute?.setAttribute("title", muteLabel);
    if (elements.volumeSlider) elements.volumeSlider.value = String(volume);
    elements.volumeSlider?.setAttribute(
        "aria-valuetext",
        `${volume}%, ${silent ? "tiếng đang tắt" : "tiếng đang bật"}`,
    );
    if (elements.volumeValue) elements.volumeValue.textContent = `${volume}%`;
}

function bindAudioControls() {
    syncAudioControlsPlacement(false);
    elements.btnMute?.addEventListener("click", () => {
        toggleMute();
        renderAudioControls();
    });

    elements.volumeSlider?.addEventListener("input", () => {
        setVolume(elements.volumeSlider.value);
        // Kéo thanh trượt lúc đang tắt tiếng thì bật tiếng lại
        if (isMuted() && getVolume() > 0) setMuted(false);
        renderAudioControls();
    });

    // Lấy âm lượng và trạng thái đã lưu, tải lại trang vẫn giữ nguyên
    renderAudioControls();
}

function bindBattleEvents() {
    elements.btnAttack?.addEventListener("click", () => handleAction("attack"));
    elements.btnSkill?.addEventListener("click", () => handleAction("skill"));
    elements.btnDefend?.addEventListener("click", () => handleAction("defend"));
    elements.btnHeal?.addEventListener("click", () => handleAction("heal"));

    const relicChoiceList = document.getElementById("relic-choice-list");
    const refreshUpgradeAfterRelicChoice = () => {
        queueMicrotask(() => {
            if (elements.upgradeDialog?.open) {
                renderUpgradeDialog();
            }
        });
    };
    relicChoiceList?.addEventListener("click", refreshUpgradeAfterRelicChoice);
    relicChoiceList?.addEventListener("keydown", refreshUpgradeAfterRelicChoice);

    // Sự kiện Popup Nâng cấp giữa màn (SB-13)
    elements.upgradeHpMinus?.addEventListener("click", () => adjustUpgradeStat("hp", -1));
    elements.upgradeHpPlus?.addEventListener("click", () => adjustUpgradeStat("hp", 1));
    elements.upgradeAtkMinus?.addEventListener("click", () => adjustUpgradeStat("atk", -1));
    elements.upgradeAtkPlus?.addEventListener("click", () => adjustUpgradeStat("atk", 1));
    elements.upgradeDefMinus?.addEventListener("click", () => adjustUpgradeStat("def", -1));
    elements.upgradeDefPlus?.addEventListener("click", () => adjustUpgradeStat("def", 1));
    elements.upgradeMpMinus?.addEventListener("click", () => adjustUpgradeStat("mp", -1));
    elements.upgradeMpPlus?.addEventListener("click", () => adjustUpgradeStat("mp", 1));

    elements.btnUpgradeSkill?.addEventListener("click", () => {
        if (isRequestPending || !upgradeState.reward || upgradeState.reward.skill_points < 1) {
            return;
        }
        upgradeState.upgradeSkill = !upgradeState.upgradeSkill;
        renderUpgradeDialog();
    });

    elements.btnConfirmUpgrade?.addEventListener("click", handleConfirmUpgrade);
    elements.btnExitUpgrade?.addEventListener("click", returnToCharacterSelect);

    elements.leaderboardSaveForm?.addEventListener("submit", handleSaveLeaderboard);

    elements.upgradeDialog?.addEventListener("cancel", handleBattleDialogCancel);

    // Sự kiện Popup Kết quả (Thua / Chơi lại)
    bindBattleStartControls(replayControls);

    elements.btnBackSelect?.addEventListener("click", returnToCharacterSelect);
    elements.btnExitBattle?.addEventListener("click", requestBattleExit);
    elements.exitBattleDialog?.addEventListener("close", () => {
        if (elements.exitBattleDialog.returnValue === "exit") returnToCharacterSelect();
    });

    elements.resultDialog?.addEventListener("cancel", handleBattleDialogCancel);
}

async function loadCharactersOnInit() {
    try {
        const characters = await fetchCharacters();
        if (Array.isArray(characters)) {
            characterCatalog = Object.fromEntries(
                characters.map((char) => [char.id, char])
            );
        }
    } catch (error) {
        console.error("Không thể tải danh sách nhân vật từ Backend:", error);
    }
}

document.addEventListener("DOMContentLoaded", () => {
    restoreSavedPlayerName();
    bindCharacterSelectEvents();
    bindBattleEvents();
    bindLeaderboardModalEvents();
    bindAudioControls();
    loadCharactersOnInit();
});

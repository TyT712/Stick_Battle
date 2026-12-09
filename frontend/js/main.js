// Điều phối màn hình chọn nhân vật, sự kiện nút bấm & kết nối API chiến đấu
import { fetchCharacters, startBattle, sendAction } from "./api.js";
import {
    renderBattleLogs,
    clearBattleLogs,
    addSystemLog,
    renderEnemyAndStageHUD,
} from "./ui.js";

const DEFAULT_SKILL_MP_COST = 25;

let selectedCharacterId = "warrior";
let currentBattleId = null;
let currentBattleState = null;
let isRequestPending = false;

const elements = {
    selectScreen: document.getElementById("character-select-screen"),
    battleScreen: document.getElementById("battle-screen"),
    playerNameInput: document.getElementById("player-name-input"),
    btnStartGame: document.getElementById("btn-start-game"),
    stageNumber: document.getElementById("current-stage"),
    playerName: document.getElementById("player-name"),
    playerHpFill: document.getElementById("player-hp-fill"),
    playerHpText: document.getElementById("player-hp-text"),
    playerMpFill: document.getElementById("player-mp-fill"),
    playerMpText: document.getElementById("player-mp-text"),
    botName: document.getElementById("bot-name"),
    botHpFill: document.getElementById("bot-hp-fill"),
    botHpText: document.getElementById("bot-hp-text"),
    botMpFill: document.getElementById("bot-mp-fill"),
    botMpText: document.getElementById("bot-mp-text"),
    potionCount: document.getElementById("potion-count"),
    btnAttack: document.getElementById("btn-attack"),
    btnSkill: document.getElementById("btn-skill"),
    btnDefend: document.getElementById("btn-defend"),
    btnHeal: document.getElementById("btn-heal"),
    resultDialog: document.getElementById("result-dialog"),
    resultTitle: document.getElementById("result-title"),
    resultMessage: document.getElementById("result-message"),
    btnReplay: document.getElementById("btn-replay"),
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

function setAllActionButtonsDisabled(disabled) {
    for (const button of actionButtons) {
        button.disabled = disabled;
    }
}

function updateActionButtons(state) {
    if (actionButtons.length === 0) return;

    if (isRequestPending || !state || state.status !== "ongoing") {
        setAllActionButtonsDisabled(true);
        return;
    }

    const playerMp = state.player?.mp ?? 0;
    const skillMpCost = getSkillMpCost(state);
    const potions = getPotionCount(state);

    if (elements.btnAttack) elements.btnAttack.disabled = false;
    if (elements.btnDefend) elements.btnDefend.disabled = false;
    if (elements.btnSkill) elements.btnSkill.disabled = playerMp < skillMpCost;
    if (elements.btnHeal) elements.btnHeal.disabled = potions <= 0;
}

function renderFighterStats(fighter, nameEl, hpFillEl, hpTextEl, mpFillEl, mpTextEl) {
    if (!fighter) return;

    if (nameEl) nameEl.textContent = fighter.name;

    const hpPercent = calcPercent(fighter.hp, fighter.max_hp);
    if (hpFillEl) hpFillEl.style.width = `${hpPercent}%`;
    if (hpTextEl) hpTextEl.textContent = `${fighter.hp} / ${fighter.max_hp} HP`;

    const mpPercent = calcPercent(fighter.mp, fighter.max_mp);
    if (mpFillEl) mpFillEl.style.width = `${mpPercent}%`;
    if (mpTextEl) mpTextEl.textContent = `${fighter.mp} / ${fighter.max_mp} MP`;
}

function renderBattleState(state) {
    if (!state) return;

    renderEnemyAndStageHUD(state);

    if (elements.playerName) {
        renderFighterStats(
            state.player,
            elements.playerName,
            elements.playerHpFill,
            elements.playerHpText,
            elements.playerMpFill,
            elements.playerMpText
        );
    }

    if (elements.potionCount) {
        if (typeof state.player?.potions === "number") {
            elements.potionCount.textContent = String(state.player.potions);
        } else if (typeof state.potions === "number") {
            elements.potionCount.textContent = String(state.potions);
        }
    }
}

function showResultPopup(status) {
    if (!elements.resultDialog) return;

    const isWin = status === "player_win";

    elements.resultDialog.classList.toggle("is-win", isWin);
    elements.resultDialog.classList.toggle("is-lose", !isWin);

    if (elements.resultTitle) {
        elements.resultTitle.textContent = isWin ? "CHIẾN THẮNG!" : "THẤT BẠI!";
    }
    if (elements.resultMessage) {
        elements.resultMessage.textContent = isWin
            ? "Bạn đã hạ gục đối thủ!"
            : "Bạn đã bị hạ gục. Thử lại nhé!";
    }

    if (!elements.resultDialog.open) {
        elements.resultDialog.showModal();
    }
}

function getErrorText(error) {
    if (error instanceof TypeError) {
        return "Không kết nối được máy chủ. Hãy kiểm tra backend đã chạy chưa.";
    }
    return error?.message || "Đã xảy ra lỗi không xác định.";
}

async function initBattle(playerName, characterType) {
    if (isRequestPending) return;

    isRequestPending = true;
    setAllActionButtonsDisabled(true);
    if (elements.btnStartGame) elements.btnStartGame.disabled = true;

    if (elements.resultDialog?.open) {
        elements.resultDialog.close();
    }

    clearBattleLogs();

    try {
        const name = playerName || elements.playerNameInput?.value.trim() || "Stickman";
        const charType = characterType || selectedCharacterId || "warrior";

        const battleState = await startBattle(name, charType);
        currentBattleId = battleState.battle_id;
        currentBattleState = battleState;

        if (elements.selectScreen) {
            elements.selectScreen.style.display = "none";
        }
        if (elements.battleScreen) {
            elements.battleScreen.classList.remove("hidden");
        }

        renderBattleState(battleState);
        renderBattleLogs(battleState.logs, battleState);
    } catch (error) {
        console.error("Không thể khởi tạo trận đấu:", error);
        addSystemLog(`⚠️ ${getErrorText(error)}`);
        alert(
            "Không thể kết nối Server Backend! Vui lòng đảm bảo uvicorn đang chạy tại http://localhost:8000"
        );
    } finally {
        isRequestPending = false;
        if (elements.btnStartGame) elements.btnStartGame.disabled = false;
        updateActionButtons(currentBattleState);
    }
}

async function handleAction(action) {
    if (
        isRequestPending ||
        !currentBattleId ||
        currentBattleState?.status !== "ongoing"
    ) {
        return;
    }

    isRequestPending = true;
    setAllActionButtonsDisabled(true);

    try {
        const nextState = await sendAction(currentBattleId, action);
        currentBattleState = nextState;
        renderBattleState(nextState);
        renderBattleLogs(nextState.logs, nextState);

        if (nextState.status === "player_win" || nextState.status === "bot_win") {
            showResultPopup(nextState.status);
        }
    } catch (error) {
        console.error(`Lỗi khi thực hiện hành động "${action}":`, error);
        addSystemLog(`⚠️ ${getErrorText(error)}`);
    } finally {
        isRequestPending = false;
        updateActionButtons(currentBattleState);
    }
}

function bindCharacterSelectEvents() {
    const cards = document.querySelectorAll(".character-card");
    for (const card of cards) {
        card.addEventListener("click", () => {
            for (const item of cards) {
                item.classList.remove("active");
            }
            card.classList.add("active");
            selectedCharacterId = card.dataset.class || "warrior";
        });
    }

    if (elements.btnStartGame) {
        elements.btnStartGame.addEventListener("click", () => {
            const playerName = elements.playerNameInput?.value.trim() || "Stickman";
            initBattle(playerName, selectedCharacterId);
        });
    }
}

function bindBattleEvents() {
    elements.btnAttack?.addEventListener("click", () => handleAction("attack"));
    elements.btnSkill?.addEventListener("click", () => handleAction("skill"));
    elements.btnDefend?.addEventListener("click", () => handleAction("defend"));
    elements.btnHeal?.addEventListener("click", () => handleAction("heal"));

    elements.btnReplay?.addEventListener("click", () => {
        initBattle(
            elements.playerNameInput?.value.trim() || "Stickman",
            selectedCharacterId
        );
    });

    elements.resultDialog?.addEventListener("cancel", (event) => {
        event.preventDefault();
    });
}

async function loadCharactersOnInit() {
    try {
        const characters = await fetchCharacters();
        console.log("Danh sách nhân vật từ Backend:", characters);
    } catch (error) {
        console.error("Không thể tải danh sách nhân vật từ Backend:", error);
    }
}

document.addEventListener("DOMContentLoaded", () => {
    bindCharacterSelectEvents();
    bindBattleEvents();
    loadCharactersOnInit();
});

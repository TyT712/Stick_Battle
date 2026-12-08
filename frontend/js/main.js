// SB-9: Bắt sự kiện nút bấm & điều phối API chiến đấu
import { startBattle, sendAction } from "./api.js";
import { renderBattleLogs, clearBattleLogs, addSystemLog, renderEnemyAndStageHUD } from "./ui.js";

const DEFAULT_SKILL_MP_COST = 25;

let currentBattleId = null;
let currentBattleState = null;
let isRequestPending = false;

const elements = {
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
];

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
    const parsed = Number.parseInt(elements.potionCount.textContent, 10);
    return Number.isNaN(parsed) ? 0 : parsed;
}

function setAllActionButtonsDisabled(disabled) {
    for (const button of actionButtons) {
        button.disabled = disabled;
    }
}

function updateActionButtons(state) {
    if (isRequestPending || !state || state.status !== "ongoing") {
        setAllActionButtonsDisabled(true);
        return;
    }

    const playerMp = state.player?.mp ?? 0;
    const skillMpCost = getSkillMpCost(state);
    const potions = getPotionCount(state);

    elements.btnAttack.disabled = false;
    elements.btnDefend.disabled = false;
    elements.btnSkill.disabled = playerMp < skillMpCost;
    elements.btnHeal.disabled = potions <= 0;
}

function renderFighterStats(fighter, nameEl, hpFillEl, hpTextEl, mpFillEl, mpTextEl) {
    if (!fighter) return;

    nameEl.textContent = fighter.name;

    const hpPercent = calcPercent(fighter.hp, fighter.max_hp);
    hpFillEl.style.width = `${hpPercent}%`;
    hpTextEl.textContent = `${fighter.hp} / ${fighter.max_hp} HP`;

    const mpPercent = calcPercent(fighter.mp, fighter.max_mp);
    mpFillEl.style.width = `${mpPercent}%`;
    mpTextEl.textContent = `${fighter.mp} / ${fighter.max_mp} MP`;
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
    const isWin = status === "player_win";

    elements.resultDialog.classList.toggle("is-win", isWin);
    elements.resultDialog.classList.toggle("is-lose", !isWin);

    elements.resultTitle.textContent = isWin ? "CHIẾN THẮNG!" : "THẤT BẠI!";
    elements.resultMessage.textContent = isWin
        ? "Bạn đã hạ gục đối thủ!"
        : "Bạn đã bị hạ gục. Thử lại nhé!";

    if (!elements.resultDialog.open) {
        elements.resultDialog.showModal();
    }
}

// Đổi lỗi kỹ thuật thành câu dễ hiểu để hiện trong Battle Log
function getErrorText(error) {
    // fetch() ném TypeError khi không kết nối được tới backend
    if (error instanceof TypeError) {
        return "Không kết nối được máy chủ. Hãy kiểm tra backend đã chạy chưa.";
    }
    return error.message;
}

async function initBattle() {
    if (isRequestPending) return;

    isRequestPending = true;
    setAllActionButtonsDisabled(true);

    if (elements.resultDialog.open) {
        elements.resultDialog.close();
    }

    clearBattleLogs();

    try {
        const battleState = await startBattle("Kiếm Sĩ", "warrior");
        currentBattleId = battleState.battle_id;
        currentBattleState = battleState;
        renderBattleState(battleState);
        renderBattleLogs(battleState.logs, battleState);
    } catch (error) {
        console.error("Không thể khởi tạo trận đấu:", error);
        addSystemLog(`⚠️ ${getErrorText(error)}`);
    } finally {
        isRequestPending = false;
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
}

// 2. Xử lý click nút "VÀO TRẬN ĐẤU" gửi API Backend
document.getElementById('btn-start-game').addEventListener('click', async () => {
    const playerNameInput = document.getElementById('player-name-input').value.trim();
    const playerName = playerNameInput || "Stickman";
    
    console.log(`Đang khởi tạo trận đấu cho: ${playerName} (${selectedCharacterClass})...`);

    try {
        const response = await fetch('http://localhost:8000/api/battle/start', {
            method: 'POST',
            headers: { 
                'Content-Type': 'application/json' 
            },
            body: JSON.stringify({
                player_name: playerName,
                character_type: selectedCharacterClass
            })
        });

        if (!response.ok) {
            throw new Error(`Server trả về mã lỗi HTTP: ${response.status}`);
        }
        
        const battleData = await response.json();
        console.log("Khởi tạo trận đấu thành công (200 OK):", battleData);
        
        // Thông báo thành công
        alert(`Bắt đầu trận đấu Màn ${battleData.stage}!\nNhân vật: ${battleData.player.name}`);
        
        // Ẩn màn hình chọn nhân vật và hiển thị HUD số màn + thông tin địch
        document.getElementById('character-select-screen').style.display = 'none';
        document.getElementById('battle-screen')?.classList.remove('hidden');
        renderEnemyAndStageHUD(battleData);
        
    } catch (error) {
        console.error("Lỗi gọi API Backend:", error);
        alert("Không thể kết nối Server Backend! Vui lòng đảm bảo uvicorn đang chạy tại http://localhost:8000");
    }
});
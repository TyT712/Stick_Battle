// SB-9: Module gọi API chiến đấu (FastAPI backend)
const API_BASE_URL = "http://localhost:8000";

async function parseErrorMessage(response) {
    try {
        const errorData = await response.json();
        if (typeof errorData.detail === "string") {
            return errorData.detail;
        }
        if (Array.isArray(errorData.detail) && errorData.detail.length > 0) {
            return errorData.detail[0].msg || `HTTP ${response.status}`;
        }
    } catch {
        // Bỏ qua nếu response không phải JSON
    }
    return `Server trả về lỗi HTTP ${response.status}`;
}

// Gọi GET /api/health để kiểm tra backend còn hoạt động
export async function checkHealth() {
    const response = await fetch(`${API_BASE_URL}/api/health`);

    if (!response.ok) {
        throw new Error(await parseErrorMessage(response));
    }

    return response.json();
}

// Gọi POST /api/battle/start để khởi tạo trận đấu mới
export async function startBattle(playerName = "Kiếm Sĩ", characterType = "warrior") {
    const response = await fetch(`${API_BASE_URL}/api/battle/start`, {
        method: "POST",
        headers: {
            "Content-Type": "application/json",
        },
        body: JSON.stringify({
            player_name: playerName,
            character_type: characterType,
        }),
    });

    if (!response.ok) {
        throw new Error(await parseErrorMessage(response));
    }

    return response.json();
}

// Gọi POST /api/battle/action để gửi hành động của người chơi
export async function sendAction(battleId, action) {
    const response = await fetch(`${API_BASE_URL}/api/battle/action`, {
        method: "POST",
        headers: {
            "Content-Type": "application/json",
        },
        body: JSON.stringify({
            battle_id: battleId,
            action,
        }),
    });

    if (!response.ok) {
        throw new Error(await parseErrorMessage(response));
    }

    return response.json();
}

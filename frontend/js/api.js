// Module gọi API Backend (FastAPI)
export const API_BASE_URL = "http://localhost:8000/api";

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

// GET /api/health - Kiểm tra backend đang hoạt động
export async function checkHealth() {
    const response = await fetch(`${API_BASE_URL}/health`);

    if (!response.ok) {
        throw new Error(await parseErrorMessage(response));
    }

    return response.json();
}

// GET /api/characters - Nạp danh sách 3 lớp nhân vật từ Backend
export async function fetchCharacters() {
    const response = await fetch(`${API_BASE_URL}/characters`);

    if (!response.ok) {
        throw new Error(await parseErrorMessage(response));
    }

    return response.json();
}

// POST /api/battle/start - Khởi tạo trận đấu mới
export async function startBattle(
    playerName = "Stickman",
    characterType = "warrior",
    difficulty = "normal",
    signal
) {
    const response = await fetch(`${API_BASE_URL}/battle/start`, {
        method: "POST",
        signal,
        headers: {
            "Content-Type": "application/json",
        },
        body: JSON.stringify({
            player_name: playerName || "Stickman",
            character_type: characterType || "warrior",
            difficulty,
        }),
    });

    if (!response.ok) {
        throw new Error(await parseErrorMessage(response));
    }

    return response.json();
}

export { startBattle as startBattleApi };

// POST /api/battle/action - Gửi hành động chiến đấu của người chơi
export async function sendAction(battleId, action) {
    const response = await fetch(`${API_BASE_URL}/battle/action`, {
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

// POST /api/battle/upgrade - Nâng cấp chỉ số/kỹ năng và sang màn tiếp theo
export async function upgradeBattle(payload, signal) {
    const response = await fetch(`${API_BASE_URL}/battle/upgrade`, {
        method: "POST",
        signal,
        headers: {
            "Content-Type": "application/json",
        },
        body: JSON.stringify(payload),
    });

    if (!response.ok) {
        throw new Error(await parseErrorMessage(response));
    }

    return response.json();
}

// POST /api/leaderboard - Lưu kỷ lục lượt chơi
export async function submitLeaderboard(payload) {
    const response = await fetch(`${API_BASE_URL}/leaderboard`, {
        method: "POST",
        headers: {
            "Content-Type": "application/json",
        },
        body: JSON.stringify(payload),
    });

    if (!response.ok) {
        throw new Error(await parseErrorMessage(response));
    }

    return response.json();
}

// GET /api/leaderboard - Lấy bảng xếp hạng, có thể lọc theo độ khó/nhân vật
export async function fetchLeaderboard(filters = {}) {
    const query = new URLSearchParams();
    for (const key of ["difficulty", "character_type"]) {
        const value = filters?.[key];
        if (value !== undefined && value !== null && String(value).trim()) {
            query.set(key, String(value).trim());
        }
    }

    const queryString = query.toString();
    const url = `${API_BASE_URL}/leaderboard${queryString ? `?${queryString}` : ""}`;
    const response = await fetch(url);

    if (!response.ok) {
        throw new Error(await parseErrorMessage(response));
    }

    return response.json();
}

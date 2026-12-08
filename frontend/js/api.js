const API_BASE_URL = 'http://localhost:8000/api';

/**
 * 1. Nạp danh sách 3 lớp nhân vật từ Backend (GET /api/characters) [BE-2]
 */
async function fetchCharacters() {
    try {
        const response = await fetch('http://localhost:8000/api/characters');
        if (!response.ok) throw new Error(`Lỗi HTTP: ${response.status}`);
        return await response.json();
    } catch (error) {
        console.error("Lỗi nạp danh sách nhân vật:", error);
        return null;
    }
}

/**
 * 2. Gửi character_id chọn trận đấu (POST /api/battle/start) [BE-3]
 */
async function startBattleApi(playerName, characterId) {
    try {
        const response = await fetch(`${API_BASE_URL}/battle/start`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({
                player_name: playerName || "Stickman",
                character_type: characterId // Gửi character_id ("warrior", "archer", "mage")
            })
        });

        if (!response.ok) {
            throw new Error(`Lỗi HTTP Server: ${response.status}`);
        }
        return await response.json();
    } catch (error) {
        console.error("Lỗi khi gửi character_id tạo trận đấu:", error);
        throw error;
    }
}
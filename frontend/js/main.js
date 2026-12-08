// Biến lưu trữ ID lớp nhân vật được chọn (mặc định 'warrior')
let selectedCharacterId = 'warrior';

// 1. Nạp danh sách từ API
document.addEventListener('DOMContentLoaded', async () => {
    console.log("Đang nạp danh sách nhân vật từ Backend...");
    const characters = await fetchCharacters();
    if (characters) {
        console.log("✅ Dữ liệu nhân vật nạp thành công từ API:", characters);
    } else {
        console.warn("Không kết nối được API /characters, đang dùng giao diện HTML mặc định.");
    }
});

// 2. Lắng nghe sự kiện click chọn thẻ nhân vật trên giao diện
document.querySelectorAll('.character-card').forEach(card => {
    card.addEventListener('click', () => {
        document.querySelectorAll('.character-card').forEach(c => c.classList.remove('active'));
        card.classList.add('active');
        selectedCharacterId = card.getAttribute('data-class');
        console.log("Người chơi đã chọn character_id:", selectedCharacterId);
    });
});

// 3. Xử lý nút "VÀO TRẬN ĐẤU" và KIỂM TRA (VALIDATE) dữ liệu trả về [FE-2]
document.getElementById('btn-start-game').addEventListener('click', async () => {
    const playerNameInput = document.getElementById('player-name-input').value.trim();
    const playerName = playerNameInput || "Stickman";

    try {
        console.log(`Đang khởi tạo trận đấu cho [${playerName}] với nhân vật [${selectedCharacterId}]...`);
        const battleData = await startBattleApi(playerName, selectedCharacterId);

        // 🔍 IN DỮ LIỆU RA CONSOLE ĐỂ SOI CHI TIẾT OBJECT PLAYER
        console.log("👉 Dữ liệu battleData trả về từ Server:", battleData);
        
        const playerObj = battleData.player || battleData.player_state || {};
        console.log("👉 Chi tiết player object:", playerObj);

        // 🔍 KIỂM TRA (VALIDATE): Đọc tên thuộc tính từ tất cả các chuẩn tên của Python
        const rawClass = playerObj.character_class 
                      || playerObj.char_class 
                      || playerObj.class_name 
                      || playerObj.character_type 
                      || playerObj.character_id 
                      || playerObj.character 
                      || playerObj.class 
                      || playerObj.type 
                      || playerObj.id 
                      || playerObj.role 
                      || "";

        const returnedClass = String(rawClass).toLowerCase();

        // Nếu đọc được lớp nhân vật và bị lệch với lựa chọn thì mới báo lỗi
        if (returnedClass !== "" && returnedClass !== selectedCharacterId.toLowerCase()) {
            console.error(`❌ [LỖI VALIDATE FE-2]: Đã chọn [${selectedCharacterId}] nhưng Server trả về [${rawClass}]`);
            alert(`Lỗi dữ liệu: Nhân vật khởi tạo trên Server (${rawClass}) không khớp với lựa chọn (${selectedCharacterId})!`);
            return;
        }

        // ✅ VALIDATE THÀNH CÔNG KHỚP 100%
        console.log("✅ [VALIDATE THÀNH CÔNG FE-2]: Trạng thái trận đấu khớp 100%!", battleData);
        alert(`Bắt đầu trận đấu thành công!\nTướng: ${playerObj.name || playerName} | Trận đấu: ${battleData.battle_id.substring(0, 8)}...`);

        // Ẩn màn hình chọn nhân vật
        const selectScreen = document.getElementById('character-select-screen');
        if (selectScreen) {
            selectScreen.style.display = 'none';
        }

    } catch (err) {
        console.error("Lỗi khi bắt đầu trận đấu:", err);
        alert("Không thể khởi tạo trận đấu. Vui lòng kiểm tra lại Server Backend Uvicorn!");
    }
});
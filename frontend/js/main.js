let selectedCharacterClass = 'warrior';

// 1. Xử lý chuyển đổi class .active khi click thẻ nhân vật
document.querySelectorAll('.character-card').forEach(card => {
    card.addEventListener('click', () => {
        // Xóa viền active ở tất cả các thẻ
        document.querySelectorAll('.character-card').forEach(c => c.classList.remove('active'));
        
        // Thêm viền active vào thẻ vừa click
        card.classList.add('active');
        
        // Cập nhật giá trị đã chọn
        selectedCharacterClass = card.getAttribute('data-class');
        console.log("Đã chọn nhân vật:", selectedCharacterClass);
    });
});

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
        
        // Ẩn màn hình chọn nhân vật
        document.getElementById('character-select-screen').style.display = 'none';
        
    } catch (error) {
        console.error("Lỗi gọi API Backend:", error);
        alert("Không thể kết nối Server Backend! Vui lòng đảm bảo uvicorn đang chạy tại http://localhost:8000");
    }
});
import pytest
from services.battle_engine import handle_defend_action

def test_defend_action_recovers_mp_and_sets_buff():
    # Khởi tạo trạng thái giả lập ban đầu của trận đấu
    mock_battle_state = {
        "battle_id": "test-uuid-123",
        "status": "ongoing",
        "turn": 1,
        "player": {
            "name": "Stickman",
            "hp": 100,
            "max_hp": 100,
            "mp": 10,
            "max_mp": 50,
            "is_defending": False
        },
        "bot": {
            "name": "Máy",
            "hp": 100,
            "max_hp": 100
        },
        "logs": []
    }
    
    # Chạy hàm xử lý defend
    updated_state = handle_defend_action(mock_battle_state)
    
    # Kiểm tra kết quả: MP phải được cộng thêm 20 (từ 10 lên 30) và cờ phòng thủ được bật
    assert updated_state["player"]["mp"] == 30
    assert updated_state["player"]["is_defending"] is True
    assert len(updated_state["logs"]) == 1
    assert updated_state["logs"][0]["action"] == "defend"
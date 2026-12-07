import pytest
from services.battle_engine import handle_skill_action

def test_skill_action_success():
    mock_battle_state = {
        "battle_id": "test-uuid-456",
        "status": "ongoing",
        "turn": 1,
        "player": {
            "name": "Stickman",
            "hp": 100,
            "max_hp": 100,
            "mp": 50,
            "max_mp": 50
        },
        "bot": {
            "name": "Máy",
            "hp": 100,
            "max_hp": 100
        },
        "logs": []
    }
    
    updated_state = handle_skill_action(mock_battle_state, "fireball")
    
    assert updated_state["player"]["mp"] == 25  # 50 - 25 cost
    assert updated_state["bot"]["hp"] == 65     # 100 - 35 damage
    assert updated_state["error"] is None
    assert len(updated_state["logs"]) == 1

def test_skill_action_not_enough_mp():
    mock_battle_state = {
        "battle_id": "test-uuid-456",
        "status": "ongoing",
        "turn": 1,
        "player": {
            "name": "Stickman",
            "hp": 100,
            "max_hp": 100,
            "mp": 10,  # Không đủ dùng skill tốn 25 MP
            "max_mp": 50
        },
        "bot": {
            "name": "Máy",
            "hp": 100,
            "max_hp": 100
        },
        "logs": []
    }
    
    updated_state = handle_skill_action(mock_battle_state, "fireball")
    
    assert updated_state["error"] == "NOT_ENOUGH_MP"
    assert updated_state["player"]["mp"] == 10  # MP giữ nguyên
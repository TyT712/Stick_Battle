import pytest
from services.battle_engine import handle_heal_action

def test_heal_action_success():
    mock_battle_state = {
        "battle_id": "test-uuid-789",
        "status": "ongoing",
        "turn": 1,
        "player": {
            "name": "Stickman",
            "hp": 70,
            "max_hp": 100,
            "potions": 2
        },
        "bot": {
            "name": "Máy",
            "hp": 100,
            "max_hp": 100
        },
        "logs": []
    }
    
    updated_state = handle_heal_action(mock_battle_state)
    
    assert updated_state["player"]["hp"] == 100  # 70 + 30 = 100
    assert updated_state["player"]["potions"] == 1  # Trừ 1 bình
    assert updated_state["error"] is None
    assert len(updated_state["logs"]) == 1

def test_heal_action_out_of_potions():
    mock_battle_state = {
        "battle_id": "test-uuid-789",
        "status": "ongoing",
        "turn": 1,
        "player": {
            "name": "Stickman",
            "hp": 70,
            "max_hp": 100,
            "potions": 0  # Hết bình máu
        },
        "bot": {
            "name": "Máy",
            "hp": 100,
            "max_hp": 100
        },
        "logs": []
    }
    
    updated_state = handle_heal_action(mock_battle_state)
    
    assert updated_state["error"] == "OUT_OF_POTIONS"
    assert updated_state["player"]["hp"] == 70  # Không đổi
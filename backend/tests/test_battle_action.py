from unittest.mock import patch
from fastapi.testclient import TestClient

from main import app
from models.battle_models import ActionType
from services.battle_engine import BATTLES_STORE, reset_demo_battle

client = TestClient(app)


def setup_function():
    """Đặt lại trạng thái trận đấu mẫu trước mỗi test case."""
    reset_demo_battle()


def test_attack_and_bot_counter_attack():
    """Người chơi đánh thường và Máy phản công bằng đòn đánh thường."""
    with patch("services.battle_engine.choose_bot_action", return_value=ActionType.ATTACK):
        response = client.post(
            "/api/battle/action",
            json={"battle_id": "demo-1", "action": "attack"},
        )

    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ongoing"
    assert data["turn"] == 1
    assert data["player_turn"]["action"] == "attack"
    # Kiếm sĩ ATK 18 vs Quái DEF 3 -> 15 damage
    assert data["player_turn"]["damage_dealt"] == 15
    assert data["enemy"]["hp"] == 60
    # Quái ATK 12 vs Kiếm sĩ DEF 8 -> 4 damage
    assert data["enemy_turn"]["action"] == "attack"
    assert data["enemy_turn"]["damage_dealt"] == 4
    assert data["player"]["hp"] == 116
    assert len(data["battle_log"]) == 2


def test_attack_kills_enemy_no_counter_attack():
    """Khi người chơi hạ gục Quái, trận đấu kết thúc thắng và Máy không phản công."""
    BATTLES_STORE["demo-1"].enemy.hp = 10

    response = client.post(
        "/api/battle/action",
        json={"battle_id": "demo-1", "action": "attack"},
    )

    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "victory"
    assert data["enemy"]["hp"] == 0
    assert data["enemy_turn"] is None


def test_bot_defend_halves_next_basic_attack():
    """Khi Máy chọn phòng thủ ở lượt 1, sát thương đánh thường ở lượt 2 giảm 50%."""
    with patch("services.battle_engine.choose_bot_action", return_value=ActionType.DEFEND):
        turn1 = client.post(
            "/api/battle/action",
            json={"battle_id": "demo-1", "action": "attack"},
        )
    assert turn1.status_code == 200
    assert turn1.json()["enemy"]["is_defending"] is True

    with patch("services.battle_engine.choose_bot_action", return_value=ActionType.ATTACK):
        turn2 = client.post(
            "/api/battle/action",
            json={"battle_id": "demo-1", "action": "attack"},
        )
    assert turn2.status_code == 200
    # Raw damage = 18 - 3 = 15 -> giảm 50% (chia nguyên) = 7
    assert turn2.json()["player_turn"]["damage_dealt"] == 7


def test_battle_not_found_returns_404():
    """Trả về 404 nếu battle_id không tồn tại."""
    response = client.post(
        "/api/battle/action",
        json={"battle_id": "khong-ton-tai", "action": "attack"},
    )
    assert response.status_code == 404


def test_unimplemented_action_returns_400():
    """Trả về 400 nếu gửi hành động ngoài 'attack' trong phạm vi SB-11."""
    response = client.post(
        "/api/battle/action",
        json={"battle_id": "demo-1", "action": "skill"},
    )
    assert response.status_code == 400

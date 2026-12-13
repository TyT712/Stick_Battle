"""Kiểm tra định dạng log trả về từ POST /api/battle/action.

Frontend (frontend/js/ui.js, hàm getLogClass) chọn màu từng dòng log dựa vào:
- dòng bắt đầu bằng tên Người chơi -> màu Người chơi
- dòng bắt đầu bằng tên Máy        -> màu Máy
- dòng cuối khi trận đã kết thúc   -> thông báo thắng / thua
Nếu backend đổi cách viết log thì các test này sẽ báo để sửa frontend cho khớp.
"""
import pytest

from models.battle_models import ActionResponse, StartBattleRequest
from services import battle_engine
from services.battle_engine import process_player_action, start_new_battle
from services.stage_generator import generate_enemy


@pytest.fixture(autouse=True)
def fixed_damage(monkeypatch):
    """Bỏ biến thiên ngẫu nhiên ±10% để sát thương cố định (Warrior đánh Warrior = 10)."""
    monkeypatch.setattr(battle_engine.random, "uniform", lambda a, b: 1.0)


@pytest.fixture
def battle():
    state = start_new_battle(
        StartBattleRequest(player_name="Kiếm Sĩ", character_type="warrior")
    )
    # Cố định Quái Màn 1 trung tính để kiểm tra định dạng log ổn định (không lệch bởi ai_profile/nội tại ngẫu nhiên)
    state["bot"] = {
        **generate_enemy(1),
        "skill_mp_cost": 25,
        "skill_level": 1,
        "turn_count": 0,
    }
    return state


def set_bot_rolls(monkeypatch, *rolls):
    """Ép các lần Máy tung xúc xắc ngẫu nhiên để chọn hành động mong muốn."""
    values = iter(rolls)
    monkeypatch.setattr(battle_engine.random, "random", lambda: next(values))


def test_attack_logs_player_line_then_bot_line(battle, monkeypatch):
    set_bot_rolls(monkeypatch, 0.9, 0.0)  # Máy đánh thường

    result = process_player_action(battle["battle_id"], "attack")
    logs = result["logs"]

    assert len(logs) == 2
    assert logs[0].startswith(result["player"]["name"])
    assert logs[1].startswith(result["bot"]["name"])
    ActionResponse(**result)  # logs phải là danh sách chuỗi đúng schema


def test_defend_logs_player_line_then_bot_line(battle, monkeypatch):
    set_bot_rolls(monkeypatch, 0.9, 0.0)

    result = process_player_action(battle["battle_id"], "defend")
    logs = result["logs"]

    assert len(logs) == 2
    assert logs[0].startswith(result["player"]["name"])
    assert "phòng thủ" in logs[0]
    assert logs[1].startswith(result["bot"]["name"])
    ActionResponse(**result)


@pytest.mark.parametrize(
    "rolls, bot_hp, keyword",
    [
        ((0.9, 0.0), 120, "đánh thường"),
        ((0.1,), 120, "dùng kỹ năng"),
        ((0.9, 0.9), 120, "phòng thủ"),
        ((0.5,), 35, "dùng bình máu"),  # HP Máy sau đòn của Người chơi < 30% => hồi máu
    ],
    ids=["may-danh-thuong", "may-dung-ky-nang", "may-phong-thu", "may-hoi-mau"],
)
def test_every_bot_action_log_starts_with_bot_name(
    battle, monkeypatch, rolls, bot_hp, keyword
):
    battle["bot"]["hp"] = bot_hp
    if keyword == "dùng bình máu":
        battle["bot"]["potions"] = 1
    set_bot_rolls(monkeypatch, *rolls)

    result = process_player_action(battle["battle_id"], "attack")
    bot_line = result["logs"][1]

    assert bot_line.startswith(result["bot"]["name"])
    assert keyword in bot_line


def test_player_win_last_log_is_victory_message(battle):
    battle["bot"]["hp"] = 5  # đòn đánh thường hạ gục Máy ngay

    result = process_player_action(battle["battle_id"], "attack")
    logs = result["logs"]

    assert result["status"] == "player_win"
    assert len(logs) == 2  # Máy bị hạ gục thì không đánh trả
    assert logs[0].startswith(result["player"]["name"])
    assert logs[-1] == (
        f'{result["bot"]["name"]} đã bị hạ gục. {result["player"]["name"]} chiến thắng!'
    )


def test_bot_win_last_log_is_defeat_message(battle, monkeypatch):
    battle["player"]["hp"] = 4  # đòn đánh trả của Quái Màn 1 (4 dmg) hạ gục Người chơi
    set_bot_rolls(monkeypatch, 0.9, 0.0)

    result = process_player_action(battle["battle_id"], "attack")
    logs = result["logs"]

    assert result["status"] == "bot_win"
    assert len(logs) == 3
    assert logs[0].startswith(result["player"]["name"])
    assert logs[1].startswith(result["bot"]["name"])
    assert logs[-1] == (
        f'{result["player"]["name"]} đã bị hạ gục. {result["bot"]["name"]} chiến thắng!'
    )
from fastapi import FastAPI
from fastapi.testclient import TestClient
import pytest

from models.battle_models import Fighter, StartBattleRequest
from routers.battle import router as battle_router
from services import bot_logic
from services import boss_sins
from services.battle_engine import (
    BATTLE_SESSIONS,
    _execute_bot_turn,
    start_new_battle,
    upgrade_battle_and_advance,
)
from services.normal_enemies import apply_normal_enemy_multipliers, load_normal_enemies
from services.stage_generator import generate_enemy

app = FastAPI()
app.include_router(battle_router)
client = TestClient(app)


def test_start_new_battle_uses_stage_generator_stage_1():
    """start_new_battle phải sinh Quái thường Màn 1 áp stat_multipliers từ stage_generator với turn_count=0."""
    battle = start_new_battle(
        StartBattleRequest(player_name="Linh", character_type="warrior")
    )
    bot = battle["bot"]
    templates = {enemy["id"]: enemy for enemy in load_normal_enemies()}
    assert bot["enemy_id"] in templates
    expected = apply_normal_enemy_multipliers(generate_enemy(1), templates[bot["enemy_id"]])

    assert battle["stage"] == 1
    assert bot["name"] == expected["name"]
    assert bot["is_boss"] is False
    assert bot["hp"] == expected["hp"]
    assert bot["atk"] == expected["atk"]
    assert bot["def_"] == expected["def_"]
    assert bot["turn_count"] == 0
    assert Fighter(**bot).enemy_id == bot["enemy_id"]


def test_api_battle_start_uses_stage_generator_stage_1():
    """POST /api/battle/start phải sinh Quái thường Màn 1 kèm metadata từ normal_enemies."""
    response = client.post(
        "/api/battle/start",
        json={"player_name": "Linh", "character_type": "warrior"},
    )
    assert response.status_code == 200
    data = response.json()
    bot = data["bot"]
    templates = {enemy["id"]: enemy for enemy in load_normal_enemies()}
    assert bot["enemy_id"] in templates
    expected = apply_normal_enemy_multipliers(generate_enemy(1), templates[bot["enemy_id"]])

    assert data["stage"] == 1
    assert bot["name"] == expected["name"]
    assert bot["hp"] == expected["hp"]
    assert bot["atk"] == expected["atk"]
    assert bot["def_"] == expected["def_"]
    assert bot["archetype"] == expected["archetype"]
    assert bot["theme_color"] == expected["theme_color"]
    assert bot["avatar_variant"] == expected["avatar_variant"]


def test_upgrade_to_stage_3_spawns_boss_with_reset_turn_count():
    """Qua Màn 3 phải sinh Boss Màn 3 với chỉ số Boss và turn_count=0."""
    battle = start_new_battle(
        StartBattleRequest(player_name="Linh", character_type="warrior")
    )
    battle["stage"] = 2
    battle["status"] = "player_win"

    upgraded = upgrade_battle_and_advance(battle["battle_id"], atk_points=1)
    boss = upgraded["bot"]

    assert upgraded["stage"] == 3
    assert boss["is_boss"] is True
    assert boss["sin_id"] == "pride"
    assert boss["name"] == "Valkov - Đại Tội Kiêu Ngạo"
    assert boss["hp"] == 157
    assert boss["atk"] == 20
    assert boss["def_"] == 5
    assert boss["potions"] == 1
    assert boss["turn_count"] == 0


@pytest.mark.parametrize("turn_count", [3, 6, 9])
def test_boss_always_uses_skill_every_3_turns_when_enough_mp(monkeypatch, turn_count):
    """Boss đủ MP phải chắc chắn dùng Skill ở mỗi lượt chia hết cho 3."""
    boss = {
        "name": "Boss Màn 3",
        "is_boss": True,
        "hp": 157,
        "max_hp": 157,
        "potions": 0,
        "atk": 19,
        "def_": 5,
        "mp": 60,
        "skill_mp_cost": 25,
    }
    player = {"name": "Player", "hp": 120, "max_hp": 120, "def_": 8}
    monkeypatch.setattr(bot_logic.random, "random", lambda: 0.99)

    result = bot_logic.bot_take_turn(boss, player, turn_count=turn_count)
    assert result["action"] == "skill"


@pytest.mark.parametrize("turn_count", [1, 2, 4, 5])
def test_boss_does_not_force_skill_on_non_multiple_of_3_turns(monkeypatch, turn_count):
    """Ở các lượt không chia hết cho 3, Boss không bị ép dùng Skill."""
    boss = {
        "name": "Boss Màn 3",
        "is_boss": True,
        "hp": 157,
        "max_hp": 157,
        "potions": 0,
        "atk": 19,
        "def_": 5,
        "mp": 60,
        "skill_mp_cost": 25,
    }
    player = {"name": "Player", "hp": 120, "max_hp": 120, "def_": 8}
    monkeypatch.setattr(bot_logic.random, "random", lambda: 0.5)
    monkeypatch.setattr(bot_logic, "calculate_damage", lambda *_: 10)

    result = bot_logic.bot_take_turn(boss, player, turn_count=turn_count)
    assert result["action"] == "attack"


def test_boss_falls_back_when_not_enough_mp_on_turn_3(monkeypatch):
    """Nếu lượt 3 nhưng Boss thiếu MP, Boss không dùng Skill mà xử lý bình thường."""
    boss = {
        "name": "Boss Màn 3",
        "is_boss": True,
        "hp": 157,
        "max_hp": 157,
        "potions": 0,
        "atk": 19,
        "def_": 5,
        "mp": 10,
        "skill_mp_cost": 25,
    }
    player = {"name": "Player", "hp": 120, "max_hp": 120, "def_": 8}
    monkeypatch.setattr(bot_logic.random, "random", lambda: 0.5)
    monkeypatch.setattr(bot_logic, "calculate_damage", lambda *_: 10)

    result = bot_logic.bot_take_turn(boss, player, turn_count=3)
    assert result["action"] == "attack"


def test_execute_bot_turn_counts_turns_and_triggers_boss_skill_on_3rd_turn(monkeypatch):
    """Tích hợp _execute_bot_turn: đếm lượt 1->2->3 và Boss tung Skill ở lượt 3."""
    battle = start_new_battle(
        StartBattleRequest(player_name="Linh", character_type="warrior")
    )
    battle["stage"] = 2
    battle["status"] = "player_win"
    upgraded = upgrade_battle_and_advance(battle["battle_id"])
    boss = BATTLE_SESSIONS[upgraded["battle_id"]]["bot"]
    player = BATTLE_SESSIONS[upgraded["battle_id"]]["player"]
    player["hp"] = 500
    player["max_hp"] = 500

    # Ép random = 0.5 để lượt 1, 2 đánh thường; đến lượt 3 luật Boss vẫn ép tung Skill
    monkeypatch.setattr(bot_logic.random, "random", lambda: 0.5)

    r1 = _execute_bot_turn(boss, player)
    r2 = _execute_bot_turn(boss, player)
    r3 = _execute_bot_turn(boss, player)

    assert r1["action"] == "attack"
    assert r2["action"] == "attack"
    assert boss["turn_count"] == 3
    assert r3["action"] == "skill"
    assert boss["mp"] == 60 - boss["skill_mp_cost"]


def test_boss_log_orders_start_passive_action_then_end_passive(monkeypatch):
    from services.stage_generator import generate_enemy

    boss = generate_enemy(9)
    boss["turn_count"] = 2
    boss["mp"] = 100
    boss["potions"] = 1
    player = {
        "name": "Hero",
        "hp": 300,
        "max_hp": 300,
        "def_": 5,
        "mp": 50,
        "potions": 1,
        "is_defending": False,
    }

    monkeypatch.setattr(
        boss_sins,
        "apply_boss_turn_start_passive",
        lambda _bot, _player: "NỘI TẠI ĐẦU LƯỢT",
    )
    monkeypatch.setattr(
        boss_sins,
        "apply_boss_turn_end_passive",
        lambda _bot: "NỘI TẠI CUỐI LƯỢT",
    )
    monkeypatch.setattr(
        "services.battle_engine.calculate_damage",
        lambda *_args: 20,
    )

    result = _execute_bot_turn(boss, player)
    message = result["message"]

    assert message.startswith(boss["name"])
    assert message.index("NỘI TẠI ĐẦU LƯỢT") < message.index("dùng kỹ năng")
    assert message.index("dùng kỹ năng") < message.index("NỘI TẠI CUỐI LƯỢT")

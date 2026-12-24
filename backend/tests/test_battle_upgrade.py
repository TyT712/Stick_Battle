import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from models.battle_models import StartBattleRequest, UpgradeResponse
from routers.battle import router as battle_router
from services.battle_engine import (
    BATTLE_SESSIONS,
    DEF_PER_POTENTIAL_POINT,
    NORMAL_STAGE_MP_RECOVERY_PERCENT,
    start_new_battle,
)
from services.normal_enemies import apply_normal_enemy_multipliers, load_normal_enemies
from services.stage_generator import generate_enemy


app = FastAPI()
app.include_router(battle_router)
client = TestClient(app)


@pytest.fixture(autouse=True)
def clear_sessions():
    BATTLE_SESSIONS.clear()
    yield
    BATTLE_SESSIONS.clear()


def _create_won_battle(stage: int = 1, player_hp: int = 60, player_mp: int = 10, potions: int = 0) -> dict:
    battle = start_new_battle(StartBattleRequest(player_name="Kiếm Sĩ", character_type="warrior"))
    battle["stage"] = stage
    battle["status"] = "player_win"
    battle["player"]["hp"] = player_hp
    battle["player"]["mp"] = player_mp
    battle["player"]["potions"] = potions
    return battle


def test_defense_gain_per_potential_point_is_three():
    assert DEF_PER_POTENTIAL_POINT == 3


def test_upgrade_normal_stage_applies_stats_restores_hp_mp_and_spawns_next_stage():
    # Màn 1, HP 60/120 (<= 70%) => có 3 Điểm Tiềm Năng, 0 Điểm Kỹ Năng
    battle = _create_won_battle(stage=1, player_hp=60, player_mp=10, potions=0)
    stage1_enemy_id = battle["bot"]["enemy_id"]

    response = client.post(
        "/api/battle/upgrade",
        json={
            "battle_id": battle["battle_id"],
            "hp_points": 1,
            "atk_points": 1,
            "def_points": 1,
            "mp_points": 0,
            "upgrade_skill": False,
        },
    )

    assert response.status_code == 200
    data = response.json()
    UpgradeResponse(**data)

    assert data["stage"] == 2
    assert data["status"] == "ongoing"
    assert data["turn"] == "player"

    # Kiểm tra cộng chỉ số (+15 HP, +3 ATK, +3 DEF), hồi đầy HP, hồi 50% Max MP (giữ MP dư) + bình máu
    player = data["player"]
    assert player["max_hp"] == 120 + 15
    assert player["hp"] == 120 + 15
    assert player["atk"] == 18 + 3
    assert player["def_"] == 8 + 3
    assert player["max_mp"] == 50
    assert player["mp"] == 10 + round(50 * NORMAL_STAGE_MP_RECOVERY_PERCENT) == 35  # 10 dư + 25
    assert player["potions"] == 1
    assert "hồi đầy HP và hồi 50% MP (+25 MP)." in " ".join(data["logs"])
    assert player["skill_level"] == 1

    # Kiểm tra Quái Màn 2 khớp hệ số quái thường trên nền stage_generator.generate_enemy(2)
    templates = {enemy["id"]: enemy for enemy in load_normal_enemies()}
    bot = data["bot"]
    assert bot["enemy_id"] in templates
    assert bot["enemy_id"] != stage1_enemy_id
    expected_enemy = apply_normal_enemy_multipliers(
        generate_enemy(2), templates[bot["enemy_id"]]
    )
    assert bot["name"] == expected_enemy["name"]
    assert bot["hp"] == expected_enemy["hp"]
    assert bot["max_hp"] == expected_enemy["max_hp"]
    assert bot["atk"] == expected_enemy["atk"]
    assert bot["def_"] == expected_enemy["def_"]
    assert bot["mp"] == expected_enemy["mp"]
    assert bot["max_mp"] == expected_enemy["max_mp"]
    assert bot["potions"] == expected_enemy["potions"]
    assert bot["is_boss"] is False


def test_upgrade_normal_stage_with_high_hp_bonus_allows_4_points():
    # Màn 1, HP 100/120 (> 70%) => có 3 + 1 = 4 Điểm Tiềm Năng
    battle = _create_won_battle(stage=1, player_hp=100, player_mp=20, potions=0)

    response = client.post(
        "/api/battle/upgrade",
        json={
            "battle_id": battle["battle_id"],
            "hp_points": 1,
            "atk_points": 1,
            "def_points": 1,
            "mp_points": 1,
            "upgrade_skill": False,
        },
    )

    assert response.status_code == 200
    player = response.json()["player"]
    assert player["max_hp"] == 135
    assert player["atk"] == 21
    assert player["def_"] == 11
    assert player["max_mp"] == 60
    # Hồi 50% tính trên Max MP mới (60): 20 dư + round(60 * 0.50) = 50
    assert player["mp"] == 20 + round(60 * NORMAL_STAGE_MP_RECOVERY_PERCENT) == 50


def _upgrade_player(battle: dict, **points) -> dict:
    payload = {"battle_id": battle["battle_id"], "upgrade_skill": False, **points}
    response = client.post("/api/battle/upgrade", json=payload)
    assert response.status_code == 200
    return response.json()


def test_upgrade_normal_stage_keeps_leftover_mp_and_adds_50_percent_of_max_mp():
    battle = _create_won_battle(stage=1, player_hp=60, player_mp=7)

    data = _upgrade_player(battle, hp_points=3)

    # Max MP = 50: round(50 * 0.50) = 25 => 7 + 25, không hồi đầy
    assert data["player"]["max_mp"] == 50
    assert data["player"]["mp"] == 32
    assert data["player"]["hp"] == data["player"]["max_hp"]


def test_upgrade_normal_stage_mp_recovery_never_exceeds_max_mp():
    battle = _create_won_battle(stage=1, player_hp=60, player_mp=45)

    data = _upgrade_player(battle, hp_points=3)

    assert data["player"]["mp"] == data["player"]["max_mp"] == 50
    # Chỉ hồi phần còn thiếu (5 MP), log ghi đúng lượng MP thực nhận
    assert "(+5 MP)" in " ".join(data["logs"])


def test_upgrade_normal_stage_with_empty_mp_recovers_exactly_50_percent():
    battle = _create_won_battle(stage=1, player_hp=60, player_mp=0)

    data = _upgrade_player(battle, hp_points=3)

    assert data["player"]["mp"] == round(50 * 0.50) == 25


def test_upgrade_boss_stage_fully_restores_mp_and_hp():
    battle = _create_won_battle(stage=3, player_hp=10, player_mp=0)

    # HP 10/120 (<= 70%) => Boss chỉ có 5 Điểm Tiềm Năng
    data = _upgrade_player(battle, hp_points=2, atk_points=1, def_points=1, mp_points=1)

    assert data["player"]["max_mp"] == 60
    assert data["player"]["mp"] == 60  # hồi đầy 100% Max MP mới
    assert data["player"]["hp"] == data["player"]["max_hp"]
    assert "hồi đầy HP/MP." in " ".join(data["logs"])
    assert "50% MP" not in " ".join(data["logs"])


def test_upgrade_boss_stage_allows_skill_level_up_and_5_plus_1_points():
    # Màn 3 (Boss), HP 100/120 (> 70%) => 5 + 1 = 6 Điểm Tiềm Năng và 1 Điểm Kỹ Năng
    battle = _create_won_battle(stage=3, player_hp=100, player_mp=5, potions=0)

    response = client.post(
        "/api/battle/upgrade",
        json={
            "battle_id": battle["battle_id"],
            "hp_points": 2,
            "atk_points": 2,
            "def_points": 1,
            "mp_points": 1,
            "upgrade_skill": True,
        },
    )

    assert response.status_code == 200
    data = response.json()
    assert data["stage"] == 4
    assert data["player"]["max_hp"] == 120 + 30
    assert data["player"]["atk"] == 18 + 6
    assert data["player"]["def_"] == 8 + 3
    assert data["player"]["max_mp"] == 50 + 10
    assert data["player"]["skill_level"] == 2

    templates = {enemy["id"]: enemy for enemy in load_normal_enemies()}
    expected_enemy = apply_normal_enemy_multipliers(
        generate_enemy(4), templates[data["bot"]["enemy_id"]]
    )
    assert data["bot"]["name"] == expected_enemy["name"]
    assert data["bot"]["hp"] == expected_enemy["hp"]


def test_upgrade_preserves_difficulty_when_spawning_next_enemy():
    battle = start_new_battle(
        StartBattleRequest(
            player_name="Kiếm Sĩ",
            character_type="warrior",
            difficulty="easy",
        )
    )
    battle["status"] = "player_win"
    battle["player"]["hp"] = 60

    response = client.post(
        "/api/battle/upgrade",
        json={"battle_id": battle["battle_id"]},
    )

    assert response.status_code == 200
    upgraded_data = response.json()
    assert upgraded_data["difficulty"] == "easy"
    templates = {enemy["id"]: enemy for enemy in load_normal_enemies()}
    expected_easy = apply_normal_enemy_multipliers(
        generate_enemy(2, "easy"), templates[upgraded_data["bot"]["enemy_id"]]
    )
    assert upgraded_data["bot"]["hp"] == expected_easy["hp"]


def test_upgrade_rejects_exceeding_potential_points():
    # Màn 1, HP 60/120 => chỉ có 3 điểm, gửi 4 điểm phải báo 400
    battle = _create_won_battle(stage=1, player_hp=60)

    response = client.post(
        "/api/battle/upgrade",
        json={
            "battle_id": battle["battle_id"],
            "hp_points": 2,
            "atk_points": 2,
        },
    )

    assert response.status_code == 400
    assert "vượt quá" in response.json()["detail"]


def test_upgrade_rejects_skill_upgrade_on_non_boss_stage():
    # Màn 2 không phải Boss => không có Điểm Kỹ Năng
    battle = _create_won_battle(stage=2, player_hp=100)

    response = client.post(
        "/api/battle/upgrade",
        json={
            "battle_id": battle["battle_id"],
            "hp_points": 1,
            "upgrade_skill": True,
        },
    )

    assert response.status_code == 400
    assert "Boss" in response.json()["detail"]


def test_upgrade_rejects_negative_points_with_422():
    battle = _create_won_battle(stage=1, player_hp=100)

    response = client.post(
        "/api/battle/upgrade",
        json={
            "battle_id": battle["battle_id"],
            "atk_points": -1,
        },
    )

    assert response.status_code == 422


def test_upgrade_rejects_unknown_battle_id_with_404():
    response = client.post(
        "/api/battle/upgrade",
        json={
            "battle_id": "khong-ton-tai",
            "hp_points": 1,
        },
    )

    assert response.status_code == 404


def test_upgrade_rejects_when_battle_not_won_or_already_upgraded():
    # Đang ongoing không được nâng cấp
    battle = start_new_battle(StartBattleRequest(character_type="warrior"))
    res_ongoing = client.post(
        "/api/battle/upgrade",
        json={"battle_id": battle["battle_id"], "hp_points": 1},
    )
    assert res_ongoing.status_code == 400

    # Thắng xong nâng cấp 1 lần thành công, gọi lần 2 phải bị chặn (status đã chuyển về ongoing)
    battle["status"] = "player_win"
    res_first = client.post(
        "/api/battle/upgrade",
        json={"battle_id": battle["battle_id"], "hp_points": 1},
    )
    assert res_first.status_code == 200

    res_second = client.post(
        "/api/battle/upgrade",
        json={"battle_id": battle["battle_id"], "hp_points": 1},
    )
    assert res_second.status_code == 400


def test_action_win_returns_stage_reward_and_start_sets_character_type():
    start_res = client.post(
        "/api/battle/start",
        json={"player_name": "An", "character_type": "mage"},
    )
    assert start_res.status_code == 200
    started = start_res.json()
    assert started["player"]["character_type"] == "mage"

    # Đưa HP quái về 1 để 1 đòn đánh thường thắng ngay với 100% HP (> 70% => +4 điểm)
    session = BATTLE_SESSIONS[started["battle_id"]]
    session["bot"]["hp"] = 1

    action_res = client.post(
        "/api/battle/action",
        json={"battle_id": started["battle_id"], "action": "attack"},
    )
    assert action_res.status_code == 200
    action_data = action_res.json()
    assert action_data["status"] == "player_win"
    assert action_data["reward"] is not None
    assert action_data["reward"]["stage"] == 1
    assert action_data["reward"]["is_boss"] is False
    assert action_data["reward"]["has_high_hp_bonus"] is True
    assert action_data["reward"]["potential_points"] == 4
    assert action_data["reward"]["skill_points"] == 0

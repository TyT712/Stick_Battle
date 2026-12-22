import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from models.battle_models import ActionResponse
from routers.battle import router as battle_router
from services.battle_engine import BATTLE_SESSIONS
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


def test_start_battle_returns_ongoing_and_saves_session():
    response = client.post(
        "/api/battle/start",
        json={"player_name": "Kiếm Sĩ", "character_type": "warrior"},
    )

    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ongoing"
    assert data["stage"] == 1
    assert data["difficulty"] == "normal"
    assert data["turn"] == "player"
    assert data["battle_id"] in BATTLE_SESSIONS
    assert BATTLE_SESSIONS[data["battle_id"]]["difficulty"] == "normal"
    assert data["player"]["hp"] == 120
    assert data["player"]["def_"] == 8
    templates = {enemy["id"]: enemy for enemy in load_normal_enemies()}
    expected_bot = apply_normal_enemy_multipliers(
        generate_enemy(1), templates[data["bot"]["enemy_id"]]
    )
    assert data["bot"]["hp"] == expected_bot["hp"]


def test_start_battle_log_uses_generated_enemy_name():
    response = client.post(
        "/api/battle/start",
        json={"player_name": "Kiếm Sĩ", "character_type": "warrior"},
    )

    assert response.status_code == 200
    data = response.json()
    assert "Quái Thường" not in "\n".join(data["logs"])
    assert f"Đối thủ của bạn ở Màn 1 là {data['bot']['name']}." in data["logs"]


def test_defend_action_response_contains_combat_events():
    started = client.post(
        "/api/battle/start",
        json={"player_name": "P1", "character_type": "warrior"},
    ).json()
    battle = BATTLE_SESSIONS[started["battle_id"]]
    battle["player"]["mp"] = 10

    response = client.post(
        "/api/battle/action",
        json={"battle_id": started["battle_id"], "action": "defend"},
    )

    assert response.status_code == 200
    data = response.json()
    assert "events" in data
    assert any(
        event["phase"] == "player"
        and event["target"] == "player"
        and event["type"] == "defend"
        for event in data["events"]
    )
    assert any(
        event["phase"] == "player"
        and event["target"] == "player"
        and event["type"] == "mp"
        for event in data["events"]
    )


def test_start_battle_saves_selected_difficulty_for_later_responses():
    response = client.post(
        "/api/battle/start",
        json={
            "player_name": "P1",
            "character_type": "warrior",
            "difficulty": "nightmare",
        },
    )

    assert response.status_code == 200
    data = response.json()
    battle_id = data["battle_id"]
    assert data["difficulty"] == "nightmare"
    assert BATTLE_SESSIONS[battle_id]["difficulty"] == "nightmare"
    templates = {enemy["id"]: enemy for enemy in load_normal_enemies()}
    expected_bot = apply_normal_enemy_multipliers(
        generate_enemy(1, "nightmare"), templates[data["bot"]["enemy_id"]]
    )
    assert data["bot"]["hp"] == expected_bot["hp"]

    action_response = client.post(
        "/api/battle/action",
        json={"battle_id": battle_id, "action": "attack"},
    )

    assert action_response.status_code == 200
    assert action_response.json()["difficulty"] == "nightmare"


def test_nightmare_boss_reward_includes_extra_potential_point():
    started = client.post(
        "/api/battle/start",
        json={"difficulty": "nightmare"},
    ).json()
    battle = BATTLE_SESSIONS[started["battle_id"]]
    battle["stage"] = 3
    battle["player"]["hp"] = 60
    battle["bot"]["hp"] = 1

    response = client.post(
        "/api/battle/action",
        json={"battle_id": started["battle_id"], "action": "attack"},
    )

    assert response.status_code == 200
    assert response.json()["reward"]["potential_points"] == 6


def test_start_battle_rejects_unsupported_difficulty():
    response = client.post(
        "/api/battle/start",
        json={"difficulty": "impossible"},
    )

    assert response.status_code == 422


def test_start_battle_generates_unique_battle_ids():
    first = client.post(
        "/api/battle/start",
        json={"player_name": "P1", "character_type": "warrior"},
    ).json()
    second = client.post(
        "/api/battle/start",
        json={"player_name": "P2", "character_type": "archer"},
    ).json()

    assert first["battle_id"] != second["battle_id"]
    assert first["battle_id"] in BATTLE_SESSIONS
    assert second["battle_id"] in BATTLE_SESSIONS


def test_battle_action_attack_and_defend_work_with_started_session():
    started = client.post(
        "/api/battle/start",
        json={"player_name": "Kiếm Sĩ", "character_type": "warrior"},
    ).json()
    battle_id = started["battle_id"]

    attack_res = client.post(
        "/api/battle/action",
        json={"battle_id": battle_id, "action": "attack"},
    )
    assert attack_res.status_code == 200
    attack_data = attack_res.json()
    ActionResponse(**attack_data)
    assert attack_data["bot"]["hp"] < started["bot"]["hp"]
    assert len(attack_data["logs"]) >= 1

    # Giảm MP để kiểm tra defend hồi MP
    BATTLE_SESSIONS[battle_id]["player"]["mp"] = 10
    defend_res = client.post(
        "/api/battle/action",
        json={"battle_id": battle_id, "action": "defend"},
    )
    assert defend_res.status_code == 200
    defend_data = defend_res.json()
    ActionResponse(**defend_data)
    assert defend_data["player"]["mp"] == 30


def test_battle_action_skill_and_heal_work_with_started_session():
    started = client.post(
        "/api/battle/start",
        json={"player_name": "Kiếm Sĩ", "character_type": "warrior"},
    ).json()
    battle_id = started["battle_id"]

    skill_res = client.post(
        "/api/battle/action",
        json={"battle_id": battle_id, "action": "skill"},
    )
    assert skill_res.status_code == 200
    skill_data = skill_res.json()
    ActionResponse(**skill_data)
    assert skill_data["player"]["mp"] == started["player"]["mp"] - 25
    assert skill_data["bot"]["hp"] < started["bot"]["hp"]

    # Đảm bảo player bị mất máu để kiểm tra heal (cố định sát thương bot tránh chí mạng ngẫu nhiên)
    BATTLE_SESSIONS[battle_id]["player"]["hp"] = 80
    BATTLE_SESSIONS[battle_id]["bot"]["atk"] = 12
    BATTLE_SESSIONS[battle_id]["bot"]["passive"] = None
    heal_res = client.post(
        "/api/battle/action",
        json={"battle_id": battle_id, "action": "heal"},
    )
    assert heal_res.status_code == 200
    heal_data = heal_res.json()
    ActionResponse(**heal_data)
    assert heal_data["player"]["potions"] == 0
    assert heal_data["player"]["hp"] >= 90


def test_battle_action_heal_out_of_potions_returns_400():
    started = client.post(
        "/api/battle/start",
        json={"player_name": "Kiếm Sĩ", "character_type": "warrior"},
    ).json()
    battle_id = started["battle_id"]
    BATTLE_SESSIONS[battle_id]["player"]["hp"] = 50
    BATTLE_SESSIONS[battle_id]["player"]["potions"] = 0

    res = client.post(
        "/api/battle/action",
        json={"battle_id": battle_id, "action": "heal"},
    )

    assert res.status_code == 400
    assert "hết bình máu" in res.json()["detail"]


def test_battle_action_skill_not_enough_mp_returns_400():
    started = client.post(
        "/api/battle/start",
        json={"player_name": "Kiếm Sĩ", "character_type": "warrior"},
    ).json()
    battle_id = started["battle_id"]
    BATTLE_SESSIONS[battle_id]["player"]["mp"] = 5

    res = client.post(
        "/api/battle/action",
        json={"battle_id": battle_id, "action": "skill"},
    )

    assert res.status_code == 400
    assert "Không đủ MP" in res.json()["detail"]


def test_battle_action_unknown_battle_id_returns_404():
    res = client.post(
        "/api/battle/action",
        json={"battle_id": "khong-ton-tai", "action": "attack"},
    )

    assert res.status_code == 404

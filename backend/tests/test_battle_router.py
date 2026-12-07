import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from models.battle_models import ActionResponse
from routers.battle import router as battle_router
from services.battle_engine import BATTLE_SESSIONS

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
    assert data["turn"] == "player"
    assert data["battle_id"] in BATTLE_SESSIONS
    assert data["player"]["hp"] == 120
    assert data["player"]["def_"] == 8
    assert data["bot"]["hp"] == 75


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


@pytest.mark.parametrize("unsupported_action", ["skill", "heal"])
def test_battle_action_unsupported_actions_return_400(unsupported_action):
    started = client.post(
        "/api/battle/start",
        json={"player_name": "Kiếm Sĩ", "character_type": "warrior"},
    ).json()

    res = client.post(
        "/api/battle/action",
        json={"battle_id": started["battle_id"], "action": unsupported_action},
    )

    assert res.status_code == 400
    assert "chưa được hỗ trợ" in res.json()["detail"]


def test_battle_action_unknown_battle_id_returns_404():
    res = client.post(
        "/api/battle/action",
        json={"battle_id": "khong-ton-tai", "action": "attack"},
    )

    assert res.status_code == 404

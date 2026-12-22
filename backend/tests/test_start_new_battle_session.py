import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from models.battle_models import CombatEvent, StartBattleRequest
from pydantic import ValidationError
from routers.battle import router as battle_router
from services.battle_engine import (
    BATTLE_SESSIONS,
    BattleError,
    load_character_config,
    process_player_action,
    start_new_battle,
    upgrade_battle_and_advance,
)


app = FastAPI()
app.include_router(battle_router)
client = TestClient(app)


@pytest.fixture(autouse=True)
def clear_sessions():
    BATTLE_SESSIONS.clear()
    yield
    BATTLE_SESSIONS.clear()


def test_start_new_battle_returns_the_stored_session():
    battle = start_new_battle(StartBattleRequest())

    assert battle is BATTLE_SESSIONS[battle["battle_id"]]


def test_combat_event_schema_limits_targets_and_amount_type():
    event = CombatEvent(
        phase="bot",
        target="bot",
        type="shield",
        amount=-15,
        is_crit=False,
    )
    assert event.amount == -15

    with pytest.raises(ValidationError):
        CombatEvent(
            phase="bot",
            target="arena",
            type="shield",
            amount=-15,
        )


def test_character_config_returns_a_deep_copy_and_cache_can_be_cleared():
    load_character_config.cache_clear()
    first = load_character_config("warrior")
    first["stats"]["hp"] = 999

    second = load_character_config("warrior")

    assert second["stats"]["hp"] == 120


def test_top_level_changes_on_returned_battle_reach_the_session():
    battle = start_new_battle(StartBattleRequest())
    battle["status"] = "player_win"
    battle["stage"] = 3
    battle["reward"] = {"potential_points": 3, "skill_points": 0, "is_boss": False}

    session = BATTLE_SESSIONS[battle["battle_id"]]
    assert session["status"] == "player_win"
    assert session["stage"] == 3
    assert session["reward"]["potential_points"] == 3


def test_replacing_bot_on_returned_battle_changes_the_real_session():
    battle = start_new_battle(StartBattleRequest())
    new_bot = {**battle["bot"], "name": "Quai Thay The"}
    battle["bot"] = new_bot

    assert BATTLE_SESSIONS[battle["battle_id"]]["bot"] is new_bot


def test_status_set_on_returned_battle_stops_further_actions():
    battle = start_new_battle(StartBattleRequest())
    battle["status"] = "player_win"

    with pytest.raises(BattleError) as error:
        process_player_action(battle["battle_id"], "attack")

    assert error.value.status_code == 400


def test_stage_set_on_returned_battle_is_used_when_upgrading():
    battle = start_new_battle(StartBattleRequest())
    battle["status"] = "player_win"
    battle["stage"] = 3
    battle["reward"] = {"potential_points": 0, "skill_points": 0, "is_boss": False}

    upgrade_battle_and_advance(battle["battle_id"])

    assert BATTLE_SESSIONS[battle["battle_id"]]["stage"] == 4


def test_each_started_battle_has_its_own_session():
    first = start_new_battle(StartBattleRequest())
    second = start_new_battle(StartBattleRequest())
    first["status"] = "player_win"

    assert first["battle_id"] != second["battle_id"]
    assert BATTLE_SESSIONS[second["battle_id"]]["status"] == "ongoing"


def test_start_endpoint_response_still_has_boss_turn_forecast_field():
    response = client.post("/api/battle/start", json={})

    assert response.status_code == 200
    data = response.json()
    assert "boss_turns_until_skill" in data
    assert data["boss_turns_until_skill"] is None
    assert data["battle_id"] in BATTLE_SESSIONS

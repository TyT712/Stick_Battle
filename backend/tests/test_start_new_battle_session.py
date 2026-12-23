import pytest
from concurrent.futures import ThreadPoolExecutor
from fastapi import FastAPI
from fastapi.testclient import TestClient

from models.battle_models import CombatEvent, StartBattleRequest
from pydantic import ValidationError
from routers.battle import router as battle_router
from services import battle_engine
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


def test_action_response_uses_battle_turn_count_not_bot_turn_count():
    battle = start_new_battle(StartBattleRequest())
    battle_id = battle["battle_id"]
    battle["bot"]["turn_count"] = 7

    response = process_player_action(battle_id, "defend")

    assert response["turn_count"] == 1
    assert response["bot"]["turn_count"] == battle["bot"]["turn_count"]


def test_start_endpoint_response_still_has_boss_turn_forecast_field():
    response = client.post("/api/battle/start", json={})

    assert response.status_code == 200
    data = response.json()
    assert "boss_turns_until_skill" in data
    assert data["boss_turns_until_skill"] is None
    assert data["battle_id"] in BATTLE_SESSIONS


def test_concurrent_upgrade_requests_apply_one_upgrade():
    battle = start_new_battle(StartBattleRequest())
    battle_id = battle["battle_id"]
    battle["status"] = "player_win"
    battle["reward"] = {
        "potential_points": 3,
        "skill_points": 0,
        "is_boss": False,
    }
    battle["stage"] = 1
    max_hp_before = battle["player"]["max_hp"]

    def run_upgrade():
        return upgrade_battle_and_advance(
            battle_id,
            hp_points=1,
        )

    with ThreadPoolExecutor(max_workers=2) as executor:
        futures = [executor.submit(run_upgrade) for _ in range(2)]
        results = []
        errors = []
        for future in futures:
            try:
                results.append(future.result())
            except BattleError as error:
                errors.append(error)

    session = BATTLE_SESSIONS[battle_id]
    assert len(results) == 1
    assert len(errors) == 1
    assert session["stage"] == 2
    assert session["player"]["max_hp"] == max_hp_before + 15


def test_concurrent_action_requests_do_not_change_session_twice():
    battle = start_new_battle(StartBattleRequest())
    battle_id = battle["battle_id"]
    battle["bot"]["hp"] = 1
    battle["status"] = "ongoing"
    max_hp_before = battle["player"]["max_hp"]

    def run_action():
        return process_player_action(battle_id, "attack")

    with ThreadPoolExecutor(max_workers=2) as executor:
        futures = [executor.submit(run_action) for _ in range(2)]
        outcomes = []
        errors = []
        for future in futures:
            try:
                outcomes.append(future.result())
            except BattleError as error:
                errors.append(error)

    session = BATTLE_SESSIONS[battle_id]
    assert len(outcomes) == 1
    assert len(errors) == 1
    assert session["status"] == "player_win"
    assert session["player"]["max_hp"] == max_hp_before


def test_cleanup_removes_ttl_expired_sessions_only():
    now = 10_000.0
    expired = {"last_accessed_at": now - battle_engine.SESSION_TTL_SECONDS - 1}
    live = {"last_accessed_at": now - battle_engine.SESSION_TTL_SECONDS + 1}
    battle_engine.BATTLE_SESSIONS["expired"] = expired
    battle_engine.BATTLE_SESSIONS["live"] = live

    battle_engine._cleanup_stale_sessions(now=now)

    assert "expired" not in battle_engine.BATTLE_SESSIONS
    assert "live" in battle_engine.BATTLE_SESSIONS


def test_cleanup_keeps_lru_limit_1000_and_in_use_session():
    battle_engine.BATTLE_SESSIONS.clear()
    for index in range(1001):
        battle_engine.BATTLE_SESSIONS[f"session-{index}"] = {
            "last_accessed_at": float(index),
        }

    in_use_id = "session-1000"
    lock = battle_engine._acquire_battle_lock(in_use_id)
    try:
        battle_engine._cleanup_stale_sessions(now=2000.0)
        assert len(battle_engine.BATTLE_SESSIONS) == 1000
        assert in_use_id in battle_engine.BATTLE_SESSIONS
    finally:
        battle_engine._release_battle_lock(in_use_id, lock)

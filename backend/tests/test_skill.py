from services import battle_engine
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
            "max_mp": 50,
        },
        "bot": {
            "name": "Máy",
            "hp": 100,
            "max_hp": 100,
        },
        "logs": [],
    }

    updated_state = handle_skill_action(mock_battle_state, "fireball")

    assert updated_state["player"]["mp"] == 25
    assert updated_state["bot"]["hp"] == 65
    assert updated_state["error"] is None
    assert len(updated_state["logs"]) == 1
    assert updated_state["logs"][0]["action"] == "skill"


def test_skill_action_uses_fighter_stats_and_respects_bot_defend(monkeypatch):
    monkeypatch.setattr(battle_engine.random, "uniform", lambda a, b: 1.0)
    mock_battle_state = {
        "battle_id": "test-uuid-456",
        "status": "ongoing",
        "turn": 2,
        "player": {
            "name": "Stickman",
            "hp": 120,
            "max_hp": 120,
            "atk": 18,
            "mp": 50,
            "max_mp": 50,
            "skill_mp_cost": 25,
            "skill_level": 1,
        },
        "bot": {
            "name": "Máy",
            "hp": 100,
            "max_hp": 100,
            "def_": 8,
            "is_defending": True,
        },
        "logs": [],
    }

    # int(18 * 1.8) = 32 -> raw = 32 - 8 = 24 -> bot defend halves to 12
    updated_state = handle_skill_action(mock_battle_state)

    assert updated_state["player"]["mp"] == 25
    assert updated_state["bot"]["hp"] == 88
    assert updated_state["bot"]["is_defending"] is False
    assert updated_state["error"] is None
    assert updated_state["logs"][0]["effects"] == [
        {"type": "damage", "target": "bot", "amount": 12},
        {"type": "mana_cost", "target": "player", "amount": 25},
    ]


def test_skill_action_not_enough_mp():
    mock_battle_state = {
        "battle_id": "test-uuid-456",
        "status": "ongoing",
        "turn": 1,
        "player": {
            "name": "Stickman",
            "hp": 100,
            "max_hp": 100,
            "mp": 10,
            "max_mp": 50,
        },
        "bot": {
            "name": "Máy",
            "hp": 100,
            "max_hp": 100,
        },
        "logs": [],
    }

    updated_state = handle_skill_action(mock_battle_state, "fireball")

    assert updated_state["error"] == "NOT_ENOUGH_MP"
    assert updated_state["player"]["mp"] == 10
    assert updated_state["bot"]["hp"] == 100
    assert updated_state["logs"] == []

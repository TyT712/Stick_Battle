from services.battle_engine import handle_heal_action


def _make_battle_state(hp: int, max_hp: int = 100, potions: int = 1, turn: int = 1) -> dict:
    return {
        "battle_id": "test-uuid-789",
        "status": "ongoing",
        "turn": turn,
        "player": {
            "name": "Stickman",
            "hp": hp,
            "max_hp": max_hp,
            "potions": potions,
        },
        "bot": {
            "name": "Máy",
            "hp": 100,
            "max_hp": 100,
        },
        "logs": [],
    }


def test_heal_action_success():
    mock_battle_state = _make_battle_state(hp=40, max_hp=100, potions=2, turn=3)

    updated_state = handle_heal_action(mock_battle_state)

    assert updated_state["player"]["hp"] == 70
    assert updated_state["player"]["potions"] == 1
    assert updated_state["error"] is None
    assert len(updated_state["logs"]) == 1

    log = updated_state["logs"][0]
    assert log["turn"] == 3
    assert log["actor"] == "player"
    assert log["action"] == "heal"
    assert log["effects"] == [
        {"type": "heal", "target": "player", "amount": 30},
        {"type": "item_consume", "target": "player", "amount": 1},
    ]


def test_heal_action_caps_hp_at_max_hp():
    mock_battle_state = _make_battle_state(hp=85, max_hp=100, potions=1)

    updated_state = handle_heal_action(mock_battle_state)

    assert updated_state["player"]["hp"] == 100
    assert updated_state["player"]["potions"] == 0
    assert updated_state["error"] is None
    assert len(updated_state["logs"]) == 1
    assert updated_state["logs"][0]["effects"][0] == {
        "type": "heal",
        "target": "player",
        "amount": 15,
    }


def test_heal_action_out_of_potions():
    mock_battle_state = _make_battle_state(hp=70, max_hp=100, potions=0)

    updated_state = handle_heal_action(mock_battle_state)

    assert updated_state["error"] == "OUT_OF_POTIONS"
    assert updated_state["player"]["hp"] == 70
    assert updated_state["player"]["potions"] == 0
    assert updated_state["logs"] == []


def test_heal_action_when_hp_already_full():
    mock_battle_state = _make_battle_state(hp=100, max_hp=100, potions=2)

    updated_state = handle_heal_action(mock_battle_state)

    assert updated_state["error"] == "HP_ALREADY_FULL"
    assert updated_state["player"]["hp"] == 100
    assert updated_state["player"]["potions"] == 2
    assert updated_state["logs"] == []


def test_heal_action_clears_previous_error_on_success():
    mock_battle_state = _make_battle_state(hp=50, max_hp=100, potions=1)
    mock_battle_state["error"] = "OUT_OF_POTIONS"

    updated_state = handle_heal_action(mock_battle_state)

    assert updated_state["error"] is None
    assert updated_state["player"]["hp"] == 80
    assert updated_state["player"]["potions"] == 0

import json

import pytest

from services import battle_engine, relic_engine
from services.battle_engine import (
    process_player_action,
    start_new_battle,
    upgrade_battle_and_advance,
)
from models.battle_models import ActionResponse, StartBattleRequest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from routers.battle import router as battle_router


app = FastAPI()
app.include_router(battle_router)
client = TestClient(app)


def test_roll_boss_relics_returns_three_unique_unowned_relics(monkeypatch):
    monkeypatch.setattr(
        relic_engine.random,
        "sample",
        lambda population, k: population[:k],
    )

    choices = relic_engine.roll_boss_relics(["vampiric_ring"])

    assert len(choices) == 3
    assert len({relic["id"] for relic in choices}) == 3
    assert "vampiric_ring" not in {relic["id"] for relic in choices}
    assert all({"id", "name", "description", "effect"} <= relic.keys() for relic in choices)


def test_roll_boss_relics_returns_remaining_relics_when_fewer_than_three(monkeypatch):
    monkeypatch.setattr(
        relic_engine.random,
        "sample",
        lambda population, k: population[:k],
    )
    with relic_engine.RELICS_FILE.open("r", encoding="utf-8") as file:
        all_relic_ids = [relic["id"] for relic in json.load(file)]
    owned_ids = all_relic_ids[:-2]

    choices = relic_engine.roll_boss_relics(owned_ids)

    assert {relic["id"] for relic in choices} == set(all_relic_ids[-2:])


def test_boss_win_includes_relic_choices_but_normal_win_does_not_roll(monkeypatch):
    calls = []

    def fake_roll(owned_ids):
        calls.append(owned_ids)
        return [{"id": "test_relic", "name": "Test relic"}]

    monkeypatch.setattr(battle_engine, "roll_boss_relics", fake_roll)
    battle = start_new_battle(StartBattleRequest())
    battle["stage"] = 3
    battle["bot"]["hp"] = 1
    battle["player"]["relics"] = ["already_owned"]

    boss_result = process_player_action(battle["battle_id"], "attack")

    assert boss_result["reward"]["relic_choices"] == [
        {"id": "test_relic", "name": "Test relic"}
    ]
    assert ActionResponse(**boss_result).model_dump()["reward"]["relic_choices"] == [
        {"id": "test_relic", "name": "Test relic"}
    ]
    assert calls == [["already_owned"]]

    normal_battle = start_new_battle(StartBattleRequest())
    normal_battle["bot"]["hp"] = 1
    normal_result = process_player_action(normal_battle["battle_id"], "attack")

    assert "relic_choices" not in normal_result["reward"]
    assert ActionResponse(**normal_result).model_dump()["reward"]["relic_choices"] == []
    assert calls == [["already_owned"]]


def _create_won_boss_battle():
    battle = start_new_battle(StartBattleRequest())
    battle["stage"] = 3
    battle["status"] = "player_win"
    battle["reward"] = {
        "is_boss": True,
        "potential_points": 5,
        "skill_points": 1,
        "relic_choices": [
            {"id": "vampiric_ring"},
            {"id": "thorn_armor"},
        ],
    }
    return battle


def test_upgrade_saves_selected_boss_relic_to_player():
    battle = _create_won_boss_battle()

    response = client.post(
        "/api/battle/upgrade",
        json={
            "battle_id": battle["battle_id"],
            "selected_relic_id": "vampiric_ring",
        },
    )

    assert response.status_code == 200
    assert response.json()["player"]["relics"] == ["vampiric_ring"]
    assert battle["player"]["relics"] == ["vampiric_ring"]


def test_upgrade_rejects_relic_selection_on_normal_stage():
    battle = start_new_battle(StartBattleRequest())
    battle["status"] = "player_win"
    battle["reward"] = {
        "is_boss": False,
        "potential_points": 3,
        "skill_points": 0,
    }

    response = client.post(
        "/api/battle/upgrade",
        json={
            "battle_id": battle["battle_id"],
            "selected_relic_id": "vampiric_ring",
        },
    )

    assert response.status_code == 400
    assert battle["player"]["relics"] == []


def test_upgrade_rejects_unoffered_or_already_owned_relic():
    battle = _create_won_boss_battle()
    invalid_response = client.post(
        "/api/battle/upgrade",
        json={
            "battle_id": battle["battle_id"],
            "selected_relic_id": "not_offered",
        },
    )
    assert invalid_response.status_code == 400
    assert battle["player"]["relics"] == []

    battle["player"]["relics"].append("vampiric_ring")
    battle["status"] = "player_win"
    duplicate_response = client.post(
        "/api/battle/upgrade",
        json={
            "battle_id": battle["battle_id"],
            "selected_relic_id": "vampiric_ring",
        },
    )
    assert duplicate_response.status_code == 400
    assert battle["player"]["relics"] == ["vampiric_ring"]


def test_vampiric_ring_heals_for_ten_percent_of_damage(monkeypatch):
    monkeypatch.setattr(battle_engine.random, "uniform", lambda a, b: 1.0)
    state = {
        "player": {
            "name": "Stickman",
            "hp": 50,
            "max_hp": 100,
            "atk": 20,
            "relics": ["vampiric_ring"],
        },
        "bot": {"name": "Quái", "hp": 100, "def_": 0},
        "logs": [],
    }

    battle_engine._handle_attack_action(state)

    assert state["bot"]["hp"] == 80
    assert state["player"]["hp"] == 52


def test_thorn_armor_reflects_fifteen_percent_of_damage(monkeypatch):
    from services import bot_logic

    def fake_attack(bot, player, damage_multiplier=1.0):
        damage = int(20 * damage_multiplier)
        player["hp"] -= damage
        return {
            "action": "attack",
            "damage": damage,
            "message": "Quái tấn công.",
        }

    monkeypatch.setattr(
        bot_logic,
        "bot_take_turn",
        fake_attack,
    )
    player = {
        "name": "Stickman",
        "hp": 100,
        "max_hp": 100,
        "def_": 0,
        "relics": ["thorn_armor"],
    }
    bot = {
        "name": "Quái",
        "hp": 100,
        "max_hp": 100,
        "atk": 20,
        "def_": 0,
        "mp": 0,
        "skill_mp_cost": 25,
    }

    battle_engine._execute_bot_turn(bot, player)

    assert player["hp"] == 80
    assert bot["hp"] == 97


def test_skill_mp_gem_reduces_skill_cost_by_five():
    state = {
        "player": {
            "name": "Stickman",
            "character_type": "warrior",
            "hp": 100,
            "max_hp": 100,
            "atk": 20,
            "mp": 50,
            "max_mp": 50,
            "skill_mp_cost": 25,
            "skill_level": 1,
            "relics": ["skill_mp_gem"],
        },
        "bot": {"name": "Quái", "hp": 100, "max_hp": 100, "def_": 0},
        "logs": [],
    }

    battle_engine.handle_skill_action(state)

    assert state["player"]["mp"] == 30
    assert {
        "type": "mana_cost",
        "target": "player",
        "amount": 20,
    } in state["logs"][0]["effects"]


@pytest.mark.parametrize(
    ("relic_id", "player_stat", "expected_value"),
    [
        ("mp_pendant", "mp", 20),  # 10 + 5 (đánh thường) + 5 (Mặt Dây Hồi MP)
        ("recovering_heart", "hp", 55),
    ],
)
def test_regeneration_relics_restore_their_resource_each_turn(
    relic_id, player_stat, expected_value, monkeypatch
):
    from services import bot_logic

    monkeypatch.setattr(
        bot_logic,
        "bot_take_turn",
        lambda bot, player, damage_multiplier=1.0: {
            "action": "defend",
            "message": "Quái phòng thủ.",
        },
    )
    battle = start_new_battle(StartBattleRequest())
    battle["player"].update(
        {
            "hp": 50,
            "max_hp": 100,
            "mp": 10,
            "max_mp": 50,
            "atk": 1,
            "relics": [relic_id],
        }
    )
    battle["bot"].update({"hp": 1000, "max_hp": 1000, "def_": 0})

    result = process_player_action(battle["battle_id"], "attack")

    assert result["player"][player_stat] == expected_value


def test_critical_charm_increases_player_attack_critical_chance(monkeypatch):
    monkeypatch.setattr(battle_engine.random, "uniform", lambda a, b: 1.0)
    monkeypatch.setattr(battle_engine.random, "random", lambda: 0.0)
    state = {
        "player": {
            "name": "Stickman",
            "hp": 100,
            "max_hp": 100,
            "atk": 20,
            "relics": ["critical_charm"],
        },
        "bot": {"name": "Quái", "hp": 100, "def_": 0},
        "logs": [],
    }

    battle_engine._handle_attack_action(state)

    assert state["bot"]["hp"] < 80


def test_eternal_potion_grants_an_extra_potion_when_advancing_stage():
    battle = _create_won_boss_battle()
    battle["player"]["relics"] = ["eternal_potion"]

    upgrade_battle_and_advance(battle["battle_id"])

    assert battle["player"]["potions"] == 2


def test_armor_breaking_sword_ignores_part_of_enemy_defense(monkeypatch):
    monkeypatch.setattr(battle_engine.random, "uniform", lambda a, b: 1.0)
    state = {
        "player": {
            "name": "Stickman",
            "hp": 100,
            "max_hp": 100,
            "atk": 20,
            "relics": ["armor_breaking_sword"],
        },
        "bot": {"name": "Quái", "hp": 100, "def_": 10},
        "logs": [],
    }

    battle_engine._handle_attack_action(state)

    assert state["bot"]["hp"] < 90

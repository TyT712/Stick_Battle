import json

from services import battle_engine, relic_engine
from services.battle_engine import process_player_action, start_new_battle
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

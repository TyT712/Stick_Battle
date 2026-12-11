import json

from services import battle_engine, relic_engine
from services.battle_engine import process_player_action, start_new_battle
from models.battle_models import ActionResponse, StartBattleRequest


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

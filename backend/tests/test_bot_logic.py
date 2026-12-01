import pytest

from services import bot_logic


def test_bot_take_turn_attacks_player_and_reports_damage(monkeypatch):
    bot = {"name": "Máy (Bot)", "hp": 100, "atk": 18}
    player = {"name": "Stickman", "hp": 30, "def_": 5}
    damage_args = []

    def fixed_damage(attacker_atk, defender_def):
        damage_args.append((attacker_atk, defender_def))
        return 12

    monkeypatch.setattr(bot_logic, "calculate_damage", fixed_damage)

    result = bot_logic.bot_take_turn(bot, player)

    assert damage_args == [(18, 5)]
    assert player["hp"] == 18
    assert result == {
        "action": "attack",
        "damage": 12,
        "message": "Máy (Bot) đánh thường, gây 12 sát thương.",
    }


def test_bot_take_turn_does_not_reduce_player_hp_below_zero(monkeypatch):
    bot = {"name": "Máy (Bot)", "hp": 100, "atk": 18}
    player = {"name": "Stickman", "hp": 5, "def_": 5}
    monkeypatch.setattr(bot_logic, "calculate_damage", lambda *_: 12)

    result = bot_logic.bot_take_turn(bot, player)

    assert player["hp"] == 0
    assert result["damage"] == 12


@pytest.mark.parametrize(("bot_hp", "player_hp"), [(0, 30), (100, 0)])
def test_bot_take_turn_skips_attack_when_either_fighter_is_defeated(
    monkeypatch, bot_hp, player_hp
):
    bot = {"name": "Máy (Bot)", "hp": bot_hp, "atk": 18}
    player = {"name": "Stickman", "hp": player_hp, "def_": 5}

    def unexpected_damage(*_):
        raise AssertionError("damage should not be calculated")

    monkeypatch.setattr(bot_logic, "calculate_damage", unexpected_damage)

    result = bot_logic.bot_take_turn(bot, player)

    assert player["hp"] == player_hp
    assert result["action"] == "none"
    assert result["damage"] == 0

import pytest

from services import bot_logic


@pytest.mark.parametrize(
    ("hp", "max_hp", "potions", "expected_action"),
    [
        (29, 100, 1, "heal"),
        (30, 100, 1, "attack"),
        (31, 100, 1, "attack"),
        (29, 100, 0, "attack"),
        (0, 100, 1, "none"),
        (0, 0, 1, "none"),
    ],
)
def test_bot_heal_action_boundary_cases(hp, max_hp, potions, expected_action):
    bot = {
        "name": "Bot",
        "hp": hp,
        "max_hp": max_hp,
        "potions": potions,
        "mp": 0,
        "skill_mp_cost": 25,
        "atk": 10,
    }
    player = {"name": "Player", "hp": 100, "max_hp": 100, "def_": 0}

    result = bot_logic.bot_take_turn(bot, player)

    assert result["action"] == expected_action


@pytest.mark.parametrize(
    ("mp", "roll", "expected_action"),
    [
        (25, 0.399999, "skill"),
        (25, 0.4, "attack"),
        (25, 0.400001, "attack"),
        (24, 0.1, "attack"),
    ],
)
def test_bot_uses_skill_with_40_percent_probability_when_mp_available(
    monkeypatch, mp, roll, expected_action
):
    bot = {
        "name": "Bot",
        "hp": 100,
        "max_hp": 100,
        "potions": 1,
        "mp": mp,
        "skill_mp_cost": 25,
        "atk": 10,
    }
    player = {"name": "Player", "hp": 100, "max_hp": 100, "def_": 0}
    monkeypatch.setattr(bot_logic.random, "random", lambda: roll)
    monkeypatch.setattr(bot_logic, "calculate_damage", lambda *_: 5)

    result = bot_logic.bot_take_turn(bot, player)

    assert result["action"] == expected_action

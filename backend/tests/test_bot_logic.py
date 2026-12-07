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
def test_bot_heal_action_boundary_cases(
    monkeypatch, hp, max_hp, potions, expected_action
):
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
    monkeypatch.setattr(bot_logic.random, "random", lambda: 0.0)

    result = bot_logic.bot_take_turn(bot, player)

    assert result["action"] == expected_action


def test_heal_takes_priority_over_skill_when_both_are_available(monkeypatch):
    bot = {
        "name": "Bot",
        "hp": 29,
        "max_hp": 100,
        "potions": 1,
        "mp": 25,
        "skill_mp_cost": 25,
        "atk": 10,
    }
    player = {"name": "Player", "hp": 100, "max_hp": 100, "def_": 0}
    monkeypatch.setattr(bot_logic.random, "random", lambda: 0.0)

    result = bot_logic.bot_take_turn(bot, player)

    assert result["action"] == "heal"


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


@pytest.mark.parametrize(
    ("roll", "expected_action"),
    [
        (0.0, "attack"),
        (0.799999, "attack"),
        (0.8, "defend"),
        (0.800001, "defend"),
        (0.95, "defend"),
    ],
)
def test_bot_attacks_or_defends_based_on_default_action_roll(
    monkeypatch, roll, expected_action
):
    bot = {
        "name": "Bot",
        "hp": 100,
        "max_hp": 100,
        "potions": 0,
        "mp": 0,
        "skill_mp_cost": 25,
        "atk": 10,
    }
    player = {"name": "Player", "hp": 100, "max_hp": 100, "def_": 0}
    monkeypatch.setattr(bot_logic.random, "random", lambda: roll)
    monkeypatch.setattr(bot_logic, "calculate_damage", lambda *_: 5)

    result = bot_logic.bot_take_turn(bot, player)

    assert result["action"] == expected_action
    if expected_action == "attack":
        assert result["damage"] == 5
        assert player["hp"] == 95
    else:
        assert result["damage"] == 0
        assert player["hp"] == 100


@pytest.mark.parametrize(
    ("stage", "roll", "expected_action"),
    [
        (1, 0.399999, "skill"),
        (9, 0.399999, "skill"),
        (1, 0.4, "attack"),
        (9, 0.4, "attack"),
    ],
)
def test_bot_skill_probability_is_fixed_at_40_percent_across_stages(
    monkeypatch, stage, roll, expected_action
):
    bot = {
        "name": "Bot",
        "stage": stage,
        "hp": 100,
        "max_hp": 100,
        "potions": 0,
        "mp": 50,
        "skill_mp_cost": 25,
        "atk": 10,
    }
    player = {"name": "Player", "hp": 100, "max_hp": 100, "def_": 0}
    rolls = iter((roll, 0.0))
    monkeypatch.setattr(bot_logic.random, "random", lambda: next(rolls))
    monkeypatch.setattr(bot_logic, "calculate_damage", lambda *_: 5)

    result = bot_logic.bot_take_turn(bot, player)

    assert result["action"] == expected_action

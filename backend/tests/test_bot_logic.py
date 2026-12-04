import pytest

from services.bot_logic import bot_take_turn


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
        "atk": 10,
    }
    player = {"name": "Player", "hp": 100, "max_hp": 100, "def_": 0}

    result = bot_take_turn(bot, player)

    assert result["action"] == expected_action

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
    ("stage", "expected_prob"),
    [
        (0, 0.30),   # Dưới màn 1 vẫn kẹp về màn 1 (30%)
        (1, 0.30),   # Màn 1: 25% + 5% = 30%
        (3, 0.40),   # Màn 3: 25% + 15% = 40%
        (8, 0.65),   # Màn 8: ngay trước ngưỡng trần
        (9, 0.70),   # Màn 9: chạm đúng trần 70%
        (10, 0.70),  # Màn 10: bị kẹp ở trần 70%
        (20, 0.70),  # Màn cao: không vượt quá 70%
    ],
)
def test_get_bot_skill_probability_thresholds(stage, expected_prob):
    assert bot_logic.get_bot_skill_probability(stage) == expected_prob


@pytest.mark.parametrize(
    ("stage", "roll", "expected_action"),
    [
        # Màn 1 -> 30%
        (1, 0.299999, "skill"),
        (1, 0.30, "attack"),
        # Màn 5 -> 50%
        (5, 0.499999, "skill"),
        (5, 0.50, "attack"),
        # Màn 9 (chạm trần 70%)
        (9, 0.699999, "skill"),
        (9, 0.70, "attack"),
        # Màn 15 (vẫn bị giới hạn 70%, không tăng thành 100%)
        (15, 0.699999, "skill"),
        (15, 0.70, "attack"),
    ],
)
def test_bot_skill_probability_scales_and_caps_by_stage(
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
    monkeypatch.setattr(bot_logic.random, "random", lambda: roll)
    monkeypatch.setattr(bot_logic, "calculate_damage", lambda *_: 5)

    result = bot_logic.bot_take_turn(bot, player)

    assert result["action"] == expected_action

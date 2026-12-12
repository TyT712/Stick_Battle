import pytest

from models.battle_models import StartBattleRequest
from services.battle_engine import BATTLE_SESSIONS, start_new_battle
from services.stage_generator import calculate_stage_reward, generate_enemy


@pytest.mark.parametrize(
    "difficulty, multiplier",
    [("easy", 0.85), ("normal", 1.0), ("nightmare", 1.25)],
)
def test_difficulty_multiplier_applies_to_normal_enemy_stats(difficulty, multiplier):
    baseline = generate_enemy(stage=1, difficulty="normal")
    enemy = generate_enemy(stage=1, difficulty=difficulty)

    for stat in ("hp", "atk", "def_", "mp"):
        assert enemy[stat] == round(baseline[stat] * multiplier)


@pytest.mark.parametrize(
    "difficulty, multiplier",
    [("easy", 0.85), ("normal", 1.0), ("nightmare", 1.25)],
)
def test_difficulty_multiplier_applies_to_boss_stats(difficulty, multiplier):
    baseline = generate_enemy(stage=3, difficulty="normal")
    boss = generate_enemy(stage=3, difficulty=difficulty)

    for stat in ("hp", "atk", "def_", "mp"):
        assert boss[stat] == round(baseline[stat] * multiplier)


def test_nightmare_adds_one_potential_point_to_boss_reward_only():
    boss_reward = calculate_stage_reward(
        stage=3, player_hp=50, player_max_hp=100, difficulty="nightmare"
    )
    normal_stage_reward = calculate_stage_reward(
        stage=1, player_hp=50, player_max_hp=100, difficulty="nightmare"
    )

    assert boss_reward["potential_points"] == 6
    assert normal_stage_reward["potential_points"] == 3


def test_battle_difficulty_defaults_to_normal():
    request = StartBattleRequest()
    battle = start_new_battle(request)

    try:
        assert request.difficulty == "normal"
        assert battle["difficulty"] == "normal"
    finally:
        BATTLE_SESSIONS.pop(battle["battle_id"], None)

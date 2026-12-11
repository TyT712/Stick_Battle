import pytest

from models.battle_models import StageReward
from services.stage_generator import calculate_stage_reward


@pytest.mark.parametrize("stage", [1, 2, 4, 5, 7])
def test_normal_stage_reward_without_hp_bonus(stage):
    """Màn thường và HP <= 70%: nhận +3 Điểm Tiềm Năng, 0 Điểm Kỹ Năng."""
    reward = calculate_stage_reward(stage=stage, player_hp=50, player_max_hp=100)

    assert reward["is_boss"] is False
    assert reward["base_potential_points"] == 3
    assert reward["hp_bonus_potential_points"] == 0
    assert reward["potential_points"] == 3
    assert reward["skill_points"] == 0
    assert reward["has_high_hp_bonus"] is False
    StageReward(**reward)


@pytest.mark.parametrize("stage", [1, 2, 4, 5, 7])
def test_normal_stage_reward_with_hp_bonus(stage):
    """Màn thường và HP > 70%: nhận +3 + 1 = +4 Điểm Tiềm Năng, 0 Điểm Kỹ Năng."""
    reward = calculate_stage_reward(stage=stage, player_hp=71, player_max_hp=100)

    assert reward["is_boss"] is False
    assert reward["base_potential_points"] == 3
    assert reward["hp_bonus_potential_points"] == 1
    assert reward["potential_points"] == 4
    assert reward["skill_points"] == 0
    assert reward["has_high_hp_bonus"] is True
    StageReward(**reward)


@pytest.mark.parametrize("stage", [3, 6, 9, 12])
def test_boss_stage_reward_without_hp_bonus(stage):
    """Màn Boss và HP <= 70%: nhận +5 Điểm Tiềm Năng, +1 Điểm Kỹ Năng."""
    reward = calculate_stage_reward(stage=stage, player_hp=60, player_max_hp=100)

    assert reward["is_boss"] is True
    assert reward["base_potential_points"] == 5
    assert reward["hp_bonus_potential_points"] == 0
    assert reward["potential_points"] == 5
    assert reward["skill_points"] == 1
    assert reward["has_high_hp_bonus"] is False
    StageReward(**reward)


@pytest.mark.parametrize(
    "stage, difficulty, expected_points",
    [
        (3, "normal", 5),
        (3, "nightmare", 6),
        (1, "nightmare", 3),
    ],
)
def test_nightmare_adds_potential_point_only_for_boss(
    stage, difficulty, expected_points
):
    reward = calculate_stage_reward(
        stage=stage,
        player_hp=50,
        player_max_hp=100,
        difficulty=difficulty,
    )

    assert reward["potential_points"] == expected_points


@pytest.mark.parametrize("stage", [3, 6, 9, 12])
def test_boss_stage_reward_with_hp_bonus(stage):
    """Màn Boss và HP > 70%: nhận +5 + 1 = +6 Điểm Tiềm Năng, +1 Điểm Kỹ Năng."""
    reward = calculate_stage_reward(stage=stage, player_hp=85, player_max_hp=120)

    assert reward["is_boss"] is True
    assert reward["base_potential_points"] == 5
    assert reward["hp_bonus_potential_points"] == 1
    assert reward["potential_points"] == 6
    assert reward["skill_points"] == 1
    assert reward["has_high_hp_bonus"] is True
    StageReward(**reward)


@pytest.mark.parametrize(
    "hp, max_hp, expected_bonus",
    [
        (70, 100, False),
        (71, 100, True),
        (84, 120, False),  # 84 / 120 == 0.70 (đúng 70%, chưa vượt quá 70%)
        (85, 120, True),
    ],
)
def test_high_hp_bonus_exact_70_percent_boundary(hp, max_hp, expected_bonus):
    """Chỉ thưởng thêm +1 điểm khi HP > 70% (mốc đúng 70% không được thưởng)."""
    reward = calculate_stage_reward(stage=1, player_hp=hp, player_max_hp=max_hp)

    assert reward["has_high_hp_bonus"] is expected_bonus
    assert reward["hp_bonus_potential_points"] == (1 if expected_bonus else 0)
    assert reward["potential_points"] == (4 if expected_bonus else 3)


@pytest.mark.parametrize(
    "stage, hp, max_hp",
    [
        (0, 50, 100),
        (-2, 50, 100),
        (1, 50, 0),
        (1, 50, -10),
        (1, -1, 100),
    ],
)
def test_calculate_stage_reward_invalid_inputs_raise(stage, hp, max_hp):
    """Đầu vào không hợp lệ phải báo ValueError."""
    with pytest.raises(ValueError):
        calculate_stage_reward(stage=stage, player_hp=hp, player_max_hp=max_hp)

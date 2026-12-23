import pytest
from services.stage_generator import generate_enemy


def test_generate_enemy_stage_1_base_stats():
    """Màn 1 phải giữ nguyên chỉ số cơ bản."""
    enemy = generate_enemy(1)
    assert enemy["hp"] == 75
    assert enemy["max_hp"] == 75
    assert enemy["atk"] == 12
    assert enemy["def_"] == 3
    assert enemy["mp"] == 40
    assert enemy["potions"] == 0


@pytest.mark.parametrize(
    "difficulty, multiplier",
    [("easy", 0.85), ("normal", 1.0), ("nightmare", 1.25)],
)
def test_generate_enemy_applies_difficulty_to_combat_stats(difficulty, multiplier):
    enemy = generate_enemy(1, difficulty=difficulty)

    assert enemy["hp"] == round(75 * multiplier)
    assert enemy["max_hp"] == enemy["hp"]
    assert enemy["atk"] == round(12 * multiplier)
    assert enemy["def_"] == round(3 * multiplier)
    assert enemy["mp"] == round(40 * multiplier)
    assert enemy["max_mp"] == enemy["mp"]
    assert enemy["potions"] == 0


@pytest.mark.parametrize(
    "difficulty, multiplier",
    [("easy", 0.85), ("nightmare", 1.25)],
)
def test_generate_enemy_applies_difficulty_to_boss_stats(difficulty, multiplier):
    normal_boss = generate_enemy(3)
    boss = generate_enemy(3, difficulty=difficulty)

    for stat in ("hp", "atk", "def_", "mp"):
        assert boss[stat] == round(normal_boss[stat] * multiplier)
    assert boss["max_hp"] == boss["hp"]
    assert boss["max_mp"] == boss["mp"]
    assert boss["is_boss"] is True


@pytest.mark.parametrize(
    "stage, expected_hp, expected_atk, expected_def_, expected_mp, expected_potions",
    [
        (2, round(75 * (1.20 ** 1)), round(12 * (1.16 ** 1)), round(3 * (1.15 ** 1)), 50, 1),
        (4, round(75 * (1.20 ** 3)), round(12 * (1.16 ** 3)), round(3 * (1.15 ** 3)), 70, 1),
        (5, round(75 * (1.20 ** 4)), round(12 * (1.16 ** 4)), round(3 * (1.15 ** 4)), 80, 1),
        (7, round(75 * (1.20 ** 6)), round(12 * (1.16 ** 6)), round(3 * (1.15 ** 6)), 100, 2),
        (10, round(round(75 * (1.20 ** 8)) * (1.10 ** 1)), round(round(12 * (1.16 ** 8)) * (1.08 ** 1)), round(round(3 * (1.15 ** 8)) * (1.08 ** 1)), 130, 2),
    ],
)
def test_generate_enemy_normal_stages(
    stage, expected_hp, expected_atk, expected_def_, expected_mp, expected_potions
):
    """Kiểm tra công thức cấp số nhân ở nhiều màn thường n khác nhau."""
    enemy = generate_enemy(stage)
    assert enemy["hp"] == expected_hp
    assert enemy["atk"] == expected_atk
    assert enemy["def_"] == expected_def_
    assert enemy["mp"] == expected_mp
    assert enemy["potions"] == expected_potions


def test_generate_enemy_stats_increase_with_stage():
    """Chỉ số màn sau phải lớn hơn màn trước."""
    stage_1 = generate_enemy(1)
    stage_5 = generate_enemy(5)
    stage_10 = generate_enemy(10)

    assert stage_1["hp"] < stage_5["hp"] < stage_10["hp"]
    assert stage_1["atk"] < stage_5["atk"] < stage_10["atk"]
    assert stage_1["def_"] < stage_5["def_"] < stage_10["def_"]


@pytest.mark.parametrize("invalid_stage", [0, -1, -5])
def test_generate_enemy_invalid_stage_raises(invalid_stage):
    """Màn <= 0 phải báo lỗi ValueError."""
    with pytest.raises(ValueError):
        generate_enemy(invalid_stage)


def test_generate_enemy_invalid_difficulty_raises():
    with pytest.raises(ValueError, match="Độ khó không hợp lệ"):
        generate_enemy(1, difficulty="impossible")


@pytest.mark.parametrize(
    "stage, expected_sin_id, expected_name, expected_hp, expected_atk, expected_def, expected_mp, expected_potions",
    [
        (3, "pride", "Valkov - Đại Tội Kiêu Ngạo", 157, 20, 5, 60, 1),
        (6, "wrath", "Malakor - Đại Tội Phẫn Nộ", 252, 36, 6, 90, 1),
        (9, "greed", "Avalon - Đại Tội Tham Lam", 467, 45, 11, 120, 1),
    ],
)
def test_generate_enemy_boss_stages(
    stage,
    expected_sin_id,
    expected_name,
    expected_hp,
    expected_atk,
    expected_def,
    expected_mp,
    expected_potions,
):
    """Màn chia hết cho 3 phải sinh đúng Boss Đại Tội tương ứng với hệ số chỉ số và bình máu."""
    boss = generate_enemy(stage)
    assert boss["is_boss"] is True
    assert boss["sin_id"] == expected_sin_id
    assert boss["name"] == expected_name
    assert boss["hp"] == expected_hp
    assert boss["max_hp"] == expected_hp
    assert boss["atk"] == expected_atk
    assert boss["def_"] == expected_def
    assert boss["mp"] == expected_mp
    assert boss["potions"] == expected_potions


@pytest.mark.parametrize("normal_stage", [1, 2, 4, 5, 7, 8])
def test_generate_enemy_non_boss_flag(normal_stage):
    """Màn không chia hết cho 3 phải có is_boss = False."""
    enemy = generate_enemy(normal_stage)
    assert enemy["is_boss"] is False

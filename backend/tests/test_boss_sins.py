import pytest

from services.boss_sins import get_boss_sin_for_stage, load_boss_sins
from services.stage_generator import generate_enemy


def test_load_boss_sins_returns_all_7_sins_in_order():
    sins = load_boss_sins()
    assert len(sins) == 7
    assert [s["id"] for s in sins] == [
        "pride",
        "wrath",
        "greed",
        "envy",
        "gluttony",
        "lust",
        "sloth",
    ]


@pytest.mark.parametrize(
    ("stage", "expected_sin_id", "expected_name", "expected_cycle"),
    [
        (3, "pride", "Valkov", 1),
        (6, "wrath", "Malakor", 1),
        (9, "greed", "Avalon", 1),
        (12, "envy", "Nvidia", 1),
        (15, "gluttony", "Gorgonath", 1),
        (18, "lust", "Lilithra", 1),
        (21, "sloth", "Somnior", 1),
        # Vòng 2 bắt đầu từ Màn 24
        (24, "pride", "Valkov", 2),
        (27, "wrath", "Malakor", 2),
        (42, "sloth", "Somnior", 2),
        # Vòng 3 bắt đầu từ Màn 45
        (45, "pride", "Valkov", 3),
    ],
)
def test_boss_sin_rotation_across_cycles(
    stage, expected_sin_id, expected_name, expected_cycle
):
    sin = get_boss_sin_for_stage(stage)
    assert sin["id"] == expected_sin_id
    assert sin["name"] == expected_name
    assert sin["cycle"] == expected_cycle


@pytest.mark.parametrize("invalid_stage", [0, -3, 1, 2, 4, 5])
def test_get_boss_sin_rejects_non_boss_or_invalid_stage(invalid_stage):
    with pytest.raises(ValueError):
        get_boss_sin_for_stage(invalid_stage)


def test_generate_enemy_applies_boss_sin_metadata_and_multipliers():
    # Màn 3: Pride (Valkov) - hp x1.45, atk x1.25, def_ x1.15, bonus_potions=1
    # Base Màn 3: hp=round(75*1.20^2)=108, atk=round(12*1.16^2)=16, def=round(3*1.15^2)=4, potions=1
    boss_stage_3 = generate_enemy(3)
    assert boss_stage_3["is_boss"] is True
    assert boss_stage_3["sin_id"] == "pride"
    assert boss_stage_3["name"] == "Valkov - Đại Tội Kiêu Ngạo"
    assert boss_stage_3["cycle"] == 1
    assert boss_stage_3["theme_color"] == "#F59E0B"
    assert boss_stage_3["avatar_variant"] == "boss_pride_valkov"
    assert boss_stage_3["hp"] == round(108 * 1.45)
    assert boss_stage_3["atk"] == round(16 * 1.25)
    assert boss_stage_3["def_"] == round(4 * 1.15)
    assert boss_stage_3["potions"] == 2
    assert boss_stage_3["skill_mp_cost"] == 30


def test_cycle_2_keeps_exponential_scaling_for_same_sin():
    """Cùng là Valkov (pride), nhưng Vòng 2 (Màn 24) phải mạnh hơn nhiều theo cấp số nhân so với Vòng 1 (Màn 3)."""
    valkov_cycle_1 = generate_enemy(3)
    valkov_cycle_2 = generate_enemy(24)

    assert valkov_cycle_1["sin_id"] == valkov_cycle_2["sin_id"] == "pride"
    assert valkov_cycle_1["cycle"] == 1
    assert valkov_cycle_2["cycle"] == 2
    assert "(Vòng 2)" in valkov_cycle_2["name"]

    # Kiểm tra đúng công thức cấp số nhân ở Màn 24
    expected_base_hp_24 = round(75 * (1.20 ** 23))
    expected_base_atk_24 = round(12 * (1.16 ** 23))
    expected_base_def_24 = round(3 * (1.15 ** 23))

    assert valkov_cycle_2["hp"] == round(expected_base_hp_24 * 1.45)
    assert valkov_cycle_2["atk"] == round(expected_base_atk_24 * 1.25)
    assert valkov_cycle_2["def_"] == round(expected_base_def_24 * 1.15)

    assert valkov_cycle_2["hp"] > valkov_cycle_1["hp"]
    assert valkov_cycle_2["atk"] > valkov_cycle_1["atk"]
    assert valkov_cycle_2["def_"] > valkov_cycle_1["def_"]

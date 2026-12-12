import pytest

from services import battle_engine, bot_logic
from services.boss_sins import (
    absorb_damage_with_boss_shield,
    add_wrath_rage,
    apply_boss_skill_effect,
    apply_boss_turn_end_passive,
    apply_boss_turn_start_passive,
    get_boss_damage_multiplier,
    get_boss_sin_for_stage,
    get_effective_target_def,
    is_boss_immune_to_debuff,
    load_boss_sins,
    should_trigger_wrath_burst,
)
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
        (24, "pride", "Valkov", 2),
        (27, "wrath", "Malakor", 2),
        (42, "sloth", "Somnior", 2),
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
    valkov_cycle_1 = generate_enemy(3)
    valkov_cycle_2 = generate_enemy(24)

    assert valkov_cycle_1["sin_id"] == valkov_cycle_2["sin_id"] == "pride"
    assert valkov_cycle_1["cycle"] == 1
    assert valkov_cycle_2["cycle"] == 2
    assert "(Vòng 2)" in valkov_cycle_2["name"]

    expected_base_hp_24 = round(75 * (1.20 ** 23))
    expected_base_atk_24 = round(12 * (1.16 ** 23))
    expected_base_def_24 = round(3 * (1.15 ** 23))

    assert valkov_cycle_2["hp"] == round(expected_base_hp_24 * 1.45)
    assert valkov_cycle_2["atk"] == round(expected_base_atk_24 * 1.25)
    assert valkov_cycle_2["def_"] == round(expected_base_def_24 * 1.15)
    assert valkov_cycle_2["hp"] > valkov_cycle_1["hp"]


# --- Cơ chế đầy đủ theo ý tưởng [BE-1] ---


def test_pride_ignores_30_percent_def_immune_debuff_and_solo_bonus():
    """Kiêu Ngạo (pride): +15% sát thương đơn độc, xuyên 30% DEF khi dùng Skill và miễn debuff."""
    pride_boss = {"sin_id": "pride", "atk": 20}

    assert is_boss_immune_to_debuff(pride_boss) is True
    assert get_boss_damage_multiplier(pride_boss) == 1.15
    assert get_effective_target_def(pride_boss, 20, is_skill=True) == 14  # bỏ qua 30% của 20
    assert get_effective_target_def(pride_boss, 20, is_skill=False) == 20


def test_pride_is_immune_to_mage_burn_debuff(monkeypatch):
    """Pháp sư tung Cầu Lửa vào Kiêu Ngạo không được gắn hiệu ứng thiêu đốt."""
    monkeypatch.setattr(battle_engine, "calculate_damage", lambda *_: 30)
    battle_state = {
        "turn": 1,
        "player": {
            "name": "Pháp Sư",
            "character_type": "mage",
            "hp": 85,
            "max_hp": 85,
            "atk": 25,
            "def_": 3,
            "mp": 100,
            "max_mp": 100,
            "skill_mp_cost": 30,
            "skill_level": 1,
        },
        "bot": {
            "name": "Valkov - Đại Tội Kiêu Ngạo",
            "sin_id": "pride",
            "is_boss": True,
            "hp": 157,
            "max_hp": 157,
            "def_": 5,
        },
        "logs": [],
    }

    battle_engine.handle_skill_action(battle_state)
    assert battle_state["bot"].get("burn_turns", 0) == 0
    assert "miễn nhiễm" in battle_state["logs"][-1]["message"]


def test_wrath_accumulates_rage_and_triggers_auto_burst_when_full(monkeypatch):
    """Phẫn Nộ (wrath): Chuyển hóa sát thương nhận vào thành Nộ; đầy 100 Nộ tự tung Skill bất kể lượt."""
    monkeypatch.setattr(battle_engine, "calculate_damage", lambda *_: 50)

    wrath_boss = {
        "name": "Malakor - Đại Tội Phẫn Nộ",
        "sin_id": "wrath",
        "is_boss": True,
        "hp": 252,
        "max_hp": 252,
        "atk": 36,
        "def_": 6,
        "mp": 0,  # Hết MP vẫn tự tung chiêu khi đầy Nộ
        "max_mp": 90,
        "skill_mp_cost": 25,
        "potions": 0,
        "turn_count": 0,
        "rage": 0,
        "max_rage": 100,
        "signature_skill": {"name": "Bùng Nổ Cuồng Nộ", "mp_cost": 25, "damage_percent": 210},
    }
    player = {"name": "Hero", "hp": 200, "max_hp": 200, "def_": 5, "mp": 50}

    assert add_wrath_rage(wrath_boss, 60) == 60
    assert should_trigger_wrath_burst(wrath_boss) is False

    # Nhận thêm 50 sát thương -> chạm trần 100 Nộ
    battle_engine._apply_damage_to_bot(wrath_boss, 50)
    assert wrath_boss["rage"] == 100
    assert should_trigger_wrath_burst(wrath_boss) is True

    # Chưa tới lượt 3 (turn_count=1) và mp=0 nhưng vẫn tự động tung Skill và reset Nộ về 0
    res = battle_engine._execute_bot_turn(wrath_boss, player)
    assert res["action"] == "skill"
    assert res["damage"] == 50
    assert wrath_boss["rage"] == 0
    assert "đầy Nộ" in res["message"]


def test_greed_steals_20_mp_into_shield_and_absorbs_damage():
    """Tham Lam (greed): Cướp 20 MP tạo khiên, nhận thêm khiên khi đối thủ có bình máu, khiên chặn sát thương."""
    greed_boss = {
        "name": "Avalon - Đại Tội Tham Lam",
        "sin_id": "greed",
        "hp": 467,
        "max_hp": 467,
        "shield": 0,
    }
    player = {"mp": 45, "potions": 1, "is_defending": False}

    # Nội tại đầu lượt: người chơi có bình máu -> +15 khiên
    passive_msg = apply_boss_turn_start_passive(greed_boss, player)
    assert greed_boss["shield"] == 15
    assert "khiên" in passive_msg.lower()

    # Skill cướp 20 MP chuyển thành +20 khiên -> tổng 35 khiên
    skill_res = apply_boss_skill_effect(greed_boss, player, damage_dealt=30)
    assert skill_res["mp_stolen"] == 20
    assert skill_res["shield_gained"] == 20
    assert player["mp"] == 25
    assert greed_boss["shield"] == 35

    # Khiên chặn sát thương trước khi trừ HP
    remaining, absorbed = absorb_damage_with_boss_shield(greed_boss, 50)
    assert absorbed == 35
    assert remaining == 15
    assert greed_boss["shield"] == 0

    # Kiểm tra qua _apply_damage_to_bot
    greed_boss["shield"] = 20
    _, note = battle_engine._apply_damage_to_bot(greed_boss, 30)
    assert greed_boss["shield"] == 0
    assert greed_boss["hp"] == 457  # Chỉ mất 10 HP sau khi khiên chặn 20
    assert "chặn 20 sát thương" in note


def test_gluttony_lifesteals_30_percent_and_grows_5_percent_every_2_turns():
    """Phàm Ăn (gluttony): Skill hút 30% sát thương thành HP và sau mỗi 2 lượt tăng +5% ATK & DEF."""
    gluttony_boss = {
        "sin_id": "gluttony",
        "hp": 100,
        "max_hp": 200,
        "atk": 40,
        "def_": 20,
        "turn_count": 1,
    }
    player = {"mp": 50}

    # Skill hút 30% của 40 = 12 HP
    res = apply_boss_skill_effect(gluttony_boss, player, damage_dealt=40)
    assert res["hp_healed"] == 12
    assert gluttony_boss["hp"] == 112

    # Lượt 1 (lẻ) -> chưa tăng chỉ số
    assert apply_boss_turn_end_passive(gluttony_boss) == ""
    assert gluttony_boss["atk"] == 40
    assert gluttony_boss["def_"] == 20

    # Lượt 2 (chẵn) -> tăng +5% ATK (+2) và +5% DEF (+1)
    gluttony_boss["turn_count"] = 2
    growth_msg = apply_boss_turn_end_passive(gluttony_boss)
    assert gluttony_boss["atk"] == 42
    assert gluttony_boss["def_"] == 21
    assert "Ăn Tất Cả Để Mạnh Lên" in growth_msg

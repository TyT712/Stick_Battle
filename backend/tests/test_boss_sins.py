import pytest

from services import battle_engine, bot_logic
from services.boss_sins import (
    absorb_damage_with_boss_shield,
    add_wrath_rage,
    apply_boss_skill_effect,
    apply_boss_turn_end_passive,
    apply_boss_turn_start_passive,
    apply_lust_betrayal_recoil,
    apply_sloth_slow_to_player_damage,
    get_boss_damage_multiplier,
    get_boss_sin_for_stage,
    get_boss_skill_name,
    get_effective_target_def,
    is_boss_immune_to_debuff,
    is_crit_nullified_by_boss,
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
    assert boss_stage_3["potions"] == 1
    assert boss_stage_3["skill_mp_cost"] == 30


def test_cycle_2_keeps_exponential_scaling_for_same_sin():
    valkov_cycle_1 = generate_enemy(3)
    valkov_cycle_2 = generate_enemy(24)

    assert valkov_cycle_1["sin_id"] == valkov_cycle_2["sin_id"] == "pride"
    assert valkov_cycle_1["cycle"] == 1
    assert valkov_cycle_2["cycle"] == 2
    assert "(Vòng 2)" in valkov_cycle_2["name"]

    stage_9_hp = round(75 * (1.20 ** 8))
    stage_9_atk = round(12 * (1.16 ** 8))
    stage_9_def = round(3 * (1.15 ** 8))
    expected_base_hp_24 = round(stage_9_hp * (1.10 ** 15))
    expected_base_atk_24 = round(stage_9_atk * (1.08 ** 15))
    expected_base_def_24 = round(stage_9_def * (1.08 ** 15))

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
    events = []
    _, note = battle_engine._apply_damage_to_bot(greed_boss, 30, events)
    assert greed_boss["shield"] == 0
    assert greed_boss["hp"] == 457  # Chỉ mất 10 HP sau khi khiên chặn 20
    assert "chặn 20 sát thương" in note
    assert {"phase": "player", "target": "bot", "type": "shield", "amount": -20, "is_crit": False} in events
    assert {"phase": "player", "target": "bot", "type": "damage", "amount": 10, "is_crit": False} in events
    assert not any(event["type"] == "defend" for event in events)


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


# --- [BE-4] Nhóm cơ chế phòng thủ / suy yếu (Đố Kỵ, Sắc Dục, Lười Biếng) & Tên chiêu trong Battle Log ---


def test_envy_mirrors_higher_player_stats_for_2_turns_and_restores():
    """Đố Kỵ (envy): Sao chép ATK/DEF cao hơn của người chơi trong 2 lượt rồi trả về chỉ số gốc."""
    envy_boss = {
        "name": "Nvidia - Đại Tội Đố Kỵ",
        "sin_id": "envy",
        "atk": 20,
        "def_": 10,
        "envy_mirror_turns": 0,
    }
    player = {"name": "Hero", "atk": 35, "def_": 8}

    # Đầu lượt 1: player ATK (35) > boss ATK (20) -> sao chép ATK=35, giữ nguyên DEF=10
    msg = apply_boss_turn_start_passive(envy_boss, player)
    assert envy_boss["atk"] == 35
    assert envy_boss["def_"] == 10
    assert envy_boss["envy_mirror_turns"] == 2
    assert "ATK=35" in msg

    # Cuối lượt 1 -> còn 1 lượt, vẫn giữ ATK=35
    assert apply_boss_turn_end_passive(envy_boss) == ""
    assert envy_boss["envy_mirror_turns"] == 1
    assert envy_boss["atk"] == 35

    # Cuối lượt 2 -> hết hiệu ứng, khôi phục ATK gốc = 20
    end_msg = apply_boss_turn_end_passive(envy_boss)
    assert envy_boss["envy_mirror_turns"] == 0
    assert envy_boss["atk"] == 20
    assert "trở về chỉ số gốc" in end_msg


def test_lust_applies_betrayal_mark_and_deals_50_percent_recoil_on_attack(monkeypatch):
    """Sắc Dục (lust): Skill gắn Ấn Ký Phản Bội (2 lượt); người chơi đánh trúng chịu 50% sát thương dội ngược."""
    monkeypatch.setattr(battle_engine, "calculate_damage", lambda *_: 40)

    lust_boss = {
        "name": "Lilithra - Đại Tội Dục Vọng",
        "sin_id": "lust",
        "hp": 300,
        "max_hp": 300,
        "def_": 10,
    }
    player = {"name": "Kiếm Sĩ", "hp": 120, "max_hp": 120, "atk": 50}

    skill_res = apply_boss_skill_effect(lust_boss, player, damage_dealt=30)
    assert player["betrayal_mark_turns"] == 2
    assert "Ấn Ký Phản Bội" in skill_res["effect_message"]

    # Người chơi đánh thường gây 40 sát thương -> tự chịu dội ngược 50% = 20 sát thương
    turn_state = {"turn": 2, "player": player, "bot": lust_boss, "logs": [], "error": None}
    battle_engine._handle_attack_action(turn_state)
    assert lust_boss["hp"] == 260
    assert player["hp"] == 100
    assert player["betrayal_mark_turns"] == 1
    assert "Ấn Ký Phản Bội" in turn_state["logs"][-1]["message"]

    # Test trực tiếp hàm recoil thêm 1 lượt -> hết ấn ký (0)
    recoil, msg = apply_lust_betrayal_recoil(player, 20)
    assert recoil == 10
    assert player["hp"] == 90
    assert player["betrayal_mark_turns"] == 0
    assert "dội ngược" in msg


def test_sloth_nullifies_archer_crit_and_reduces_player_damage_by_15_percent(monkeypatch):
    """Lười Biếng (sloth): Xóa buff + giảm 15% sát thương trong 2 lượt và vô hiệu hóa chí mạng của Cung thủ."""
    monkeypatch.setattr(battle_engine, "calculate_damage", lambda *_: 100)
    monkeypatch.setattr(battle_engine.random, "random", lambda: 0.0)  # Luôn crit nếu không bị chặn

    sloth_boss = {
        "name": "Somnior - Đại Tội Lười Biếng",
        "sin_id": "sloth",
        "is_boss": True,
        "hp": 500,
        "max_hp": 500,
        "def_": 20,
    }
    player = {
        "name": "Cung Thủ",
        "character_type": "archer",
        "hp": 100,
        "max_hp": 100,
        "atk": 40,
        "def_": 4,
        "mp": 60,
        "max_mp": 60,
        "skill_mp_cost": 25,
        "skill_level": 3,
        "is_defending": True,
    }

    assert is_crit_nullified_by_boss(sloth_boss) is True

    # Skill Áp Lực Trì Trệ xóa is_defending và gắn sloth_slow_turns = 2
    skill_res = apply_boss_skill_effect(sloth_boss, player, damage_dealt=30)
    assert player["is_defending"] is False
    assert player["sloth_slow_turns"] == 2
    assert "Áp Lực Trì Trệ" in skill_res["effect_message"]

    # Cung thủ Lv.3 tung Skill -> bị giảm 15% (100 -> 85) và KHÔNG được chí mạng
    turn_state = {"turn": 3, "player": player, "bot": sloth_boss, "logs": [], "error": None}
    battle_engine.handle_skill_action(turn_state)
    assert sloth_boss["hp"] == 415  # Mất đúng 85 HP (không nhân crit 1.5x)
    assert player["sloth_slow_turns"] == 1
    assert "vô hiệu hóa chí mạng" in turn_state["logs"][-1]["message"]
    hit = next(event for event in turn_state["events"] if event["type"] == "damage")
    assert hit["is_crit"] is False
    assert "Áp Lực Trì Trệ" in turn_state["logs"][-1]["message"]

    # Kiểm tra trực tiếp helper apply_sloth_slow_to_player_damage cho lượt cuối
    reduced, slow_msg = apply_sloth_slow_to_player_damage(player, 100)
    assert reduced == 85
    assert player["sloth_slow_turns"] == 0
    assert "15%" in slow_msg


@pytest.mark.parametrize(
    ("stage", "expected_skill_name"),
    [
        (3, "Thiên Phạt Độc Tôn"),
        (6, "Bùng Nổ Cuồng Nộ"),
        (9, "Của Ngươi Là Của Ta"),
        (12, "Nhân Bản Ganh Tỵ"),
        (15, "Nuốt Chửng Sinh Lực"),
        (18, "Ấn Ký Phản Bội"),
        (21, "Áp Lực Trì Trệ"),
    ],
)
def test_boss_skill_name_is_logged_in_battle_log(monkeypatch, stage, expected_skill_name):
    """Mọi Boss Đại Tội khi tung Skill phải ghi rõ tên chiêu đặc trưng vào Battle Log."""
    monkeypatch.setattr(battle_engine, "calculate_damage", lambda *_: 20)

    boss = generate_enemy(stage)
    boss["turn_count"] = 2  # Lượt tiếp theo là lượt 3 -> chắc chắn tung Skill
    player = {"name": "Hero", "hp": 300, "max_hp": 300, "atk": 15, "def_": 5, "mp": 50}

    assert get_boss_skill_name(boss) == expected_skill_name
    result = battle_engine._execute_bot_turn(boss, player)
    assert result["action"] == "skill"
    assert f"[{expected_skill_name}]" in result["message"]


def test_full_stage_sequence_from_stage_1_to_24():
    """Kiểm tra liên tục Màn 1 -> 24: màn thường không có Boss, màn 3 -> 24 xoay đủ 7 Đại Tội rồi sang Vòng 2."""
    boss_stages_seen = []

    for stage in range(1, 25):
        enemy = generate_enemy(stage)
        if stage % 3 == 0:
            assert enemy["is_boss"] is True
            assert enemy["theme_color"].startswith("#")
            assert enemy["avatar_variant"].startswith("boss_")
            assert enemy["signature_skill"]["name"]
            assert enemy["passive"]["name"]
            boss_stages_seen.append((stage, enemy["sin_id"], enemy["cycle"]))
        else:
            assert enemy["is_boss"] is False
            assert "sin_id" not in enemy

    assert boss_stages_seen == [
        (3, "pride", 1),
        (6, "wrath", 1),
        (9, "greed", 1),
        (12, "envy", 1),
        (15, "gluttony", 1),
        (18, "lust", 1),
        (21, "sloth", 1),
        (24, "pride", 2),
    ]  



def test_pride_skill_in_execute_bot_turn_uses_reduced_def_and_solo_bonus(monkeypatch):
    """Kiêu Ngạo trong _execute_bot_turn: truyền DEF đã giảm 30% và nhân 1.15 sát thương."""
    captured = {}

    def fake_calc_damage(atk, target_def):
        captured["target_def"] = target_def
        return 40

    monkeypatch.setattr(battle_engine, "calculate_damage", fake_calc_damage)

    pride_boss = generate_enemy(3)
    pride_boss["turn_count"] = 2  # Lượt tiếp theo là lượt 3 -> chắc chắn tung Skill
    player = {"name": "Hero", "hp": 200, "max_hp": 200, "def_": 20, "mp": 50}

    res = battle_engine._execute_bot_turn(pride_boss, player)
    assert res["action"] == "skill"
    assert captured["target_def"] == 14  # 20 * 0.70 = 14
    assert res["damage"] == int(40 * 1.15)  # 46 sát thương


def test_greed_bot_turn_emits_mp_and_shield_events(monkeypatch):
    monkeypatch.setattr(battle_engine, "calculate_damage", lambda *_: 20)
    boss = generate_enemy(9)
    boss["turn_count"] = 2
    player = {
        "name": "Hero",
        "hp": 300,
        "max_hp": 300,
        "def_": 5,
        "mp": 50,
        "potions": 1,
        "is_defending": False,
    }

    result = battle_engine._execute_bot_turn(boss, player)

    assert player["mp"] == 30
    assert any(
        event["phase"] == "bot"
        and event["target"] == "player"
        and event["type"] == "mp"
        and event["amount"] == -20
        for event in result["events"]
    )
    assert any(
        event["phase"] == "bot"
        and event["target"] == "bot"
        and event["type"] == "shield"
        and event["amount"] >= 20
        for event in result["events"]
    )


def test_gluttony_skill_emits_heal_event(monkeypatch):
    monkeypatch.setattr(battle_engine, "calculate_damage", lambda *_: 20)
    boss = generate_enemy(15)
    boss["turn_count"] = 2
    boss["hp"] = 100
    boss["max_hp"] = 200
    player = {
        "name": "Hero",
        "hp": 300,
        "max_hp": 300,
        "def_": 5,
        "mp": 50,
        "potions": 1,
        "is_defending": False,
    }

    result = battle_engine._execute_bot_turn(boss, player)

    assert boss["hp"] > 100
    assert any(
        event["phase"] == "bot"
        and event["target"] == "bot"
        and event["type"] == "heal"
        and event["amount"] > 0
        for event in result["events"]
    )


def test_greed_edge_cases_low_player_mp_and_no_passive_trigger():
    """Tham Lam: người chơi < 20 MP thì chỉ cướp phần hiện có (không âm), và không buff khiên khi không có bình máu/defend."""
    greed_boss = {"sin_id": "greed", "shield": 0}
    player = {"mp": 7, "potions": 0, "is_defending": False}

    assert apply_boss_turn_start_passive(greed_boss, player) == ""
    assert greed_boss["shield"] == 0

    res = apply_boss_skill_effect(greed_boss, player, damage_dealt=20)
    assert res["mp_stolen"] == 7
    assert player["mp"] == 0
    assert greed_boss["shield"] == 7


def test_gluttony_lifesteal_does_not_exceed_max_hp():
    """Phàm Ăn: hút máu 30% không được vượt quá max_hp."""
    gluttony_boss = {"sin_id": "gluttony", "hp": 195, "max_hp": 200}
    res = apply_boss_skill_effect(gluttony_boss, {"mp": 50}, damage_dealt=100)
    assert res["hp_healed"] == 5
    assert gluttony_boss["hp"] == 200


def test_envy_skill_does_not_copy_when_player_stats_are_lower():
    """Đố Kỵ: không sao chép khi ATK và DEF của người chơi đều thấp hơn Boss."""
    envy_boss = {"sin_id": "envy", "atk": 40, "def_": 20, "envy_mirror_turns": 0}
    player = {"atk": 15, "def_": 5}

    assert apply_boss_turn_start_passive(envy_boss, player) == ""
    res = apply_boss_skill_effect(envy_boss, player, damage_dealt=20)
    assert res["copied_stats"] == []
    assert envy_boss["atk"] == 40
    assert envy_boss["def_"] == 20


def test_lust_betrayal_recoil_can_defeat_player_in_process_player_action(monkeypatch):
    """Sắc Dục: nếu sát thương dội ngược từ Ấn Ký Phản Bội kéo HP người chơi về 0 -> bot_win ngay."""
    from models.battle_models import StartBattleRequest

    monkeypatch.setattr(battle_engine, "calculate_damage", lambda *_: 40)

    battle = battle_engine.start_new_battle(
        StartBattleRequest(player_name="Hero", character_type="warrior")
    )
    battle["bot"] = battle_engine.create_enemy_for_stage(18)  # Lilithra (lust)
    battle["player"]["hp"] = 15
    battle["player"]["betrayal_mark_turns"] = 1

    result = battle_engine.process_player_action(battle["battle_id"], "attack")
    assert result["player"]["hp"] == 0
    assert result["status"] == "bot_win"


def test_upgrade_clears_boss_debuffs_when_advancing_stage():
    """Qua màn mới phải xóa sạch Ấn Ký Phản Bội (lust) và Áp Lực Trì Trệ (sloth) trên người chơi."""
    from models.battle_models import StartBattleRequest

    battle = battle_engine.start_new_battle(
        StartBattleRequest(player_name="Hero", character_type="warrior")
    )
    battle["stage"] = 18
    battle["status"] = "player_win"
    battle["player"]["betrayal_mark_turns"] = 2
    battle["player"]["sloth_slow_turns"] = 2

    upgraded = battle_engine.upgrade_battle_and_advance(battle["battle_id"])
    assert upgraded["player"]["betrayal_mark_turns"] == 0
    assert upgraded["player"]["sloth_slow_turns"] == 0

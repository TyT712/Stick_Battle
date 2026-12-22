import random
import pytest

from models.battle_models import ActionResponse, Fighter, StartBattleRequest
from services import battle_engine, bot_logic
from services.battle_engine import (
    BATTLE_SESSIONS,
    _execute_bot_turn,
    process_player_action,
    start_new_battle,
    upgrade_battle_and_advance,
)
from services.normal_enemies import (
    NORMAL_ENEMY_CRIT_DAMAGE_MULTIPLIER,
    apply_normal_enemy_crit_passive,
    apply_normal_enemy_multipliers,
    apply_normal_enemy_on_hit_passive,
    choose_normal_enemy,
    generate_normal_enemy_for_stage,
    load_normal_enemies,
)
from services.stage_generator import generate_enemy

EXPECTED_ENEMIES = {
    "shadow_slime": "Slime Bóng Tối",
    "goblin_rogue": "Goblin Đạo Tặc",
    "skeleton_swordsman": "Bộ Xương Kiếm Sĩ",
    "iron_knight": "Kỵ Sĩ Giáp Sắt",
    "ancient_golem": "Golem Đá Cổ",
    "feral_werewolf": "Ma Sói Hoang",
    "dark_mage": "Pháp Sư Hắc Ám",
    "vampire_bat": "Dơi Hút Máu",
    "shadow_assassin": "Sát Thủ Bóng Đêm",
    "flame_imp": "Quỷ Lửa Nhỏ",
}


class _FixedRng:
    """RNG giả lập cố định giá trị random() để kiểm thử xác suất tất định."""

    def __init__(self, value: float):
        self._value = value

    def random(self) -> float:
        return self._value


@pytest.fixture(autouse=True)
def clear_battle_sessions():
    BATTLE_SESSIONS.clear()
    yield
    BATTLE_SESSIONS.clear()


def _get_template(enemy_id: str) -> dict:
    for enemy in load_normal_enemies():
        if enemy["id"] == enemy_id:
            return enemy
    raise KeyError(f"Không tìm thấy quái thường: {enemy_id}")


def _build_combat_enemy(enemy_id: str, stage: int = 1, **overrides) -> dict:
    enemy = apply_normal_enemy_multipliers(
        generate_enemy(stage), _get_template(enemy_id)
    )
    enemy.setdefault("skill_mp_cost", 25)
    enemy.setdefault("skill_level", 1)
    enemy.setdefault("turn_count", 0)
    enemy.update(overrides)
    return enemy


# --- 1. Đủ 10 loại Quái thường & Metadata gắn vào Fighter ---


def test_load_normal_enemies_contains_all_10_types_and_valid_schema():
    """normal_enemies.json phải có đủ 10 loại quái duy nhất với đầy đủ trường cấu hình."""
    enemies = load_normal_enemies()
    assert len(enemies) == 10

    loaded_map = {enemy["id"]: enemy["name"] for enemy in enemies}
    assert loaded_map == EXPECTED_ENEMIES

    special_passives = {}
    for enemy in enemies:
        assert enemy["archetype"]
        assert enemy["avatar_variant"] == enemy["id"]
        assert isinstance(enemy["theme_color"], str) and enemy["theme_color"].startswith("#")

        multipliers = enemy["stat_multipliers"]
        for stat in ("hp", "atk", "def_", "mp"):
            assert stat in multipliers and multipliers[stat] > 0

        ai_profile = enemy["ai_profile"]
        assert isinstance(ai_profile, dict)
        assert "style" in ai_profile

        if enemy["passive"] is not None:
            special_passives[enemy["id"]] = enemy["passive"]

    assert set(special_passives.keys()) == {
        "vampire_bat",
        "shadow_assassin",
        "flame_imp",
    }
    assert special_passives["vampire_bat"]["type"] == "lifesteal"
    assert special_passives["vampire_bat"]["value"] == 0.15
    assert special_passives["shadow_assassin"]["type"] == "crit"
    assert special_passives["shadow_assassin"]["value"] == 0.15
    assert special_passives["flame_imp"]["type"] == "burn"
    assert special_passives["flame_imp"]["value"] == 8
    assert special_passives["flame_imp"]["duration"] == 1


def test_all_10_normal_enemies_validate_in_fighter_model_with_metadata():
    """Cả 10 loại quái thường phải validate gọn qua Pydantic Fighter và giữ đủ metadata."""
    base_stage_1 = generate_enemy(1)

    for template in load_normal_enemies():
        enemy = apply_normal_enemy_multipliers(base_stage_1, template)
        fighter = Fighter(**enemy)

        assert fighter.is_boss is False
        assert fighter.enemy_id == template["id"]
        assert fighter.name == template["name"]
        assert fighter.archetype == template["archetype"]
        assert fighter.ai_profile == template["ai_profile"]
        assert fighter.passive == template["passive"]
        assert fighter.theme_color == template["theme_color"]
        assert fighter.avatar_variant == template["avatar_variant"]

        expected_desc = (
            template["passive"]["description"]
            if isinstance(template["passive"], dict)
            else None
        )
        assert fighter.passive_desc == expected_desc


def test_random_normal_enemy_generation_covers_all_10_types():
    """Sinh ngẫu nhiên nhiều lần phải xuất hiện đủ cả 10 loại quái thường."""
    rng = random.Random(42)
    seen_ids = set()
    previous_id = None

    for _ in range(300):
        enemy = generate_normal_enemy_for_stage(
            stage=1, previous_enemy_id=previous_id, rng=rng
        )
        seen_ids.add(enemy["enemy_id"])
        previous_id = enemy["enemy_id"]

    assert seen_ids == set(EXPECTED_ENEMIES.keys())


# --- 2. Không trùng liên tiếp giữa 2 màn thường liên tiếp ---


def test_choose_normal_enemy_never_repeats_previous_enemy_for_all_10_ids():
    """Với bất kỳ previous_enemy_id nào, choose_normal_enemy không bao giờ chọn trùng."""
    rng = random.Random(123)
    for enemy_id in EXPECTED_ENEMIES:
        for _ in range(50):
            chosen = choose_normal_enemy(previous_enemy_id=enemy_id, rng=rng)
            assert chosen["id"] != enemy_id


def test_generate_normal_enemy_sequence_never_repeats_consecutive_normal_stages():
    """Chuỗi màn thường liên tiếp (1, 2, 4, 5, 7, 8, ...) không bao giờ lặp cùng 1 loại quái."""
    rng = random.Random(2026)
    normal_stages = [stage for stage in range(1, 50) if stage % 3 != 0]

    previous_id = None
    for stage in normal_stages:
        enemy = generate_normal_enemy_for_stage(
            stage=stage, previous_enemy_id=previous_id, rng=rng
        )
        assert enemy["is_boss"] is False
        assert enemy["enemy_id"] != previous_id
        previous_id = enemy["enemy_id"]


def test_upgrade_flow_never_repeats_normal_enemy_including_across_boss_stage():
    """Luồng battle_engine: Màn 1 != Màn 2, Màn 2 != Màn 4 (qua Boss Màn 3), Màn 4 != Màn 5."""
    for _ in range(15):
        battle = start_new_battle(
            StartBattleRequest(player_name="Anh Hùng", character_type="warrior")
        )
        battle_id = battle["battle_id"]
        stage_1_id = battle["bot"]["enemy_id"]
        assert stage_1_id in EXPECTED_ENEMIES

        # Màn 1 -> Màn 2 (thường -> thường)
        battle["status"] = "player_win"
        stage_2 = upgrade_battle_and_advance(battle_id)
        stage_2_id = stage_2["bot"]["enemy_id"]
        assert stage_2["stage"] == 2
        assert stage_2["bot"]["is_boss"] is False
        assert stage_2_id != stage_1_id

        # Màn 2 -> Màn 3 (Boss)
        BATTLE_SESSIONS[battle_id]["status"] = "player_win"
        stage_3 = upgrade_battle_and_advance(battle_id)
        assert stage_3["stage"] == 3
        assert stage_3["bot"]["is_boss"] is True

        # Màn 3 (Boss) -> Màn 4 (màn thường kế tiếp vẫn không trùng Màn 2)
        BATTLE_SESSIONS[battle_id]["status"] = "player_win"
        stage_4 = upgrade_battle_and_advance(battle_id)
        stage_4_id = stage_4["bot"]["enemy_id"]
        assert stage_4["stage"] == 4
        assert stage_4["bot"]["is_boss"] is False
        assert stage_4_id != stage_2_id

        # Màn 4 -> Màn 5 (thường -> thường)
        BATTLE_SESSIONS[battle_id]["status"] = "player_win"
        stage_5 = upgrade_battle_and_advance(battle_id)
        stage_5_id = stage_5["bot"]["enemy_id"]
        assert stage_5["stage"] == 5
        assert stage_5["bot"]["is_boss"] is False
        assert stage_5_id != stage_4_id


@pytest.mark.parametrize("invalid_stage", [0, -1, -5, 3, 6, 9, 12])
def test_generate_normal_enemy_rejects_invalid_or_boss_stages(invalid_stage):
    """stage <= 0 hoặc màn Boss (chia hết cho 3) phải báo lỗi ValueError."""
    with pytest.raises(ValueError):
        generate_normal_enemy_for_stage(invalid_stage)


# --- 3. Giữ đúng tăng tiến cấp số nhân theo màn n & độ khó ---


@pytest.mark.parametrize("enemy_id", list(EXPECTED_ENEMIES.keys()))
def test_normal_enemy_preserves_exponential_scaling_across_stages(enemy_id):
    """Mỗi loại quái áp stat_multipliers đúng trên nền cấp số nhân và mạnh dần theo màn n."""
    template = _get_template(enemy_id)
    multipliers = template["stat_multipliers"]
    stages = [1, 2, 4, 7, 10, 14]
    generated = []

    for stage in stages:
        base = generate_enemy(stage)
        enemy = apply_normal_enemy_multipliers(base, template)
        assert enemy["hp"] == max(1, round(base["hp"] * multipliers["hp"]))
        assert enemy["max_hp"] == enemy["hp"]
        assert enemy["atk"] == max(1, round(base["atk"] * multipliers["atk"]))
        assert enemy["def_"] == max(0, round(base["def_"] * multipliers["def_"]))
        assert enemy["mp"] == max(0, round(base["mp"] * multipliers["mp"]))
        assert enemy["max_mp"] == enemy["mp"]
        assert enemy["potions"] == base["potions"]
        generated.append(enemy)

    # Tăng tiến cấp số nhân: màn sau luôn lớn hơn màn trước (HP, ATK, MP tăng chặt; DEF không giảm và tăng mạnh về sau)
    for earlier, later in zip(generated, generated[1:]):
        assert later["hp"] > earlier["hp"]
        assert later["atk"] > earlier["atk"]
        assert later["def_"] >= earlier["def_"]
        assert later["mp"] > earlier["mp"]
    assert generated[-1]["def_"] > generated[0]["def_"]


def test_generate_normal_enemy_applies_difficulty_scaling_consistently():
    """Cùng 1 seed ở màn 5: chỉ số quái thường phải tăng theo easy < normal < nightmare."""
    easy = generate_normal_enemy_for_stage(5, difficulty="easy", rng=random.Random(7))
    normal = generate_normal_enemy_for_stage(5, difficulty="normal", rng=random.Random(7))
    nightmare = generate_normal_enemy_for_stage(
        5, difficulty="nightmare", rng=random.Random(7)
    )

    assert easy["enemy_id"] == normal["enemy_id"] == nightmare["enemy_id"]
    for stat in ("hp", "atk", "def_", "mp"):
        assert easy[stat] < normal[stat] < nightmare[stat]


# --- 4. Hành vi ai_profile riêng theo nhóm quái ---


def test_ai_profile_differentiates_defensive_and_caster_normal_enemies(monkeypatch):
    """Kỵ Sĩ/Golem thiên về Phòng thủ; Pháp Sư Hắc Ám/Goblin thiên về dùng Skill."""
    player = {"name": "Hero", "hp": 120, "max_hp": 120, "def_": 8}

    # Khi thiếu MP và roll = 0.60:
    # - Golem (defend_chance=0.50 -> ngưỡng 0.50) & Kỵ Sĩ (0.45 -> 0.55) chọn defend
    # - Ma Sói (defend_chance=0.10 -> ngưỡng 0.90) chọn attack
    monkeypatch.setattr(bot_logic.random, "random", lambda: 0.60)
    monkeypatch.setattr(bot_logic, "calculate_damage", lambda *_: 10)

    golem = _build_combat_enemy("ancient_golem", mp=0)
    knight = _build_combat_enemy("iron_knight", mp=0)
    werewolf = _build_combat_enemy("feral_werewolf", mp=0)

    assert bot_logic.bot_take_turn(golem, player)["action"] == "defend"
    assert bot_logic.bot_take_turn(knight, player)["action"] == "defend"
    assert bot_logic.bot_take_turn(werewolf, player)["action"] == "attack"

    # Khi đủ MP và roll = 0.48:
    # - Pháp Sư Hắc Ám (skill_chance=0.60) & Goblin (0.50) chọn skill
    # - Golem (skill_chance=0.25) không chọn skill
    monkeypatch.setattr(bot_logic.random, "random", lambda: 0.48)

    dark_mage = _build_combat_enemy("dark_mage", mp=40)
    goblin = _build_combat_enemy("goblin_rogue", mp=40)
    golem_mp = _build_combat_enemy("ancient_golem", mp=40)

    assert bot_logic.bot_take_turn(dark_mage, player)["action"] == "skill"
    assert bot_logic.bot_take_turn(goblin, player)["action"] == "skill"
    assert bot_logic.bot_take_turn(golem_mp, player)["action"] != "skill"


# --- 5. Nội tại đặc trưng kích hoạt chính xác ---


def test_vampire_bat_lifesteal_passive_heals_15_percent_and_caps_at_max_hp():
    """Dơi Hút Máu hồi 15% sát thương gây ra và không bao giờ vượt quá max_hp."""
    bat = _build_combat_enemy("vampire_bat", hp=40, max_hp=68)
    player = {"name": "Hero", "hp": 100, "max_hp": 100, "def_": 5}

    result = apply_normal_enemy_on_hit_passive(bat, player, damage_dealt=20)
    assert result["passive_type"] == "lifesteal"
    assert result["hp_healed"] == 3  # 15% của 20 = 3
    assert bat["hp"] == 43
    assert "Hút máu" in result["effect_message"]

    # Chặn trần max_hp
    bat["hp"] = 67
    capped = apply_normal_enemy_on_hit_passive(bat, player, damage_dealt=100)
    assert capped["hp_healed"] == 1
    assert bat["hp"] == 68

    # Đã đầy máu thì không hồi thêm và không spam log
    full_res = apply_normal_enemy_on_hit_passive(bat, player, damage_dealt=20)
    assert full_res["hp_healed"] == 0
    assert bat["hp"] == 68
    assert full_res["effect_message"] == ""

    # Không gây sát thương thì không hút máu
    bat["hp"] = 40
    zero_res = apply_normal_enemy_on_hit_passive(bat, player, damage_dealt=0)
    assert zero_res["passive_type"] is None
    assert bat["hp"] == 40


@pytest.mark.parametrize(
    ("action_rolls", "expected_action"),
    [
        ((0.9, 0.0), "attack"),
        ((0.1,), "skill"),
    ],
)
def test_vampire_bat_lifesteal_triggers_in_battle_engine(
    monkeypatch, action_rolls, expected_action
):
    """Trong battle_engine, Dơi Hút Máu hồi 15% sát thương ở cả đánh thường lẫn dùng kỹ năng."""
    rolls = iter(action_rolls)
    monkeypatch.setattr(battle_engine.random, "random", lambda: next(rolls))
    monkeypatch.setattr(battle_engine.random, "uniform", lambda a, b: 1.0)

    bat = _build_combat_enemy("vampire_bat", hp=50, max_hp=100, atk=25, mp=40)
    player = {"name": "Hero", "hp": 120, "max_hp": 120, "def_": 5}

    bot_result = _execute_bot_turn(bat, player)
    assert bot_result["action"] == expected_action

    expected_heal = max(1, round(bot_result["damage"] * 0.15))
    assert bot_result["normal_passive"]["passive_type"] == "lifesteal"
    assert bot_result["normal_passive"]["hp_healed"] == expected_heal
    assert bat["hp"] == 50 + expected_heal
    assert f"hồi {expected_heal} HP" in bot_result["message"]
    heal_events = [
        event
        for event in bot_result["events"]
        if event["phase"] == "bot"
        and event["target"] == "bot"
        and event["type"] == "heal"
        and event["amount"] == expected_heal
    ]
    assert len(heal_events) == 1


def test_shadow_assassin_crit_passive_threshold_15_percent():
    """Sát Thủ Bóng Đêm chí mạng 1.5x sát thương khi roll < 0.15 và không chí mạng khi roll >= 0.15."""
    assassin = _build_combat_enemy("shadow_assassin")

    crit_dmg, is_crit, crit_msg = apply_normal_enemy_crit_passive(
        assassin, 20, rng=_FixedRng(0.1499)
    )
    assert is_crit is True
    assert crit_dmg == round(20 * NORMAL_ENEMY_CRIT_DAMAGE_MULTIPLIER)
    assert "chí mạng" in crit_msg.lower()

    normal_dmg, is_not_crit, no_msg = apply_normal_enemy_crit_passive(
        assassin, 20, rng=_FixedRng(0.15)
    )
    assert is_not_crit is False
    assert normal_dmg == 20
    assert no_msg == ""


@pytest.mark.parametrize(
    ("action_rolls", "expected_action", "expected_base_damage"),
    [
        # atk=25, def_=5 -> attack base=20; roll1=0.9 (không skill), roll2=0.0 (không defend), roll3=0.05 (crit!)
        ((0.9, 0.0, 0.05), "attack", 20),
        # skill: int(25*1.8)=45, def_=5 -> base=40; roll1=0.1 (skill), roll2=0.05 (crit!)
        ((0.1, 0.05), "skill", 40),
    ],
)
def test_shadow_assassin_crit_triggers_in_battle_engine(
    monkeypatch, action_rolls, expected_action, expected_base_damage
):
    """Trong battle_engine, Sát Thủ Bóng Đêm kích hoạt chí mạng ở cả đánh thường lẫn kỹ năng."""
    rolls = iter(action_rolls)
    monkeypatch.setattr(battle_engine.random, "random", lambda: next(rolls))
    monkeypatch.setattr(battle_engine.random, "uniform", lambda a, b: 1.0)

    assassin = _build_combat_enemy("shadow_assassin", atk=25, mp=40)
    player = {"name": "Hero", "hp": 120, "max_hp": 120, "def_": 5}

    bot_result = _execute_bot_turn(assassin, player)
    expected_crit = round(expected_base_damage * NORMAL_ENEMY_CRIT_DAMAGE_MULTIPLIER)

    assert bot_result["action"] == expected_action
    assert bot_result["is_crit"] is True
    assert bot_result["damage"] == expected_crit
    assert player["hp"] == 120 - expected_crit
    assert "chí mạng" in bot_result["message"].lower()


def test_flame_imp_burn_passive_inflicts_1_turn_burn_ticks_and_clears_on_upgrade(
    monkeypatch,
):
    """Quỷ Lửa Nhỏ gây thiêu đốt 8 HP trong 1 lượt, trừ máu ở lượt sau và tự xóa khi qua màn."""
    monkeypatch.setattr(battle_engine.random, "uniform", lambda a, b: 1.0)

    battle = start_new_battle(
        StartBattleRequest(player_name="Kiếm Sĩ", character_type="warrior")
    )
    battle_id = battle["battle_id"]
    battle["bot"] = _build_combat_enemy(
        "flame_imp", hp=200, max_hp=200, atk=15, def_=3, mp=0, potions=0
    )

    # Lượt 1: Quỷ Lửa Nhỏ đánh thường (15 - 8 = 7 dmg) -> gắn thiêu đốt 8 HP trong 1 lượt
    rolls_turn_1 = iter((0.0,))  # mp=0 bỏ qua roll skill; roll defend=0.0 < 0.85 -> attack
    monkeypatch.setattr(battle_engine.random, "random", lambda: next(rolls_turn_1))

    turn_1 = process_player_action(battle_id, "attack")
    ActionResponse(**turn_1)
    assert turn_1["player"]["hp"] == 120 - 7
    assert turn_1["player"]["burn_damage"] == 8
    assert turn_1["player"]["burn_turns"] == 1
    assert any("thiêu đốt nhẹ 8 sát thương trong 1 lượt" in log for log in turn_1["logs"])

    # Lượt 2: Thiêu đốt kích hoạt (-8 HP) rồi hết (0 lượt); ép Quỷ Lửa Nhỏ phòng thủ để không gắn lại burn
    rolls_turn_2 = iter((0.95,))  # >= 0.85 -> defend
    monkeypatch.setattr(battle_engine.random, "random", lambda: next(rolls_turn_2))

    turn_2 = process_player_action(battle_id, "attack")
    assert turn_2["player"]["hp"] == 120 - 7 - 8
    assert turn_2["player"]["burn_turns"] == 0
    assert turn_2["player"]["burn_damage"] == 0
    assert any("bị thiêu đốt, mất 8 HP" in log for log in turn_2["logs"])

    # Nếu còn đang bị thiêu đốt khi thắng màn -> upgrade sang màn mới phải dọn sạch debuff thiêu đốt
    battle["player"]["burn_turns"] = 1
    battle["player"]["burn_damage"] = 8
    battle["bot"]["hp"] = 1
    win_res = process_player_action(battle_id, "attack")
    assert win_res["status"] == "player_win"

    upgraded = upgrade_battle_and_advance(battle_id)
    assert upgraded["player"]["burn_turns"] == 0
    assert upgraded["player"]["burn_damage"] == 0
    assert upgraded["bot"]["enemy_id"] != "flame_imp"


def test_flame_imp_burn_damage_can_defeat_player_on_next_turn(monkeypatch):
    """Thiêu đốt từ Quỷ Lửa Nhỏ có thể hạ gục người chơi ở lượt kế tiếp và trả status bot_win."""
    monkeypatch.setattr(battle_engine.random, "uniform", lambda a, b: 1.0)

    battle = start_new_battle(
        StartBattleRequest(player_name="Kiếm Sĩ", character_type="warrior")
    )
    battle_id = battle["battle_id"]
    battle["bot"] = _build_combat_enemy("flame_imp", hp=200, max_hp=200, mp=0, potions=0)
    battle["player"]["hp"] = 6
    battle["player"]["burn_damage"] = 8
    battle["player"]["burn_turns"] = 1

    result = process_player_action(battle_id, "attack")
    assert result["status"] == "bot_win"
    assert result["player"]["hp"] == 0
    assert any("bị thiêu đốt, mất 8 HP" in log for log in result["logs"])
    assert any("chiến thắng!" in log for log in result["logs"])


def test_non_special_normal_enemies_and_bosses_skip_normal_enemy_passives():
    """7 quái thường không có nội tại và Boss không bao giờ kích hoạt nhánh nội tại quái thường."""
    player = {"name": "Hero", "hp": 100, "max_hp": 100, "def_": 5}

    for enemy_id in (
        "shadow_slime",
        "goblin_rogue",
        "skeleton_swordsman",
        "iron_knight",
        "ancient_golem",
        "feral_werewolf",
        "dark_mage",
    ):
        enemy = _build_combat_enemy(enemy_id, hp=40, max_hp=100)
        dmg, is_crit, msg = apply_normal_enemy_crit_passive(
            enemy, 20, rng=_FixedRng(0.0)
        )
        assert (dmg, is_crit, msg) == (20, False, "")

        on_hit = apply_normal_enemy_on_hit_passive(enemy, player, damage_dealt=20)
        assert on_hit["passive_type"] is None
        assert enemy["hp"] == 40
        assert player.get("burn_turns", 0) == 0

    # Boss ngay cả khi có dict passive tương tự cũng bị bỏ qua nhờ cờ is_boss=True
    boss = generate_enemy(3)
    boss["hp"] = 50
    boss["passive"] = {"type": "crit", "value": 1.0}
    assert apply_normal_enemy_crit_passive(boss, 20, rng=_FixedRng(0.0)) == (20, False, "")

    boss["passive"] = {"type": "lifesteal", "value": 0.5}
    assert apply_normal_enemy_on_hit_passive(boss, player, damage_dealt=20)["passive_type"] is None
    assert boss["hp"] == 50

import pytest

from models.battle_models import StartBattleRequest
from services import battle_engine, bot_logic
from services.boss_sins import (
    GLUTTONY_LIFESTEAL_RATIO,
    apply_boss_skill_effect,
    apply_boss_turn_end_passive,
    get_boss_sin_for_stage,
)

WRATH_STAGE = 6
GLUTTONY_STAGE = 15


def _make_wrath_boss(rage: int, **overrides) -> dict:
    boss = {"sin_id": "wrath", "rage": rage, "max_rage": 100}
    boss.update(overrides)
    return boss


def _make_gluttony_boss(**overrides) -> dict:
    boss = {
        "sin_id": "gluttony",
        "hp": 100,
        "max_hp": 200,
        "atk": 40,
        "def_": 20,
        "turn_count": 1,
    }
    boss.update(overrides)
    return boss


def _make_player() -> dict:
    battle = battle_engine.start_new_battle(
        StartBattleRequest(player_name="Hero", character_type="warrior")
    )
    battle_engine.BATTLE_SESSIONS.pop(battle["battle_id"], None)
    player = battle["player"]
    player["hp"] = player["max_hp"] = 100000
    return player


# --- Phẫn Nộ: chỉ xả Nộ khi đã đầy Nộ ---


@pytest.mark.parametrize("rage", [1, 40, 99])
def test_wrath_skill_keeps_rage_when_not_full(rage):
    boss = _make_wrath_boss(rage)

    result = apply_boss_skill_effect(boss, {}, damage_dealt=50)

    assert boss["rage"] == rage
    assert result["effect_message"] == ""


def test_wrath_skill_keeps_zero_rage_untouched():
    boss = _make_wrath_boss(0)

    result = apply_boss_skill_effect(boss, {}, damage_dealt=50)

    assert boss["rage"] == 0
    assert result["effect_message"] == ""


def test_wrath_skill_releases_all_rage_when_full():
    boss = _make_wrath_boss(100)

    result = apply_boss_skill_effect(boss, {}, damage_dealt=50)

    assert boss["rage"] == 0
    assert "giải phóng 100 điểm Nộ" in result["effect_message"]


def test_wrath_skill_uses_the_boss_own_max_rage():
    not_full = _make_wrath_boss(60, max_rage=80)
    full = _make_wrath_boss(80, max_rage=80)

    apply_boss_skill_effect(not_full, {}, damage_dealt=50)
    apply_boss_skill_effect(full, {}, damage_dealt=50)

    assert not_full["rage"] == 60
    assert full["rage"] == 0


def test_wrath_rage_status_effect_is_removed_after_the_burst():
    boss = _make_wrath_boss(100, status_effects=[{"id": "rage", "label": "Nộ"}])

    apply_boss_skill_effect(boss, {}, damage_dealt=50)

    assert "rage" not in [effect["id"] for effect in boss["status_effects"]]


def test_regular_cycle_skill_in_a_real_turn_does_not_waste_rage(monkeypatch):
    monkeypatch.setattr(bot_logic.random, "random", lambda: 0.99)
    player = _make_player()
    boss = battle_engine.create_enemy_for_stage(WRATH_STAGE)
    boss["mp"] = 999
    boss["turn_count"] = 2  # lượt kế tiếp là lượt thứ 3: đến chu kỳ tung chiêu
    boss["rage"] = 40

    result = battle_engine._execute_bot_turn(boss, player)

    assert result["action"] == "skill"
    assert result["damage"] > 0
    assert boss["rage"] == 40
    assert "giải phóng" not in result["message"]


def test_rage_keeps_building_until_the_automatic_burst_empties_it(monkeypatch):
    monkeypatch.setattr(bot_logic.random, "random", lambda: 0.99)
    player = _make_player()
    boss = battle_engine.create_enemy_for_stage(WRATH_STAGE)
    boss["mp"] = 999
    boss["turn_count"] = 2
    boss["rage"] = 40

    battle_engine._execute_bot_turn(boss, player)  # chiêu thường, Nộ vẫn giữ nguyên
    assert boss["rage"] == 40

    battle_engine._apply_damage_to_bot(boss, 80)  # nhận thêm sát thương -> đầy Nộ
    assert boss["rage"] == 100

    result = battle_engine._execute_bot_turn(boss, player)

    assert "đầy Nộ tung kỹ năng" in result["message"]
    assert "giải phóng 100 điểm Nộ" in result["message"]
    assert boss["rage"] == 0


# --- Phàm Ăn: mô tả khớp với cơ chế thật ---


def test_gluttony_skill_only_heals_and_leaves_stats_unchanged():
    boss = _make_gluttony_boss()

    result = apply_boss_skill_effect(boss, {"mp": 50}, damage_dealt=40)

    assert result["hp_healed"] == round(40 * GLUTTONY_LIFESTEAL_RATIO)
    assert boss["atk"] == 40
    assert boss["def_"] == 20


def test_gluttony_growth_comes_from_the_passive_every_second_turn():
    boss = _make_gluttony_boss(turn_count=1)
    assert apply_boss_turn_end_passive(boss) == ""
    assert boss["atk"] == 40

    boss["turn_count"] = 2
    message = apply_boss_turn_end_passive(boss)

    assert boss["atk"] == 42
    assert "Ăn Tất Cả Để Mạnh Lên" in message


def test_gluttony_skill_description_matches_the_real_mechanic():
    skill_description = get_boss_sin_for_stage(GLUTTONY_STAGE)["signature_skill"]["description"]
    passive = get_boss_sin_for_stage(GLUTTONY_STAGE)["passive"]

    assert "30%" in skill_description
    assert "nội tại" in skill_description
    assert "mỗi 2 lượt" in passive["description"]


def test_wrath_skill_description_says_rage_is_spent_only_when_full():
    description = get_boss_sin_for_stage(WRATH_STAGE)["signature_skill"]["description"]

    assert "đầy Nộ" in description

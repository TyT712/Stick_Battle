import pytest

from models.battle_models import StartBattleRequest
from services import battle_engine, bot_logic
from services.boss_sins import (
    ENVY_MIRROR_DURATION,
    ENVY_PASSIVE_COOLDOWN,
    apply_boss_skill_effect,
    apply_boss_turn_end_passive,
    apply_boss_turn_start_passive,
    get_boss_sin_for_stage,
    init_boss_sin_combat_state,
)

PASSIVE_MESSAGE = "Ngươi Có Gì, Ta Phải Có"


@pytest.fixture(autouse=True)
def clear_sessions():
    battle_engine.BATTLE_SESSIONS.clear()
    yield
    battle_engine.BATTLE_SESSIONS.clear()


def _make_envy_boss(**overrides) -> dict:
    boss = {
        "name": "Nvidia - Đại Tội Đố Kỵ",
        "sin_id": "envy",
        "is_boss": True,
        "atk": 20,
        "def_": 10,
        "envy_mirror_turns": 0,
        "envy_passive_cooldown": 0,
    }
    boss.update(overrides)
    return boss


def _make_player(**overrides) -> dict:
    player = {"atk": 35, "def_": 8}
    player.update(overrides)
    return player


def _run_turns_with_passive_only(boss: dict, player: dict, turns: int) -> list[bool]:
    """Chạy `turns` lượt (chỉ có nội tại, không dùng skill); trả về từng lượt nội tại có kích hoạt hay không."""
    triggered = []
    for _ in range(turns):
        message = apply_boss_turn_start_passive(boss, player)
        triggered.append(PASSIVE_MESSAGE in message)
        apply_boss_turn_end_passive(boss)
    return triggered


# --- Nội tại không sao chép liên tục nữa ---


def test_passive_does_not_copy_again_right_after_the_effect_expires():
    boss = _make_envy_boss()
    player = _make_player()

    triggered = _run_turns_with_passive_only(boss, player, 3)

    # Lượt 1 sao chép (2 lượt), hết hạn cuối lượt 2, lượt 3 phải đang trong thời gian chờ
    assert triggered == [True, False, False]
    assert boss["atk"] == 20


def test_passive_waits_for_the_cooldown_before_copying_again():
    boss = _make_envy_boss()
    player = _make_player()

    triggered = _run_turns_with_passive_only(boss, player, 12)

    assert [turn for turn, fired in enumerate(triggered, start=1) if fired] == [1, 6, 11]


def test_copy_is_not_active_on_most_turns_without_the_skill():
    boss = _make_envy_boss()
    player = _make_player()
    mirrored_turns = 0

    for _ in range(20):
        apply_boss_turn_start_passive(boss, player)
        if boss["atk"] == player["atk"]:
            mirrored_turns += 1
        apply_boss_turn_end_passive(boss)

    assert mirrored_turns == 8  # 2 lượt sao chép trong mỗi chu kỳ 5 lượt (2 + 3 chờ)


def test_cooldown_counter_starts_on_expiry_and_counts_down_each_turn():
    boss = _make_envy_boss()
    player = _make_player()

    apply_boss_turn_start_passive(boss, player)
    assert boss["envy_mirror_turns"] == ENVY_MIRROR_DURATION
    assert boss["envy_passive_cooldown"] == 0
    apply_boss_turn_end_passive(boss)
    assert boss["envy_passive_cooldown"] == 0
    apply_boss_turn_end_passive(boss)  # hết hạn
    assert boss["envy_passive_cooldown"] == ENVY_PASSIVE_COOLDOWN

    for expected in range(ENVY_PASSIVE_COOLDOWN - 1, -1, -1):
        assert apply_boss_turn_start_passive(boss, player) == ""
        assert boss["envy_passive_cooldown"] == expected


def test_passive_does_nothing_and_keeps_ready_when_player_stats_are_not_higher():
    boss = _make_envy_boss(atk=40, def_=20)
    player = _make_player(atk=30, def_=10)

    assert apply_boss_turn_start_passive(boss, player) == ""
    assert boss["envy_passive_cooldown"] == 0
    assert boss["envy_mirror_turns"] == 0

    player["atk"] = 55  # người chơi mạnh lên -> nội tại phải kích hoạt ngay vì chưa bị khóa
    assert PASSIVE_MESSAGE in apply_boss_turn_start_passive(boss, player)
    assert boss["atk"] == 55


# --- Skill Nhân Bản Ganh Tỵ tạo ra giá trị mới ---


def test_skill_copies_stats_when_the_passive_is_on_cooldown():
    boss = _make_envy_boss()
    player = _make_player()

    _run_turns_with_passive_only(boss, player, 2)  # lượt 1-2: nội tại sao chép rồi hết hạn
    assert boss["atk"] == 20

    assert apply_boss_turn_start_passive(boss, player) == ""  # lượt 3: nội tại đang chờ
    result = apply_boss_skill_effect(boss, player, damage_dealt=30)

    assert "sao chép ATK=35" in result["effect_message"]
    assert boss["atk"] == 35
    assert boss["envy_mirror_turns"] == ENVY_MIRROR_DURATION


def test_skill_ignores_the_passive_cooldown():
    boss = _make_envy_boss(envy_passive_cooldown=ENVY_PASSIVE_COOLDOWN)
    player = _make_player()

    result = apply_boss_skill_effect(boss, player, damage_dealt=30)

    assert boss["atk"] == 35
    assert boss["def_"] == 10  # DEF của người chơi thấp hơn nên không sao chép
    assert "sao chép" in result["effect_message"]


def test_skill_does_not_start_or_reset_the_passive_cooldown():
    boss = _make_envy_boss()
    player = _make_player()

    apply_boss_skill_effect(boss, player, damage_dealt=30)

    assert boss["envy_passive_cooldown"] == 0


def test_skill_extends_the_effect_when_the_passive_already_copied_this_turn():
    boss = _make_envy_boss()
    player = _make_player()

    apply_boss_turn_start_passive(boss, player)
    apply_boss_turn_end_passive(boss)
    assert boss["envy_mirror_turns"] == 1

    result = apply_boss_skill_effect(boss, player, damage_dealt=30)

    assert "gia hạn" in result["effect_message"]
    assert boss["envy_mirror_turns"] == ENVY_MIRROR_DURATION


def test_skill_keeps_boss_covered_while_passive_stays_silent():
    boss = _make_envy_boss()
    player = _make_player()
    pattern = []

    for turn in range(1, 10):
        message = apply_boss_turn_start_passive(boss, player)
        if turn % 3 == 0:  # chu kỳ skill của Boss
            message += apply_boss_skill_effect(boss, player, 30)["effect_message"]
        pattern.append(boss["atk"] == player["atk"])
        apply_boss_turn_end_passive(boss)

    # Nội tại: lượt 1-2. Skill: lượt 3-4, rồi lượt 6-7, rồi lượt 9. Không bị sao chép liên tục
    assert pattern == [True, True, True, True, False, True, True, False, True]


# --- Khởi tạo & dữ liệu ---


def test_init_sets_cooldown_only_for_envy_boss():
    envy = init_boss_sin_combat_state({"sin_id": "envy"})
    greed = init_boss_sin_combat_state({"sin_id": "greed"})

    assert envy["envy_passive_cooldown"] == 0
    assert "envy_passive_cooldown" not in greed


def test_real_envy_boss_of_stage_12_starts_without_cooldown():
    enemy = battle_engine.create_enemy_for_stage(12)

    assert enemy["sin_id"] == "envy"
    assert enemy["envy_passive_cooldown"] == 0


def test_passive_description_mentions_the_cooldown():
    description = get_boss_sin_for_stage(12)["passive"]["description"]

    assert f"{ENVY_PASSIVE_COOLDOWN} lượt" in description


# --- Trong trận thật ---


def test_passive_message_appears_only_on_allowed_turns_in_a_real_battle(monkeypatch):
    def fake_bot_take_turn(bot, player, damage_multiplier=1.0, turn_count=None):
        return {"action": "defend", "damage": 0, "message": "Máy phòng thủ."}

    monkeypatch.setattr(bot_logic, "bot_take_turn", fake_bot_take_turn)
    battle = battle_engine.start_new_battle(
        StartBattleRequest(player_name="Hero", character_type="warrior")
    )
    battle["bot"] = battle_engine.create_enemy_for_stage(12)
    battle["bot"]["hp"] = battle["bot"]["max_hp"] = 100000
    battle["bot"]["atk"] = 10
    battle["bot"]["def_"] = 1
    battle["player"]["hp"] = battle["player"]["max_hp"] = 100000
    battle["player"]["atk"] = 50
    battle["player"]["def_"] = 5

    turns_with_passive = []
    for turn in range(1, 13):
        result = battle_engine.process_player_action(battle["battle_id"], "defend")
        if any(PASSIVE_MESSAGE in line for line in result["logs"]):
            turns_with_passive.append(turn)

    assert turns_with_passive == [1, 6, 11]

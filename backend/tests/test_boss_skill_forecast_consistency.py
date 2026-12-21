import pytest

from models.battle_models import StartBattleRequest
from services import battle_engine, bot_logic
from services.battle_engine import build_battle_response, calculate_boss_turns_until_skill


@pytest.fixture(autouse=True)
def clear_sessions():
    battle_engine.BATTLE_SESSIONS.clear()
    yield
    battle_engine.BATTLE_SESSIONS.clear()


def _make_bot(is_boss: bool = True, mp: int = 100, **overrides) -> dict:
    bot = {
        "name": "Boss thử nghiệm",
        "is_boss": is_boss,
        "hp": 500,
        "max_hp": 500,
        "mp": mp,
        "skill_mp_cost": 25,
        "atk": 30,
        "def_": 10,
        "potions": 0,
        "turn_count": 0,
    }
    bot.update(overrides)
    return bot


def _make_player() -> dict:
    return {"name": "Hero", "hp": 1000, "max_hp": 1000, "def_": 5}


# --- bot_take_turn: Boss chỉ tung chiêu theo chu kỳ 3 lượt ---


@pytest.mark.parametrize("turn_count", [1, 2, 4, 5, 7, 8, 10])
def test_boss_does_not_use_random_skill_on_non_third_turns(monkeypatch, turn_count):
    monkeypatch.setattr(bot_logic.random, "random", lambda: 0.0)  # luôn trúng 40% xác suất skill

    result = bot_logic.bot_take_turn(_make_bot(), _make_player(), turn_count=turn_count)

    assert result["action"] != "skill"


@pytest.mark.parametrize("turn_count", [1, 2, 4, 5])
def test_normal_enemy_still_uses_random_skill_when_roll_succeeds(monkeypatch, turn_count):
    monkeypatch.setattr(bot_logic.random, "random", lambda: 0.0)

    result = bot_logic.bot_take_turn(
        _make_bot(is_boss=False), _make_player(), turn_count=turn_count
    )

    assert result["action"] == "skill"


@pytest.mark.parametrize("turn_count", [3, 6, 9, 12])
def test_boss_uses_skill_on_every_third_turn_when_mp_is_enough(monkeypatch, turn_count):
    monkeypatch.setattr(bot_logic.random, "random", lambda: 0.99)  # roll xấu nhất cho skill ngẫu nhiên

    result = bot_logic.bot_take_turn(_make_bot(), _make_player(), turn_count=turn_count)

    assert result["action"] == "skill"


def test_boss_skips_third_turn_skill_when_mp_is_not_enough(monkeypatch):
    monkeypatch.setattr(bot_logic.random, "random", lambda: 0.0)

    result = bot_logic.bot_take_turn(_make_bot(mp=24), _make_player(), turn_count=3)

    assert result["action"] != "skill"


def test_boss_never_uses_skill_outside_the_three_turn_cycle_with_real_randomness():
    import random

    for seed in range(20):
        random.seed(seed)
        for turn_count in range(1, 61):
            bot = _make_bot()
            result = bot_logic.bot_take_turn(bot, _make_player(), turn_count=turn_count)
            if result["action"] == "skill":
                assert turn_count % 3 == 0, (seed, turn_count)


# --- bot_take_turn: Boss Phẫn Nộ đầy Nộ tự bùng nổ chiêu ---


def test_wrath_boss_with_full_rage_uses_skill_even_without_mp(monkeypatch):
    monkeypatch.setattr(bot_logic.random, "random", lambda: 0.99)
    bot = _make_bot(mp=0, sin_id="wrath", rage=100, max_rage=100)

    result = bot_logic.bot_take_turn(bot, _make_player(), turn_count=1)

    assert result["action"] == "skill"
    assert "bùng nổ" in result["message"]


def test_wrath_boss_without_full_rage_does_not_burst(monkeypatch):
    monkeypatch.setattr(bot_logic.random, "random", lambda: 0.0)
    bot = _make_bot(mp=0, sin_id="wrath", rage=99, max_rage=100)

    result = bot_logic.bot_take_turn(bot, _make_player(), turn_count=1)

    assert result["action"] != "skill"


def test_full_rage_on_a_non_wrath_boss_does_not_burst(monkeypatch):
    monkeypatch.setattr(bot_logic.random, "random", lambda: 0.0)
    bot = _make_bot(mp=0, sin_id="pride", rage=100, max_rage=100)

    result = bot_logic.bot_take_turn(bot, _make_player(), turn_count=1)

    assert result["action"] != "skill"


def test_normal_enemy_never_bursts_even_with_full_rage_fields(monkeypatch):
    monkeypatch.setattr(bot_logic.random, "random", lambda: 0.99)
    bot = _make_bot(is_boss=False, mp=0, sin_id="wrath", rage=100, max_rage=100)

    result = bot_logic.bot_take_turn(bot, _make_player(), turn_count=1)

    assert result["action"] != "skill"


# --- calculate_boss_turns_until_skill ---


@pytest.mark.parametrize("turn_count", [0, 1, 2, 3, 4, 5])
def test_forecast_is_one_when_wrath_boss_has_full_rage(turn_count):
    bot = _make_bot(mp=0, sin_id="wrath", rage=100, max_rage=100, turn_count=turn_count)

    assert calculate_boss_turns_until_skill(bot) == 1


def test_forecast_is_one_for_full_rage_even_when_mp_is_enough():
    bot = _make_bot(mp=100, sin_id="wrath", rage=100, max_rage=100, turn_count=0)

    assert calculate_boss_turns_until_skill(bot) == 1


def test_forecast_keeps_normal_rules_for_wrath_boss_without_full_rage():
    low_mp = _make_bot(mp=0, sin_id="wrath", rage=40, max_rage=100, turn_count=1)
    enough_mp = _make_bot(mp=100, sin_id="wrath", rage=40, max_rage=100, turn_count=1)

    assert calculate_boss_turns_until_skill(low_mp) is None
    assert calculate_boss_turns_until_skill(enough_mp) == 2


def test_forecast_ignores_rage_of_non_wrath_boss_and_non_boss():
    pride = _make_bot(mp=0, sin_id="pride", rage=100, max_rage=100)
    normal = _make_bot(is_boss=False, mp=100, sin_id="wrath", rage=100, max_rage=100)

    assert calculate_boss_turns_until_skill(pride) is None
    assert calculate_boss_turns_until_skill(normal) is None


# --- Cảnh báo phải khớp với hành động thật của Boss trong trận ---


def _start_boss_battle(stage: int) -> dict:
    battle = battle_engine.start_new_battle(
        StartBattleRequest(player_name="Hero", character_type="warrior")
    )
    battle["bot"] = battle_engine.create_enemy_for_stage(stage)
    battle["bot"]["hp"] = battle["bot"]["max_hp"] = 100000
    battle["bot"]["mp"] = 999
    battle["player"]["hp"] = battle["player"]["max_hp"] = 100000
    return battle


def test_forecast_matches_real_boss_skill_turns_in_a_full_battle(monkeypatch):
    monkeypatch.setattr(bot_logic.random, "random", lambda: 0.0)  # trước đây luôn kích hoạt skill ngẫu nhiên
    battle = _start_boss_battle(3)  # Boss Kiêu Ngạo

    for _ in range(9):
        forecast = build_battle_response(battle)["boss_turns_until_skill"]
        result = battle_engine.process_player_action(battle["battle_id"], "defend")
        used_skill = any("dùng kỹ năng" in line for line in result["logs"])

        assert used_skill == (forecast == 1)


def test_wrath_boss_with_full_rage_warns_then_bursts_on_next_turn():
    battle = _start_boss_battle(6)  # Boss Phẫn Nộ
    battle["bot"]["mp"] = 0
    battle["bot"]["rage"] = battle["bot"]["max_rage"]

    assert build_battle_response(battle)["boss_turns_until_skill"] == 1

    result = battle_engine.process_player_action(battle["battle_id"], "defend")

    assert any("đầy Nộ tung kỹ năng" in line for line in result["logs"])
    assert result["bot"]["rage"] == 0
    assert result["boss_turns_until_skill"] is None

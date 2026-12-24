import pytest

from models.battle_models import StartBattleRequest
from services import battle_engine, bot_logic
from services.battle_engine import apply_damage_multiplier

HIGH_DEF = 10_000  # DEF rất cao: sát thương gốc luôn rơi về mức sàn 1
WRATH_STAGE = 6


@pytest.mark.parametrize(
    "atk, defense, expected_damage",
    [
        (100, 0, 100),
        (100, 40, 50),
        (100, 120, 25),
        (20, 40, 10),
        (100, -40, 100),
        (0, 0, 1),
        (20, HIGH_DEF, 1),
    ],
)
def test_calculate_damage_scales_with_defense(monkeypatch, atk, defense, expected_damage):
    monkeypatch.setattr(battle_engine.random, "uniform", lambda low, high: 1.0)

    assert battle_engine.calculate_damage(atk, defense) == expected_damage


def _make_player(**overrides) -> dict:
    battle = battle_engine.start_new_battle(
        StartBattleRequest(player_name="Hero", character_type="warrior")
    )
    battle_engine.BATTLE_SESSIONS.pop(battle["battle_id"], None)
    player = battle["player"]
    player["hp"] = player["max_hp"] = 100000
    player["def_"] = HIGH_DEF
    player.update(overrides)
    return player


def _make_normal_enemy() -> dict:
    enemy = battle_engine.create_enemy_for_stage(1)
    enemy["mp"] = 0
    enemy["potions"] = 0
    enemy["passive"] = None
    return enemy


def _make_wrath_boss() -> dict:
    boss = battle_engine.create_enemy_for_stage(WRATH_STAGE)
    boss["potions"] = 0
    boss["rage"] = 0
    return boss


@pytest.fixture
def always_attack(monkeypatch):
    """Ép bot không hồi máu / dùng skill / phòng thủ ngẫu nhiên: chỉ đánh thường."""
    monkeypatch.setattr(bot_logic.random, "random", lambda: 0.0)


# --- Hàm nhân hệ số sát thương ---


@pytest.mark.parametrize(
    "damage, multiplier",
    [(1, 0.5), (2, 0.5), (3, 0.5), (1, 0.575), (1, 0.01)],
)
def test_multiplier_never_reduces_a_landed_hit_below_one(damage, multiplier):
    assert apply_damage_multiplier(damage, multiplier) == 1


@pytest.mark.parametrize(
    "damage, multiplier",
    [(10, 0.5), (7, 0.5), (100, 0.5), (20, 1.0), (20, 1.15), (40, 0.575)],
)
def test_multiplier_keeps_the_previous_rounding_for_larger_hits(damage, multiplier):
    assert apply_damage_multiplier(damage, multiplier) == int(damage * multiplier)


@pytest.mark.parametrize("damage", [0, -3])
def test_multiplier_leaves_zero_damage_at_zero(damage):
    assert apply_damage_multiplier(damage, 0.5) == 0


# --- Quái đánh người chơi đang phòng thủ ---


def test_normal_attack_under_player_defense_still_deals_one_damage(always_attack):
    player = _make_player()
    enemy = _make_normal_enemy()
    hp_before = player["hp"]

    result = bot_logic.bot_take_turn(enemy, player, damage_multiplier=0.5)

    assert result["action"] == "attack"
    assert result["damage"] == 1
    assert player["hp"] == hp_before - 1


def test_defend_turn_takes_one_damage_from_a_weak_hit(always_attack):
    player = _make_player()
    enemy = _make_normal_enemy()
    hp_before = player["hp"]

    battle_engine.handle_defend(player, enemy)

    assert player["hp"] == hp_before - 1


def test_boss_attack_under_player_defense_still_deals_one_damage(always_attack):
    player = _make_player()
    boss = _make_wrath_boss()
    boss["turn_count"] = 0  # lượt kế tiếp là lượt 1: không phải lượt tung chiêu
    hp_before = player["hp"]

    result = battle_engine._execute_bot_turn(boss, player, damage_multiplier=0.5)

    assert result["action"] == "attack"
    assert result["damage"] == 1
    assert player["hp"] == hp_before - 1


def test_boss_skill_under_player_defense_still_deals_one_damage():
    player = _make_player(is_defending=True)
    boss = _make_wrath_boss()
    boss["mp"] = 999
    boss["turn_count"] = 2  # lượt kế tiếp là lượt thứ 3: đến chu kỳ tung chiêu
    hp_before = player["hp"]

    result = battle_engine._execute_bot_turn(boss, player, damage_multiplier=0.5)

    assert result["action"] == "skill"
    assert result["damage"] == 1
    assert player["hp"] == hp_before - 1


def test_on_hit_passive_still_triggers_on_a_defended_one_damage_hit(always_attack):
    player = _make_player()
    enemy = _make_normal_enemy()
    enemy["passive"] = {"type": "lifesteal", "value": 0.15}
    enemy["hp"] = enemy["max_hp"] - 10
    hp_before = enemy["hp"]

    result = battle_engine._execute_bot_turn(enemy, player, damage_multiplier=0.5)

    assert result["damage"] == 1
    assert result["normal_passive"]["hp_healed"] == 1
    assert enemy["hp"] == hp_before + 1


# --- Người chơi đánh Máy đang phòng thủ ---


def test_hit_on_defending_bot_still_deals_one_damage():
    enemy = _make_normal_enemy()
    enemy["is_defending"] = True
    hp_before = enemy["hp"]
    events: list[dict] = []

    damage, message = battle_engine._apply_damage_to_bot(enemy, 1, events)

    assert damage == 1
    assert enemy["hp"] == hp_before - 1
    assert enemy["is_defending"] is False
    assert "giảm 50% sát thương" in message
    assert events == [
        {"phase": "player", "target": "bot", "type": "damage", "amount": 1, "is_crit": False}
    ]


def test_wrath_boss_still_gains_rage_from_a_defended_one_damage_hit():
    boss = _make_wrath_boss()
    boss["is_defending"] = True

    battle_engine._apply_damage_to_bot(boss, 1)

    assert boss["rage"] == 1


def test_defended_bot_larger_hits_are_still_halved():
    enemy = _make_normal_enemy()
    enemy["is_defending"] = True
    hp_before = enemy["hp"]

    damage, _ = battle_engine._apply_damage_to_bot(enemy, 10)

    assert damage == 5
    assert enemy["hp"] == hp_before - 5


def test_zero_raw_damage_stays_zero_even_when_bot_defends():
    enemy = _make_normal_enemy()
    enemy["is_defending"] = True
    hp_before = enemy["hp"]

    damage, _ = battle_engine._apply_damage_to_bot(enemy, 0)

    assert damage == 0
    assert enemy["hp"] == hp_before

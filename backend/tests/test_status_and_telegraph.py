import pytest

from models.battle_models import ActionResponse
from services.battle_engine import (
    apply_burn_effect,
    build_battle_response,
    calculate_boss_turns_until_skill,
    create_initial_fighter,
    normalize_status_effects,
)
from services.boss_sins import apply_sloth_slow_to_player_damage


def _effect_by_id(fighter):
    return {effect["id"]: effect for effect in fighter["status_effects"]}


def test_burn_status_effect_activation_and_turn_lifecycle():
    fighter = {
        "name": "Người chơi",
        "hp": 100,
        "burn_damage": 8,
        "burn_turns": 2,
        "status_effects": [],
    }

    normalize_status_effects(fighter)
    burn = _effect_by_id(fighter)["burn"]
    assert burn == {
        "id": "burn",
        "label": "Thiêu đốt",
        "kind": "debuff",
        "remaining_turns": 2,
    }

    first_tick = apply_burn_effect(fighter)
    assert first_tick["damage"] == 8
    assert first_tick["remaining_turns"] == 1
    assert fighter["hp"] == 92
    assert fighter["status_effects"][0]["remaining_turns"] == 1

    second_tick = apply_burn_effect(fighter)
    assert second_tick["damage"] == 8
    assert second_tick["remaining_turns"] == 0
    assert fighter["hp"] == 84
    assert fighter["burn_damage"] == 0
    assert "burn" not in _effect_by_id(fighter)


def test_weakening_status_effect_activation_and_expiration():
    fighter = {
        "name": "Người chơi",
        "hp": 100,
        "sloth_slow_turns": 2,
        "status_effects": [],
    }

    normalize_status_effects(fighter)
    weaken = _effect_by_id(fighter)["weaken"]
    assert weaken == {
        "id": "weaken",
        "label": "Suy yếu",
        "kind": "debuff",
        "remaining_turns": 2,
    }

    reduced_damage, message = apply_sloth_slow_to_player_damage(fighter, 100)
    assert reduced_damage == 85
    assert "còn 1 lượt" in message
    assert fighter["sloth_slow_turns"] == 1
    assert fighter["status_effects"][0]["remaining_turns"] == 1

    reduced_damage, message = apply_sloth_slow_to_player_damage(fighter, 100)
    assert reduced_damage == 85
    assert "còn 0 lượt" in message
    assert fighter["sloth_slow_turns"] == 0
    assert "weaken" not in _effect_by_id(fighter)


def test_defend_status_effect_is_active_only_while_defending():
    fighter = {
        "name": "Người chơi",
        "is_defending": True,
        "status_effects": [],
    }

    normalize_status_effects(fighter)
    assert _effect_by_id(fighter)["defend"] == {
        "id": "defend",
        "label": "Phòng thủ",
        "kind": "buff",
        "remaining_turns": 1,
    }

    fighter["is_defending"] = False
    normalize_status_effects(fighter)
    assert "defend" not in _effect_by_id(fighter)


def test_status_effects_are_removed_when_runtime_counters_are_zero():
    fighter = {
        "burn_turns": 0,
        "burn_damage": 8,
        "sloth_slow_turns": 0,
        "is_defending": False,
        "rage": 0,
        "status_effects": [
            {"id": "burn", "label": "Hiệu ứng cũ", "kind": "debuff", "remaining_turns": 2},
            {"id": "custom", "label": "Hiệu ứng tự do", "kind": "buff", "remaining_turns": 2},
        ],
    }

    normalize_status_effects(fighter)
    assert _effect_by_id(fighter) == {
        "custom": {
            "id": "custom",
            "label": "Hiệu ứng tự do",
            "kind": "buff",
            "remaining_turns": 2,
        }
    }


@pytest.mark.parametrize(
    ("turn_count", "expected_turns"),
    [
        (0, 3),
        (1, 2),
        (2, 1),
        (3, 3),
        (5, 1),
        (6, 3),
    ],
)
def test_boss_skill_uses_three_turn_countdown(turn_count, expected_turns):
    boss = {
        "is_boss": True,
        "mp": 30,
        "skill_mp_cost": 25,
        "turn_count": turn_count,
    }

    assert calculate_boss_turns_until_skill(boss) == expected_turns


@pytest.mark.parametrize(
    "boss",
    [
        {"is_boss": False, "mp": 50, "skill_mp_cost": 25, "turn_count": 1},
        {"is_boss": True, "mp": 24, "skill_mp_cost": 25, "turn_count": 1},
    ],
)
def test_boss_skill_forecast_is_none_when_unavailable(boss):
    assert calculate_boss_turns_until_skill(boss) is None


@pytest.mark.parametrize(
    ("is_boss", "mp", "turn_count", "expected"),
    [
        (True, 25, 2, 1),
        (True, 24, 2, None),
        (False, 50, 2, None),
    ],
)
def test_build_battle_response_includes_boss_skill_forecast(
    is_boss, mp, turn_count, expected
):
    player = create_initial_fighter("warrior", "Player")
    bot = create_initial_fighter("warrior", "Boss")
    bot.update(
        {
            "is_boss": is_boss,
            "mp": mp,
            "skill_mp_cost": 25,
            "turn_count": turn_count,
        }
    )
    battle = {
        "battle_id": "status-telegraph-battle",
        "status": "ongoing",
        "player": player,
        "bot": bot,
        "turn": "player",
    }

    response = build_battle_response(battle, logs=["Test"])

    assert response["boss_turns_until_skill"] == expected
    validated = ActionResponse(**response)
    assert validated.boss_turns_until_skill == expected

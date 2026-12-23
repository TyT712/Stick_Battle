import pytest

from models.battle_models import ActionResponse
from services.battle_engine import (
    build_battle_response,
    calculate_boss_turns_until_skill,
    create_initial_fighter,
)


@pytest.mark.parametrize(
    ("turn_count", "expected_turns"),
    [(0, 3), (1, 2), (2, 1), (3, 3), (5, 1), (6, 3)],
)
def test_boss_turns_until_skill_counts_to_next_multiple_of_three(
    turn_count, expected_turns
):
    boss = {
        "is_boss": True,
        "mp": 30,
        "skill_mp_cost": 25,
        "turn_count": turn_count,
    }

    assert calculate_boss_turns_until_skill(boss) == expected_turns


def test_boss_turns_until_skill_is_none_for_non_boss_or_insufficient_mp():
    non_boss = {"is_boss": False, "mp": 50, "skill_mp_cost": 25, "turn_count": 1}
    low_mp_boss = {"is_boss": True, "mp": 24, "skill_mp_cost": 25, "turn_count": 1}

    assert calculate_boss_turns_until_skill(non_boss) is None
    assert calculate_boss_turns_until_skill(low_mp_boss) is None


def test_battle_response_includes_boss_turn_forecast():
    player = create_initial_fighter("warrior", "Player")
    bot = create_initial_fighter("warrior", "Boss")
    bot.update(
        {
            "is_boss": True,
            "mp": 25,
            "skill_mp_cost": 25,
            "turn_count": 2,
        }
    )
    battle = {
        "battle_id": "test-battle",
        "status": "ongoing",
        "player": player,
        "bot": bot,
        "turn": "player",
    }

    response = build_battle_response(battle, logs=[])

    assert response["boss_turns_until_skill"] == 1
    assert ActionResponse(**response).boss_turns_until_skill == 1

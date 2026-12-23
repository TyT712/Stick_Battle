import random

import pytest
from pydantic import ValidationError

from models.battle_models import (
    ActionResponse,
    Fighter,
    StartBattleRequest,
    StartBattleResponse,
    UpgradeResponse,
)
from services import battle_engine
from services.stage_generator import generate_enemy

BOSS_TITLES = {
    "pride": "Đại Tội Kiêu Ngạo",
    "wrath": "Đại Tội Phẫn Nộ",
    "greed": "Đại Tội Tham Lam",
    "envy": "Đại Tội Đố Kỵ",
    "gluttony": "Đại Tội Phàm Ăn",
    "lust": "Đại Tội Dục Vọng",
    "sloth": "Đại Tội Lười Biếng",
}


@pytest.fixture(autouse=True)
def isolate_shared_state():
    """Trả lại bộ sinh số ngẫu nhiên và danh sách trận như cũ để không ảnh hưởng test của file khác."""
    rng_state = random.getstate()
    sessions_before = set(battle_engine.BATTLE_SESSIONS)
    yield
    for battle_id in set(battle_engine.BATTLE_SESSIONS) - sessions_before:
        battle_engine.BATTLE_SESSIONS.pop(battle_id, None)
    random.setstate(rng_state)


def _start_battle():
    return battle_engine.start_new_battle(
        StartBattleRequest(player_name="Hero", character_type="warrior")
    )


@pytest.mark.parametrize(
    ("stage", "expected_sin_id", "expected_cycle"),
    [
        (3, "pride", 1),
        (6, "wrath", 1),
        (9, "greed", 1),
        (12, "envy", 1),
        (15, "gluttony", 1),
        (18, "lust", 1),
        (21, "sloth", 1),
        (24, "pride", 2),
        (27, "wrath", 2),
        (42, "sloth", 2),
        (45, "pride", 3),
    ],
)
def test_fighter_model_keeps_boss_title_and_cycle(stage, expected_sin_id, expected_cycle):
    """Fighter phải giữ title + cycle của Boss, nếu không API sẽ cắt mất hai trường này."""
    fighter = Fighter(**generate_enemy(stage))

    assert fighter.is_boss is True
    assert fighter.sin_key == expected_sin_id
    assert fighter.title == BOSS_TITLES[expected_sin_id]
    assert fighter.cycle == expected_cycle

    dumped = fighter.model_dump()
    assert dumped["title"] == BOSS_TITLES[expected_sin_id]
    assert dumped["cycle"] == expected_cycle


@pytest.mark.parametrize(
    ("stage", "short_name"),
    [(3, "Valkov"), (21, "Somnior"), (24, "Valkov"), (45, "Valkov")],
)
def test_boss_name_keeps_short_name_title_format_for_frontend(stage, short_name):
    """Frontend tách tên ngắn dựa trên chuỗi ' - <danh hiệu>' trong name, nên name phải giữ định dạng này."""
    enemy = generate_enemy(stage)

    assert enemy["name"].startswith(f"{short_name} - {enemy['title']}")
    if enemy["cycle"] > 1:
        assert enemy["name"].endswith(f"(Vòng {enemy['cycle']})")
    else:
        assert "(Vòng" not in enemy["name"]


@pytest.mark.parametrize("stage", [1, 2, 4, 23, 25])
def test_normal_enemy_has_no_title_and_default_cycle(stage):
    fighter = Fighter(**generate_enemy(stage))

    assert fighter.is_boss is False
    assert fighter.title is None
    assert fighter.cycle == 1


def test_fighter_defaults_when_title_and_cycle_are_missing():
    fighter = Fighter(name="Hero", hp=10, max_hp=10, atk=1, def_=1, mp=1, max_mp=1)

    assert fighter.title is None
    assert fighter.cycle == 1


@pytest.mark.parametrize("bad_cycle", [0, -1])
def test_fighter_rejects_cycle_below_one(bad_cycle):
    with pytest.raises(ValidationError):
        Fighter(
            name="Boss",
            hp=10,
            max_hp=10,
            atk=1,
            def_=1,
            mp=1,
            max_mp=1,
            cycle=bad_cycle,
        )


def test_start_response_keeps_default_title_and_cycle_for_stage_1_enemy():
    battle = _start_battle()

    response = StartBattleResponse.model_validate(
        battle_engine.build_battle_response(battle, logs=[])
    )

    assert response.bot.is_boss is False
    assert response.bot.title is None
    assert response.bot.cycle == 1


def test_upgrade_to_stage_24_response_exposes_cycle_2_title_and_name():
    """Qua Màn 23 sang Màn 24 (Valkov, Vòng 2): API phải trả title + cycle = 2 cho frontend."""
    battle = _start_battle()
    battle["stage"] = 23
    battle["status"] = "player_win"

    upgraded = battle_engine.upgrade_battle_and_advance(battle["battle_id"])
    response = UpgradeResponse.model_validate(upgraded)

    assert response.stage == 24
    assert response.bot.is_boss is True
    assert response.bot.sin_key == "pride"
    assert response.bot.title == "Đại Tội Kiêu Ngạo"
    assert response.bot.cycle == 2
    assert response.bot.name.endswith("(Vòng 2)")

    payload = response.model_dump(mode="json")
    assert payload["bot"]["title"] == "Đại Tội Kiêu Ngạo"
    assert payload["bot"]["cycle"] == 2


def test_upgrade_to_stage_21_response_reports_cycle_1():
    battle = _start_battle()
    battle["stage"] = 20
    battle["status"] = "player_win"

    upgraded = battle_engine.upgrade_battle_and_advance(battle["battle_id"])
    response = UpgradeResponse.model_validate(upgraded)

    assert response.stage == 21
    assert response.bot.sin_key == "sloth"
    assert response.bot.title == "Đại Tội Lười Biếng"
    assert response.bot.cycle == 1


def test_action_response_keeps_boss_title_and_cycle_during_combat():
    battle = _start_battle()
    battle["stage"] = 24
    battle["bot"] = battle_engine.create_enemy_for_stage(24)

    result = battle_engine.process_player_action(battle["battle_id"], "defend")
    response = ActionResponse.model_validate(result)

    assert response.bot.title == "Đại Tội Kiêu Ngạo"
    assert response.bot.cycle == 2
    assert response.player.title is None
    assert response.player.cycle == 1

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from models.battle_models import StartBattleRequest
from routers.battle import router as battle_router
from services import battle_engine, bot_logic, relic_engine
from services.battle_engine import (
    BATTLE_SESSIONS,
    process_player_action,
    start_new_battle,
    upgrade_battle_and_advance,
)


app = FastAPI()
app.include_router(battle_router)
client = TestClient(app)


@pytest.fixture(autouse=True)
def clear_sessions():
    BATTLE_SESSIONS.clear()
    yield
    BATTLE_SESSIONS.clear()


def _state(relics, player_extra=None, bot_extra=None):
    player = {
        "name": "Stickman",
        "character_type": "warrior",
        "hp": 100,
        "max_hp": 100,
        "atk": 20,
        "mp": 50,
        "max_mp": 50,
        "skill_mp_cost": 25,
        "skill_level": 1,
        "relics": list(relics),
    }
    bot = {"name": "Quái", "hp": 100, "max_hp": 100, "def_": 0}
    player.update(player_extra or {})
    bot.update(bot_extra or {})
    return {"player": player, "bot": bot, "logs": []}


def _plain_bot(hp):
    return {
        "name": "Quái",
        "hp": hp,
        "max_hp": hp,
        "atk": 10,
        "def_": 0,
        "mp": 0,
        "max_mp": 0,
        "skill_mp_cost": 25,
        "is_boss": False,
    }


def _fixed_damage():
    return lambda a, b: 1.0


def _bot_attacks_for(monkeypatch, damage):
    def fake_attack(bot, player, damage_multiplier=1.0):
        player["hp"] = max(0, player["hp"] - damage)
        return {"action": "attack", "damage": damage, "message": "Quái tấn công."}

    monkeypatch.setattr(bot_logic, "bot_take_turn", fake_attack)


def _bot_defends(monkeypatch):
    monkeypatch.setattr(
        bot_logic,
        "bot_take_turn",
        lambda bot, player, damage_multiplier=1.0: {
            "action": "defend",
            "message": "Quái phòng thủ.",
        },
    )


def _battle_with(relics, player_extra=None, bot=None):
    battle = start_new_battle(StartBattleRequest())
    battle["player"].update({"relics": list(relics), **(player_extra or {})})
    if bot is not None:
        battle["bot"] = bot
    return battle


# ---------- relic_engine ----------


def test_has_relic_checks_the_player_relic_list():
    player = {"relics": ["thorn_armor"]}

    assert relic_engine.has_relic(player, "thorn_armor") is True
    assert relic_engine.has_relic(player, "vampiric_ring") is False
    assert relic_engine.has_relic({}, "thorn_armor") is False


def test_relics_json_is_read_only_once():
    relic_engine._load_relics.cache_clear()

    relic_engine.get_relic("vampiric_ring")
    relic_engine.get_relic("thorn_armor")

    info = relic_engine._load_relics.cache_info()
    assert info.misses == 1
    assert info.hits >= 1


def test_get_relic_returns_a_copy_and_none_for_unknown_id():
    relic = relic_engine.get_relic("vampiric_ring")
    relic["name"] = "Đã bị sửa"

    assert relic_engine.get_relic("vampiric_ring")["name"] == "Nhẫn Hút Máu"
    assert relic_engine.get_relic("khong_co") is None


def test_rolled_relics_are_copies_of_the_cached_data(monkeypatch):
    monkeypatch.setattr(
        relic_engine.random, "sample", lambda population, k: population[:k]
    )

    first = relic_engine.roll_boss_relics([])
    first[0]["name"] = "Đã bị sửa"
    first[0]["effect"]["value"] = 999

    second = relic_engine.roll_boss_relics([])
    assert second[0]["name"] != "Đã bị sửa"
    assert second[0]["effect"]["value"] != 999


def test_unknown_relic_ids_are_ignored():
    player = {"relics": ["khong_co"]}

    assert relic_engine.apply_armor_penetration(player, 10) == 10
    assert relic_engine.calculate_lifesteal(player, 20) == 0
    assert relic_engine.calculate_damage_reflect(player, 20) == 0
    assert relic_engine.get_effective_skill_mp_cost(player, 25) == 25
    assert relic_engine.get_extra_potions(player) == 0
    assert relic_engine.apply_turn_end_regeneration({**player, "hp": 1}) == []


def test_armor_penetration_reduces_defense_by_a_quarter():
    sword = {"relics": ["armor_breaking_sword"]}

    assert relic_engine.apply_armor_penetration(sword, 10) == 8
    assert relic_engine.apply_armor_penetration(sword, 0) == 0
    assert relic_engine.apply_armor_penetration({"relics": []}, 10) == 10


def test_lifesteal_and_reflect_give_at_least_one_when_damage_is_positive():
    ring = {"relics": ["vampiric_ring"]}
    armor = {"relics": ["thorn_armor"]}

    assert relic_engine.calculate_lifesteal(ring, 3) == 1
    assert relic_engine.calculate_lifesteal(ring, 0) == 0
    assert relic_engine.calculate_damage_reflect(armor, 3) == 1
    assert relic_engine.calculate_damage_reflect(armor, 0) == 0


def test_skill_cost_never_drops_below_zero():
    gem = {"relics": ["skill_mp_gem"]}

    assert relic_engine.get_effective_skill_mp_cost(gem, 25) == 20
    assert relic_engine.get_effective_skill_mp_cost(gem, 3) == 0


# ---------- Nhẫn Hút Máu ----------


def test_vampiric_ring_never_heals_above_max_hp(monkeypatch):
    monkeypatch.setattr(battle_engine.random, "uniform", _fixed_damage())
    state = _state(["vampiric_ring"], {"hp": 99})

    battle_engine._handle_attack_action(state)

    assert state["player"]["hp"] == 100
    log = state["logs"][0]
    assert "Nhẫn Hút Máu hồi 1 HP" in log["message"]
    assert {"type": "heal", "target": "player", "amount": 1} in log["effects"]


def test_vampiric_ring_does_not_log_when_hp_is_already_full(monkeypatch):
    monkeypatch.setattr(battle_engine.random, "uniform", _fixed_damage())
    state = _state(["vampiric_ring"])

    battle_engine._handle_attack_action(state)

    assert state["player"]["hp"] == 100
    assert "Nhẫn Hút Máu" not in state["logs"][0]["message"]


def test_vampiric_ring_also_heals_after_a_skill(monkeypatch):
    monkeypatch.setattr(battle_engine.random, "uniform", _fixed_damage())
    state = _state(["vampiric_ring"], {"hp": 50})

    battle_engine.handle_skill_action(state)

    # Kiếm sĩ Lv.1: ATK 20 x 1.8 = 36 sát thương -> hồi round(3.6) = 4 HP
    assert state["bot"]["hp"] == 64
    assert state["player"]["hp"] == 54
    assert "Nhẫn Hút Máu hồi 4 HP" in state["logs"][0]["message"]


def test_attack_without_relics_has_no_relic_side_effects(monkeypatch):
    monkeypatch.setattr(battle_engine.random, "uniform", _fixed_damage())
    state = _state([], {"hp": 50})

    battle_engine._handle_attack_action(state)

    assert state["player"]["hp"] == 50
    assert state["logs"][0]["message"] == "Stickman đánh thường, gây 20 sát thương."
    assert state["logs"][0]["effects"] == [
        {"type": "damage", "target": "bot", "amount": 20}
    ]


# ---------- Bùa Chí Mạng ----------


def test_critical_charm_does_not_crit_when_the_roll_is_too_high(monkeypatch):
    monkeypatch.setattr(battle_engine.random, "uniform", _fixed_damage())
    monkeypatch.setattr(battle_engine.random, "random", lambda: 0.99)
    state = _state(["critical_charm"])

    battle_engine._handle_attack_action(state)

    assert state["bot"]["hp"] == 80
    assert "chí mạng" not in state["logs"][0]["message"]


def test_critical_charm_crit_is_one_and_a_half_times_and_logged(monkeypatch):
    monkeypatch.setattr(battle_engine.random, "uniform", _fixed_damage())
    monkeypatch.setattr(battle_engine.random, "random", lambda: 0.0)
    state = _state(["critical_charm"])

    battle_engine._handle_attack_action(state)

    assert state["bot"]["hp"] == 70
    log = state["logs"][0]
    assert "Đòn đánh chí mạng!" in log["message"]
    assert {"type": "crit", "target": "bot", "amount": 30} in log["effects"]


def test_critical_charm_also_applies_to_skills(monkeypatch):
    monkeypatch.setattr(battle_engine.random, "uniform", _fixed_damage())
    monkeypatch.setattr(battle_engine.random, "random", lambda: 0.0)
    state = _state(["critical_charm"])

    battle_engine.handle_skill_action(state)

    # 36 sát thương kỹ năng x 1.5 = 54
    assert state["bot"]["hp"] == 46


def test_critical_charm_is_nullified_by_the_sloth_boss(monkeypatch):
    monkeypatch.setattr(battle_engine.random, "uniform", _fixed_damage())
    monkeypatch.setattr(battle_engine.random, "random", lambda: 0.0)
    state = _state(["critical_charm"], bot_extra={"sin_id": "sloth"})

    battle_engine._handle_attack_action(state)

    assert state["bot"]["hp"] == 80
    assert "vô hiệu hóa chí mạng" in state["logs"][0]["message"]


def test_attack_never_rolls_a_crit_without_the_charm(monkeypatch):
    monkeypatch.setattr(battle_engine.random, "uniform", _fixed_damage())

    def fail_if_called():
        raise AssertionError("không được tung chí mạng khi chưa có Bùa Chí Mạng")

    monkeypatch.setattr(battle_engine.random, "random", fail_if_called)
    state = _state([])

    battle_engine._handle_attack_action(state)

    assert state["bot"]["hp"] == 80


# ---------- Kiếm Phá Giáp ----------


def test_armor_breaking_sword_also_applies_to_skills(monkeypatch):
    monkeypatch.setattr(battle_engine.random, "uniform", _fixed_damage())
    with_sword = _state(["armor_breaking_sword"], bot_extra={"def_": 10})
    without_sword = _state([], bot_extra={"def_": 10})

    battle_engine.handle_skill_action(with_sword)
    battle_engine.handle_skill_action(without_sword)

    # DEF hiệu dụng là 8 khi có kiếm và 10 khi không có kiếm.
    assert with_sword["bot"]["hp"] == 100 - 30
    assert without_sword["bot"]["hp"] == 100 - 29


def test_armor_breaking_sword_changes_nothing_when_enemy_has_no_defense(monkeypatch):
    monkeypatch.setattr(battle_engine.random, "uniform", _fixed_damage())
    state = _state(["armor_breaking_sword"])

    battle_engine._handle_attack_action(state)

    assert state["bot"]["hp"] == 80


# ---------- Giáp Gai ----------


def test_thorn_armor_reflect_is_reported_in_the_bot_message(monkeypatch):
    _bot_attacks_for(monkeypatch, 20)
    player = _state(["thorn_armor"])["player"]
    bot = _plain_bot(100)

    result = battle_engine._execute_bot_turn(bot, player)

    assert result["reflect_damage"] == 3
    assert "Giáp Gai phản lại 3 sát thương" in result["message"]


def test_thorn_armor_does_nothing_when_the_bot_does_not_hit(monkeypatch):
    _bot_defends(monkeypatch)
    player = _state(["thorn_armor"])["player"]
    bot = _plain_bot(100)

    result = battle_engine._execute_bot_turn(bot, player)

    assert bot["hp"] == 100
    assert "reflect_damage" not in result


def test_thorn_armor_reflect_can_defeat_the_enemy_and_grants_the_reward(monkeypatch):
    monkeypatch.setattr(battle_engine.random, "uniform", _fixed_damage())
    _bot_attacks_for(monkeypatch, 40)
    battle = _battle_with(["thorn_armor"], {"atk": 5}, _plain_bot(10))

    result = process_player_action(battle["battle_id"], "attack")

    # Người chơi đánh 5 -> Máy còn 5 HP -> bị phản lại round(40 * 0.15) = 6 và gục
    assert result["bot"]["hp"] == 0
    assert result["status"] == "player_win"
    assert result["reward"] is not None
    assert result["reward"]["potential_points"] > 0
    assert any("chiến thắng" in line for line in result["logs"])
    assert BATTLE_SESSIONS[battle["battle_id"]]["status"] == "player_win"
    assert BATTLE_SESSIONS[battle["battle_id"]]["reward"] == result["reward"]


def test_player_loses_when_both_fighters_fall_in_the_same_turn(monkeypatch):
    monkeypatch.setattr(battle_engine.random, "uniform", _fixed_damage())
    _bot_attacks_for(monkeypatch, 40)
    battle = _battle_with(["thorn_armor"], {"atk": 5, "hp": 30}, _plain_bot(10))

    result = process_player_action(battle["battle_id"], "attack")

    assert result["player"]["hp"] == 0
    assert result["bot"]["hp"] == 0
    assert result["status"] == "bot_win"


# ---------- Ngọc Giảm MP Skill ----------


def test_skill_mp_gem_lets_the_skill_be_used_at_exactly_twenty_mp(monkeypatch):
    monkeypatch.setattr(battle_engine.random, "uniform", _fixed_damage())
    enough = _state(["skill_mp_gem"], {"mp": 20})
    too_low = _state(["skill_mp_gem"], {"mp": 19})

    battle_engine.handle_skill_action(enough)
    battle_engine.handle_skill_action(too_low)

    assert enough["error"] is None
    assert enough["player"]["mp"] == 0
    assert too_low["error"] == "NOT_ENOUGH_MP"
    assert too_low["player"]["mp"] == 19


def test_skill_mp_gem_cost_in_log_matches_the_mp_spent(monkeypatch):
    monkeypatch.setattr(battle_engine.random, "uniform", _fixed_damage())
    state = _state(["skill_mp_gem"])

    battle_engine.handle_skill_action(state)

    assert "tiêu hao 20 MP" in state["logs"][0]["message"]


def test_battle_response_shows_the_real_skill_cost_but_keeps_the_base_cost():
    battle = _battle_with(["skill_mp_gem"])
    base_cost = battle["player"]["skill_mp_cost"]

    response = battle_engine.build_battle_response(battle)

    assert response["player"]["skill_mp_cost"] == base_cost - 5
    assert battle["player"]["skill_mp_cost"] == base_cost


def test_action_endpoint_returns_the_reduced_cost_without_stacking(monkeypatch):
    _bot_defends(monkeypatch)
    battle = _battle_with(["skill_mp_gem"])
    base_cost = battle["player"]["skill_mp_cost"]

    for _ in range(2):
        response = client.post(
            "/api/battle/action",
            json={"battle_id": battle["battle_id"], "action": "defend"},
        )
        assert response.status_code == 200
        assert response.json()["player"]["skill_mp_cost"] == base_cost - 5

    assert BATTLE_SESSIONS[battle["battle_id"]]["player"]["skill_mp_cost"] == base_cost


def test_response_keeps_the_same_player_object_when_there_is_no_gem():
    battle = _battle_with([])

    response = battle_engine.build_battle_response(battle)

    assert response["player"] is battle["player"]


# ---------- Mặt Dây Hồi MP / Trái Tim Hồi Phục ----------


def test_regeneration_never_goes_above_the_maximum(monkeypatch):
    _bot_defends(monkeypatch)
    battle = _battle_with(
        ["mp_pendant", "recovering_heart"],
        # Đánh thường +5 MP (43 -> 48), rồi Mặt Dây +5 bị chặn ở trần: chỉ nhận 2 MP
        {"hp": 98, "max_hp": 100, "mp": 43, "max_mp": 50, "atk": 1},
        _plain_bot(1000),
    )

    result = process_player_action(battle["battle_id"], "attack")

    assert result["player"]["hp"] == 100
    assert result["player"]["mp"] == 50
    assert "Trái Tim Hồi Phục hồi 2 HP." in result["logs"]
    assert "Mặt Dây Hồi MP hồi 2 MP." in result["logs"]


def test_regeneration_can_run_together_with_both_relics(monkeypatch):
    _bot_defends(monkeypatch)
    battle = _battle_with(
        ["mp_pendant", "recovering_heart"],
        {"hp": 50, "max_hp": 100, "mp": 10, "max_mp": 50, "atk": 1},
        _plain_bot(1000),
    )

    result = process_player_action(battle["battle_id"], "attack")

    assert result["player"]["hp"] == 55
    # 10 + 5 (đánh thường) + 5 (Mặt Dây Hồi MP)
    assert result["player"]["mp"] == 20


def test_no_regeneration_for_a_player_who_was_defeated(monkeypatch):
    _bot_attacks_for(monkeypatch, 500)
    battle = _battle_with(
        ["recovering_heart"],
        {"hp": 30, "max_hp": 100, "atk": 1},
        _plain_bot(1000),
    )

    result = process_player_action(battle["battle_id"], "attack")

    assert result["status"] == "bot_win"
    assert result["player"]["hp"] == 0


def test_regeneration_helper_ignores_a_player_with_zero_hp():
    player = {
        "name": "Stickman",
        "hp": 0,
        "max_hp": 100,
        "mp": 0,
        "max_mp": 50,
        "relics": ["mp_pendant", "recovering_heart"],
    }

    assert relic_engine.apply_turn_end_regeneration(player) == []
    assert player["hp"] == 0
    assert player["mp"] == 0


def test_no_regeneration_when_the_enemy_is_already_defeated(monkeypatch):
    monkeypatch.setattr(battle_engine.random, "uniform", _fixed_damage())
    battle = _battle_with(
        ["recovering_heart"], {"hp": 50, "max_hp": 100}, _plain_bot(5)
    )

    result = process_player_action(battle["battle_id"], "attack")

    assert result["status"] == "player_win"
    assert result["player"]["hp"] == 50


# ---------- Bình Vĩnh Cửu và log nhận Cổ vật ----------


def _won_boss_battle(relics=()):
    battle = start_new_battle(StartBattleRequest())
    battle["stage"] = 3
    battle["status"] = "player_win"
    battle["player"]["relics"] = list(relics)
    battle["reward"] = {
        "is_boss": True,
        "potential_points": 0,
        "skill_points": 0,
        "relic_choices": [{"id": "eternal_potion"}, {"id": "vampiric_ring"}],
    }
    return battle


def test_next_stage_gives_only_one_potion_without_the_relic():
    battle = _won_boss_battle()
    battle["player"]["potions"] = 0

    upgrade_battle_and_advance(battle["battle_id"])

    assert battle["player"]["potions"] == 1


def test_choosing_eternal_potion_gives_the_extra_potion_right_away():
    battle = _won_boss_battle()

    result = upgrade_battle_and_advance(
        battle["battle_id"], selected_relic_id="eternal_potion"
    )

    assert result["player"]["potions"] == 2
    assert result["player"]["relics"] == ["eternal_potion"]


def test_upgrade_logs_the_relic_the_player_just_received():
    battle = _won_boss_battle()

    result = upgrade_battle_and_advance(
        battle["battle_id"], selected_relic_id="vampiric_ring"
    )

    assert any(
        "đã nhận Cổ vật Nhẫn Hút Máu" in line and "10% sát thương" in line
        for line in result["logs"]
    )


def test_upgrade_without_a_relic_has_no_relic_log():
    battle = _won_boss_battle()

    result = upgrade_battle_and_advance(battle["battle_id"])

    assert not any("Cổ vật" in line for line in result["logs"])

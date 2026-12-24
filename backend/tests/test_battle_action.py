import pytest

from models.battle_models import ActionResponse, StartBattleRequest
from services import battle_engine
from services.battle_engine import (
    PLAYER_ATTACK_MP_RECOVERY,
    BattleError,
    create_initial_fighter,
    handle_defend,
    process_player_action,
    start_new_battle,
)


@pytest.fixture(autouse=True)
def fixed_damage(monkeypatch):
    """Bỏ biến thiên ngẫu nhiên ±10% để sát thương cố định."""
    monkeypatch.setattr(battle_engine.random, "uniform", lambda a, b: 1.0)


@pytest.fixture
def force_bot_attack(monkeypatch):
    rolls = iter((0.9, 0.0))
    monkeypatch.setattr(battle_engine.random, "random", lambda: next(rolls))


@pytest.fixture
def battle():
    # Hai Warrior có ATK 18 và DEF 8 nên mỗi đòn thường gây 15 sát thương.
    state = start_new_battle(StartBattleRequest(character_type="warrior"))
    state["bot"] = create_initial_fighter("warrior", "Máy (Bot)")
    return state


def test_attack_reduces_both_hp_by_formula_and_returns_logs(battle, force_bot_attack):
    result = process_player_action(battle["battle_id"], "attack")

    assert result["bot"]["hp"] == 120 - 15
    assert result["player"]["hp"] == 120 - 15
    assert result["status"] == "ongoing"
    assert result["stage"] == 1
    assert result["player"]["skill_mp_cost"] == 25
    assert len(result["logs"]) == 2
    assert "Máy (Bot) đánh thường, gây 15 sát thương." == result["logs"][1]
    # Dữ liệu trả về phải khớp schema response của API
    ActionResponse(**result)


def test_attack_recovers_5_mp_emits_mp_event_and_logs_recovery(battle, force_bot_attack):
    battle["player"]["mp"] = 10

    result = process_player_action(battle["battle_id"], "attack")

    assert result["player"]["mp"] == 10 + PLAYER_ATTACK_MP_RECOVERY == 15
    assert {
        "phase": "player",
        "target": "player",
        "type": "mp",
        "amount": 5,
        "is_crit": False,
    } in result["events"]
    assert "Hồi 5 MP." in result["logs"][0]
    # Thanh MP trong pha người chơi phải đã gồm +5 MP (FE cập nhật đúng nhịp hud_phases)
    assert ActionResponse(**result).hud_phases["player"].player.mp == 15


def test_attack_mp_recovery_is_capped_at_max_mp(battle, force_bot_attack):
    battle["player"]["mp"] = battle["player"]["max_mp"] - 2

    result = process_player_action(battle["battle_id"], "attack")

    assert result["player"]["mp"] == result["player"]["max_mp"] == 50
    mp_events = [event for event in result["events"] if event["type"] == "mp"]
    assert [(event["target"], event["amount"]) for event in mp_events] == [("player", 2)]
    assert "Hồi 2 MP." in result["logs"][0]


def test_attack_at_full_mp_emits_no_mp_event_or_recovery_log(battle, force_bot_attack):
    assert battle["player"]["mp"] == battle["player"]["max_mp"]

    result = process_player_action(battle["battle_id"], "attack")

    assert result["player"]["mp"] == result["player"]["max_mp"]
    assert all(event["type"] != "mp" for event in result["events"])
    assert "MP" not in result["logs"][0]


def test_start_new_battle_saves_requested_difficulty():
    state = start_new_battle(
        StartBattleRequest(character_type="warrior", difficulty="easy")
    )

    assert state["difficulty"] == "easy"
    assert battle_engine.BATTLE_SESSIONS[state["battle_id"]]["difficulty"] == "easy"


def test_bot_attack_event_keeps_minimum_one_damage_when_defense_halves_a_weak_hit(battle, force_bot_attack):
    battle["bot"]["atk"] = 1

    response = ActionResponse(**process_player_action(battle["battle_id"], "defend"))

    assert response.player.hp == battle["player"]["max_hp"] - 1
    assert any(
        event.phase == "bot" and event.target == "player"
        and event.type == "damage" and event.amount == 1
        for event in response.events
    )


def test_bot_heal_uses_potion_restores_hp_and_logs_effect(battle, monkeypatch):
    battle["bot"]["hp"] = 40
    monkeypatch.setattr(battle_engine.random, "random", lambda: 0.0)

    result = process_player_action(battle["battle_id"], "attack")

    assert result["bot"]["hp"] == 40 - 15 + 36
    assert result["bot"]["potions"] == 0
    assert result["player"]["hp"] == 120
    assert "dùng bình máu, hồi 36 HP (0 bình còn lại)" in result["logs"][1]


def test_bot_skill_spends_mp_deals_damage_and_logs_effect(battle, monkeypatch):
    battle["bot"]["mp"] = battle["bot"]["skill_mp_cost"]
    monkeypatch.setattr(battle_engine.random, "random", lambda: 0.1)

    result = process_player_action(battle["battle_id"], "attack")

    assert result["bot"]["mp"] == 0
    assert result["player"]["hp"] == 120 - 27
    assert "dùng kỹ năng, gây 27 sát thương và tiêu hao 25 MP" in result["logs"][1]


def test_bot_defend_reduces_the_next_player_hit_and_logs_effect(battle, monkeypatch):
    rolls = iter((0.9, 0.95, 0.9, 0.0))
    monkeypatch.setattr(battle_engine.random, "random", lambda: next(rolls))

    first_turn = process_player_action(battle["battle_id"], "attack")

    assert first_turn["bot"]["is_defending"] is True
    assert first_turn["player"]["hp"] == 120
    assert "phòng thủ, giảm 50% sát thương từ đòn đánh kế tiếp" in first_turn["logs"][1]

    second_turn = process_player_action(battle["battle_id"], "attack")

    assert second_turn["bot"]["hp"] == 120 - 15 - 7
    assert second_turn["bot"]["is_defending"] is False
    assert (
        "gây 7 sát thương. Bot đã giảm 50% sát thương nhờ phòng thủ."
        in second_turn["logs"][0]
    )


def test_player_win_when_bot_defeated_and_bot_does_not_counterattack(battle):
    battle["bot"]["hp"] = 5

    result = process_player_action(battle["battle_id"], "attack")

    assert result["status"] == "player_win"
    assert result["bot"]["hp"] == 0  # không xuống dưới 0
    assert result["player"]["hp"] == 120  # Máy không đánh trả
    assert "đánh thường" in result["logs"][0]
    assert all("Máy (Bot) đánh thường" not in line for line in result["logs"])


def test_bot_win_when_player_defeated_and_hp_not_below_zero(battle, force_bot_attack):
    battle["player"]["hp"] = 5

    result = process_player_action(battle["battle_id"], "attack")

    assert result["status"] == "bot_win"
    assert result["player"]["hp"] == 0
    assert result["bot"]["hp"] == 120 - 15  # Người chơi vẫn đánh trước


def test_cannot_act_after_battle_finished(battle):
    battle["bot"]["hp"] = 1
    process_player_action(battle["battle_id"], "attack")

    with pytest.raises(BattleError) as exc:
        process_player_action(battle["battle_id"], "attack")

    assert exc.value.status_code == 400


def test_unknown_battle_id_returns_404():
    with pytest.raises(BattleError) as exc:
        process_player_action("khong-ton-tai", "attack")

    assert exc.value.status_code == 404


def test_unsupported_action_returns_400(battle):
    with pytest.raises(BattleError) as exc:
        process_player_action(battle["battle_id"], "invalid_action")

    assert exc.value.status_code == 400


def test_skill_action_uses_handler_deals_damage_and_triggers_bot_turn(
    battle, force_bot_attack
):
    result = process_player_action(battle["battle_id"], "skill")

    # Kỹ năng Warrior gây round(32 * 40 / 48) = 27 sát thương và tốn 25 MP.
    assert result["player"]["mp"] == 50 - 25
    assert result["bot"]["hp"] == 120 - 27
    assert result["player"]["hp"] == 120 - 15
    assert result["status"] == "ongoing"
    assert result["turn"] == "player"
    assert len(result["logs"]) == 2
    assert "kỹ năng" in result["logs"][0]
    ActionResponse(**result)


def test_skill_action_wins_immediately_without_bot_counterattack(battle):
    battle["bot"]["hp"] = 20

    result = process_player_action(battle["battle_id"], "skill")

    assert result["status"] == "player_win"
    assert result["bot"]["hp"] == 0
    assert result["player"]["hp"] == 120
    assert result["player"]["mp"] == 25
    assert len(result["logs"]) == 2
    assert "chiến thắng" in result["logs"][1]


def test_skill_action_not_enough_mp_raises_battle_error_without_bot_turn(battle):
    battle["player"]["mp"] = 10

    with pytest.raises(BattleError) as exc:
        process_player_action(battle["battle_id"], "skill")

    assert exc.value.status_code == 400
    assert battle["player"]["mp"] == 10
    assert battle["bot"]["hp"] == 120


def test_heal_action_uses_handler_caps_max_hp_and_triggers_bot_turn(
    battle, force_bot_attack
):
    battle["player"]["hp"] = 105

    result = process_player_action(battle["battle_id"], "heal")

    # Hồi từ 105 lên 120 HP, sau đó nhận đòn đánh thường 15 sát thương.
    assert result["player"]["potions"] == 0
    assert result["player"]["hp"] == 120 - 15
    assert result["status"] == "ongoing"
    assert len(result["logs"]) == 2
    assert "hồi phục 15 HP" in result["logs"][0]
    ActionResponse(**result)


def test_heal_action_out_of_potions_raises_battle_error_without_bot_turn(battle):
    battle["player"]["hp"] = 60
    battle["player"]["potions"] = 0

    with pytest.raises(BattleError) as exc:
        process_player_action(battle["battle_id"], "heal")

    assert exc.value.status_code == 400
    assert battle["player"]["hp"] == 60
    assert battle["player"]["potions"] == 0


def test_heal_action_full_hp_raises_battle_error_without_bot_turn(battle):
    with pytest.raises(BattleError) as exc:
        process_player_action(battle["battle_id"], "heal")

    assert exc.value.status_code == 400
    assert battle["player"]["potions"] == 1


def test_defend_action_clears_is_defending_after_bot_turn(battle, force_bot_attack):
    battle["player"]["mp"] = 10

    result = process_player_action(battle["battle_id"], "defend")

    assert result["player"]["mp"] == 30
    assert result["player"]["hp"] == 120 - 7
    assert result["player"]["is_defending"] is False
    assert "phòng thủ" in result["logs"][0]
    phases = ActionResponse(**result).hud_phases
    assert phases["player"].player.mp == 30
    assert phases["player"].player.hp == 120
    assert any(effect.id == "defend" for effect in phases["player"].player.status_effects)
    assert phases["bot"].player.hp == 120 - 7
    assert all(effect.id != "defend" for effect in phases["bot"].player.status_effects)


def test_handle_defend_recovers_mana_and_halves_counterattack_damage(
    battle, force_bot_attack
):
    player = battle["player"]
    player["mp"] = 10

    logs = handle_defend(player, battle["bot"])

    assert player["mp"] == 30
    assert player["hp"] == 120 - 7
    assert battle["bot"]["hp"] == 120
    assert len(logs) == 2


def test_handle_defend_does_not_exceed_max_mana(battle):
    player = battle["player"]
    player["mp"] = 45

    handle_defend(player, battle["bot"])

    assert player["mp"] == player["max_mp"] == 50


def test_defend_action_uses_handler_and_sets_bot_win_if_player_is_defeated(
    battle, force_bot_attack
):
    battle["player"]["mp"] = 10
    battle["player"]["hp"] = 5

    result = process_player_action(battle["battle_id"], "defend")

    assert result["player"]["mp"] == 30
    assert result["player"]["hp"] == 0
    assert result["bot"]["hp"] == 120
    assert result["status"] == "bot_win"

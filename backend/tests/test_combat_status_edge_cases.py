import pytest

from models.battle_models import StartBattleRequest
from services import battle_engine, bot_logic
from services.battle_engine import BattleError, apply_burn_effect, process_player_action

WRATH_STAGE = 6
GREED_STAGE = 9
LUST_STAGE = 18


@pytest.fixture(autouse=True)
def bot_only_defends(monkeypatch):
    """Máy luôn phòng thủ: không gây sát thương, không đổi trạng thái của người chơi."""

    def fake_bot_take_turn(bot, player, damage_multiplier=1.0, turn_count=None):
        return {"action": "defend", "damage": 0, "message": "Máy phòng thủ."}

    monkeypatch.setattr(bot_logic, "bot_take_turn", fake_bot_take_turn)


def _new_battle(stage: int | None = None, bot_hp: int = 10000) -> dict:
    battle = battle_engine.start_new_battle(
        StartBattleRequest(player_name="Hero", character_type="warrior")
    )
    if stage is not None:
        battle["bot"] = battle_engine.create_enemy_for_stage(stage)
    battle["bot"]["hp"] = bot_hp
    battle["bot"]["max_hp"] = max(bot_hp, battle["bot"].get("max_hp", bot_hp))
    return battle


def _with_debuffs(battle: dict, mark: int = 2, slow: int = 2) -> dict:
    battle["player"]["betrayal_mark_turns"] = mark
    battle["player"]["sloth_slow_turns"] = slow
    return battle


def _debuff_turns(result: dict) -> tuple[int, int]:
    player = result["player"]
    return player.get("betrayal_mark_turns", 0), player.get("sloth_slow_turns", 0)


# --- Debuff của Boss tính theo lượt hành động của người chơi ---


def test_defend_turn_uses_up_one_turn_of_each_debuff():
    battle = _with_debuffs(_new_battle())

    result = process_player_action(battle["battle_id"], "defend")

    assert _debuff_turns(result) == (1, 1)


def test_heal_turn_uses_up_one_turn_of_each_debuff():
    battle = _with_debuffs(_new_battle())
    battle["player"]["hp"] = battle["player"]["max_hp"] - 30

    result = process_player_action(battle["battle_id"], "heal")

    assert _debuff_turns(result) == (1, 1)


def test_attack_turn_uses_up_exactly_one_turn_not_two():
    battle = _with_debuffs(_new_battle())

    result = process_player_action(battle["battle_id"], "attack")

    assert _debuff_turns(result) == (1, 1)


def test_skill_turn_uses_up_exactly_one_turn_not_two():
    battle = _with_debuffs(_new_battle())

    result = process_player_action(battle["battle_id"], "skill")

    assert _debuff_turns(result) == (1, 1)


def test_status_effect_list_shows_the_remaining_turns_after_a_defend_turn():
    battle = _with_debuffs(_new_battle())

    result = process_player_action(battle["battle_id"], "defend")

    remaining = {
        effect["id"]: effect["remaining_turns"]
        for effect in result["player"]["status_effects"]
    }
    assert remaining["betrayal_mark"] == 1
    assert remaining["weaken"] == 1


def test_betrayal_mark_runs_out_after_two_turns_whatever_the_actions():
    battle = _with_debuffs(_new_battle(), mark=2, slow=0)
    player = battle["player"]

    first = process_player_action(battle["battle_id"], "defend")
    hp_after_defend = first["player"]["hp"]
    assert first["player"]["betrayal_mark_turns"] == 1

    second = process_player_action(battle["battle_id"], "attack")
    assert second["player"]["betrayal_mark_turns"] == 0
    assert second["player"]["hp"] < hp_after_defend  # lượt cuối của Ấn Ký vẫn gây dội ngược

    hp_before_third = player["hp"]
    third = process_player_action(battle["battle_id"], "attack")
    assert third["player"]["hp"] == hp_before_third  # hết Ấn Ký: không còn dội ngược


def test_rejected_action_does_not_use_up_debuff_turns():
    battle = _with_debuffs(_new_battle())
    battle["player"]["mp"] = 0

    with pytest.raises(BattleError):
        process_player_action(battle["battle_id"], "skill")

    assert battle["player"]["betrayal_mark_turns"] == 2
    assert battle["player"]["sloth_slow_turns"] == 2


def test_turns_without_debuffs_never_go_negative():
    battle = _new_battle()

    result = process_player_action(battle["battle_id"], "defend")

    assert _debuff_turns(result) == (0, 0)


def test_idle_debuff_tick_only_touches_debuffs_the_action_left_alone():
    player = {
        "name": "Hero",
        "betrayal_mark_turns": 2,  # hành động không đụng tới -> trừ 1
        "sloth_slow_turns": 1,  # đã bị trừ trong lúc hành động (từ 2 xuống 1) -> giữ nguyên
    }
    turns_before = {"betrayal_mark_turns": 2, "sloth_slow_turns": 2}

    battle_engine._tick_idle_player_debuffs(player, turns_before)

    assert player["betrayal_mark_turns"] == 1
    assert player["sloth_slow_turns"] == 1
    remaining = {effect["id"]: effect["remaining_turns"] for effect in player["status_effects"]}
    assert remaining["betrayal_mark"] == 1
    assert remaining["weaken"] == 1


def test_idle_debuff_tick_does_not_bring_back_a_debuff_that_was_cleared():
    player = {"name": "Hero", "betrayal_mark_turns": 0, "sloth_slow_turns": 0}
    turns_before = {"betrayal_mark_turns": 2, "sloth_slow_turns": 1}

    battle_engine._tick_idle_player_debuffs(player, turns_before)

    assert player["betrayal_mark_turns"] == 0
    assert player["sloth_slow_turns"] == 0


# --- Đồng quy vu tận do dội ngược: Máy thắng ---


def _lust_battle_where_recoil_kills_both(monkeypatch) -> dict:
    monkeypatch.setattr(battle_engine, "calculate_damage", lambda *_: 40)
    battle = _new_battle(LUST_STAGE, bot_hp=5)
    battle["player"]["hp"] = 15
    battle["player"]["betrayal_mark_turns"] = 2
    return battle


def test_both_fall_to_betrayal_recoil_on_attack_is_a_bot_win(monkeypatch):
    battle = _lust_battle_where_recoil_kills_both(monkeypatch)

    result = process_player_action(battle["battle_id"], "attack")

    assert result["player"]["hp"] == 0
    assert result["bot"]["hp"] == 0
    assert result["status"] == "bot_win"
    assert result.get("reward") is None
    assert "reward" not in battle_engine.BATTLE_SESSIONS[battle["battle_id"]] or (
        battle_engine.BATTLE_SESSIONS[battle["battle_id"]]["reward"] is None
    )
    assert result["logs"][-1] == (
        f'{result["player"]["name"]} đã bị hạ gục. {result["bot"]["name"]} chiến thắng!'
    )


def test_both_fall_to_betrayal_recoil_on_skill_is_a_bot_win(monkeypatch):
    battle = _lust_battle_where_recoil_kills_both(monkeypatch)

    result = process_player_action(battle["battle_id"], "skill")

    assert result["player"]["hp"] == 0
    assert result["bot"]["hp"] == 0
    assert result["status"] == "bot_win"
    assert result.get("reward") is None


def test_player_still_wins_when_the_recoil_does_not_kill_the_player(monkeypatch):
    battle = _lust_battle_where_recoil_kills_both(monkeypatch)
    battle["player"]["hp"] = 100

    result = process_player_action(battle["battle_id"], "attack")

    assert result["player"]["hp"] == 80
    assert result["bot"]["hp"] == 0
    assert result["status"] == "player_win"
    assert result["reward"] is not None


def test_player_who_survives_the_recoil_with_a_few_hp_still_wins(monkeypatch):
    battle = _lust_battle_where_recoil_kills_both(monkeypatch)
    battle["player"]["hp"] = 23  # dội ngược 20 -> còn 3 HP

    result = process_player_action(battle["battle_id"], "attack")

    assert result["player"]["hp"] == 3
    assert result["status"] == "player_win"
    assert not any("phòng thủ" in line for line in result["logs"])  # Máy đã gục: không có lượt Máy


# --- Thiêu đốt đi qua khiên Tham Lam và tích Nộ Phẫn Nộ ---


def _burning(stage: int, damage: int = 8, turns: int = 2) -> dict:
    bot = battle_engine.create_enemy_for_stage(stage)
    bot["burn_damage"] = damage
    bot["burn_turns"] = turns
    return bot


def test_burn_is_absorbed_by_the_greed_shield_first():
    boss = _burning(GREED_STAGE, damage=8)
    boss["shield"] = 20
    hp_before = boss["hp"]

    result = apply_burn_effect(boss)

    assert boss["hp"] == hp_before
    assert boss["shield"] == 12
    assert result["damage"] == 0
    assert result["shield_absorbed"] == 8
    assert "Khiên của Boss đã chặn 8 sát thương" in result["message"]


def test_burn_only_hurts_hp_for_what_the_shield_cannot_absorb():
    boss = _burning(GREED_STAGE, damage=8)
    boss["shield"] = 5
    hp_before = boss["hp"]

    result = apply_burn_effect(boss)

    assert boss["shield"] == 0
    assert boss["hp"] == hp_before - 3
    assert result["damage"] == 3
    assert result["shield_absorbed"] == 5
    assert "mất 3 HP" in result["message"]


def test_burn_builds_wrath_rage():
    boss = _burning(WRATH_STAGE, damage=8)
    boss["rage"] = 0
    hp_before = boss["hp"]

    result = apply_burn_effect(boss)

    assert boss["rage"] == 8
    assert boss["hp"] == hp_before - 8
    assert result["damage"] == 8


def test_burn_rage_comes_from_the_hp_lost_not_from_what_the_shield_blocked():
    boss = _burning(WRATH_STAGE, damage=8)
    boss["rage"] = 0
    boss["shield"] = 5

    apply_burn_effect(boss)

    assert boss["rage"] == 3


def test_burn_on_a_normal_enemy_is_unchanged():
    enemy = battle_engine.create_enemy_for_stage(1)
    enemy["burn_damage"] = 8
    enemy["burn_turns"] = 2
    hp_before = enemy["hp"]

    result = apply_burn_effect(enemy)

    assert enemy["hp"] == hp_before - 8
    assert enemy["burn_turns"] == 1
    assert result["damage"] == 8
    assert result["shield_absorbed"] == 0
    assert result["message"] == f'{enemy["name"]} bị thiêu đốt, mất 8 HP.'


def test_burn_on_the_player_is_unchanged():
    player = _new_battle()["player"]
    player["burn_damage"] = 6
    player["burn_turns"] = 1
    hp_before = player["hp"]

    result = apply_burn_effect(player)

    assert player["hp"] == hp_before - 6
    assert player["burn_turns"] == 0
    assert result["damage"] == 6
    assert result["shield_absorbed"] == 0


def test_burn_tick_in_a_real_turn_is_blocked_by_the_greed_shield():
    battle = _new_battle(GREED_STAGE, bot_hp=400)
    bot = battle["bot"]
    bot["shield"] = 25
    bot["burn_damage"] = 10
    bot["burn_turns"] = 2

    result = process_player_action(battle["battle_id"], "defend")

    assert result["bot"]["hp"] == 400
    assert any("Khiên của Boss đã chặn 10 sát thương" in line for line in result["logs"])
    assert {
        "phase": "end_turn",
        "target": "bot",
        "type": "shield",
        "amount": -10,
        "is_crit": False,
    } in result["events"]
    assert not any(event["type"] == "burn" for event in result["events"])


def test_burn_tick_in_a_real_turn_builds_wrath_rage():
    battle = _new_battle(WRATH_STAGE, bot_hp=400)
    bot = battle["bot"]
    bot["rage"] = 0
    bot["burn_damage"] = 10
    bot["burn_turns"] = 2

    result = process_player_action(battle["battle_id"], "defend")

    assert result["bot"]["hp"] == 390
    assert battle["bot"]["rage"] == 10
    assert any(
        event["type"] == "burn" and event["amount"] == 10 for event in result["events"]
    )

from services import battle_engine
from services.battle_engine import normalize_status_effects
from models.battle_models import Fighter


def test_normalize_status_effects_supports_all_four_standard_effects():
    fighter = {
        "burn_turns": 2,
        "is_defending": True,
        "sloth_slow_turns": 3,
        "rage": 100,
    }

    effects = normalize_status_effects(fighter)
    by_id = {effect["id"]: effect for effect in effects}

    assert by_id["burn"] == {
        "id": "burn",
        "label": "Thiêu đốt",
        "kind": "debuff",
        "remaining_turns": 2,
    }
    assert by_id["defend"] == {
        "id": "defend",
        "label": "Phòng thủ",
        "kind": "buff",
        "remaining_turns": 1,
    }
    assert by_id["weaken"] == {
        "id": "weaken",
        "label": "Suy yếu",
        "kind": "debuff",
        "remaining_turns": 3,
    }
    assert by_id["rage"] == {
        "id": "rage",
        "label": "Cuồng nộ",
        "kind": "buff",
        "remaining_turns": 0,
        "value": 100,
        "max_value": 100,
    }


def test_normalize_status_effects_includes_boss_runtime_badges():
    fighter = {
        "shield": 24,
        "betrayal_mark_turns": 2,
        "envy_mirror_turns": 3,
        "rage": 35,
        "max_rage": 80,
    }

    effects = {effect["id"]: effect for effect in normalize_status_effects(fighter)}

    assert effects["shield"]["value"] == 24
    assert effects["betrayal_mark"]["remaining_turns"] == 2
    assert effects["envy_mirror"]["remaining_turns"] == 3
    assert effects["rage"]["value"] == 35
    assert effects["rage"]["max_value"] == 80


def test_fighter_schema_preserves_boss_runtime_status_fields():
    fighter = Fighter(
        name="Boss",
        hp=100,
        max_hp=100,
        atk=10,
        def_=5,
        mp=20,
        max_mp=20,
        shield=24,
        betrayal_mark_turns=2,
        envy_mirror_turns=3,
    )

    assert fighter.model_dump()["shield"] == 24
    assert fighter.model_dump()["betrayal_mark_turns"] == 2
    assert fighter.model_dump()["envy_mirror_turns"] == 3


def test_defend_effect_is_added_then_removed_for_player(monkeypatch):
    battle = battle_engine.start_new_battle(
        battle_engine.StartBattleRequest(player_name="An", character_type="warrior")
    )
    monkeypatch.setattr(
        battle_engine,
        "_execute_bot_turn",
        lambda bot, player, damage_multiplier=1.0: {
            "action": "attack",
            "damage": 0,
            "message": "Bot đánh.",
        },
    )

    defended = battle_engine.process_player_action(battle["battle_id"], "defend")
    assert defended["player"]["status_effects"] == []

    battle["player"]["is_defending"] = True
    battle_engine.sync_battle_status_effects(battle)
    assert battle["player"]["status_effects"][0]["id"] == "defend"


def test_burn_and_weakening_effects_keep_remaining_turns_in_sync():
    fighter = {"burn_turns": 1, "burn_damage": 8, "hp": 100, "name": "Hero"}
    battle_engine.apply_burn_effect(fighter)

    assert fighter["burn_turns"] == 0
    assert fighter["burn_damage"] == 0
    assert fighter["status_effects"] == []

    fighter["sloth_slow_turns"] = 2
    normalize_status_effects(fighter)
    assert fighter["status_effects"][0]["id"] == "weaken"
    assert fighter["status_effects"][0]["remaining_turns"] == 2

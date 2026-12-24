from services import battle_engine
from services.battle_engine import handle_skill_action


def test_skill_action_success():
    mock_battle_state = {
        "battle_id": "test-uuid-456",
        "status": "ongoing",
        "turn": 1,
        "player": {
            "name": "Stickman",
            "hp": 100,
            "max_hp": 100,
            "mp": 50,
            "max_mp": 50,
        },
        "bot": {
            "name": "Máy",
            "hp": 100,
            "max_hp": 100,
        },
        "logs": [],
    }

    updated_state = handle_skill_action(mock_battle_state, "fireball")

    assert updated_state["player"]["mp"] == 25
    assert updated_state["bot"]["hp"] == 65
    assert updated_state["error"] is None
def test_skill_action_uses_fighter_stats_and_respects_bot_defend(monkeypatch):
    monkeypatch.setattr(battle_engine.random, "uniform", lambda a, b: 1.0)
    mock_battle_state = {
        "battle_id": "test-uuid-456",
        "status": "ongoing",
        "turn": 2,
        "player": {
            "name": "Stickman",
            "hp": 120,
            "max_hp": 120,
            "atk": 18,
            "mp": 50,
            "max_mp": 50,
            "skill_mp_cost": 25,
            "skill_level": 1,
        },
        "bot": {
            "name": "Máy",
            "hp": 100,
            "max_hp": 100,
            "def_": 8,
            "is_defending": True,
        },
        "logs": [],
    }

    # round(32 * 40 / 48) = 27 sát thương, còn 13 sau khi bot phòng thủ.
    updated_state = handle_skill_action(mock_battle_state)

    assert updated_state["player"]["mp"] == 25
    assert updated_state["bot"]["hp"] == 100 - 13
    assert updated_state["bot"]["is_defending"] is False
    assert updated_state["error"] is None
    assert updated_state["logs"][0]["effects"] == [
        {"type": "damage", "target": "bot", "amount": 13},
        {"type": "mana_cost", "target": "player", "amount": 25},
    ]


def test_skill_action_not_enough_mp():
    mock_battle_state = {
        "battle_id": "test-uuid-456",
        "status": "ongoing",
        "turn": 1,
        "player": {
            "name": "Stickman",
            "hp": 100,
            "max_hp": 100,
            "mp": 10,
            "max_mp": 50,
        },
        "bot": {
            "name": "Máy",
            "hp": 100,
            "max_hp": 100,
        },
        "logs": [],
    }

    updated_state = handle_skill_action(mock_battle_state, "fireball")

    assert updated_state["error"] == "NOT_ENOUGH_MP"
    assert updated_state["player"]["mp"] == 10
    assert updated_state["bot"]["hp"] == 100
    assert updated_state["logs"] == []


def test_warrior_full_hp_skill_does_not_emit_zero_heal(monkeypatch):
    monkeypatch.setattr(battle_engine.random, "uniform", lambda a, b: 1.0)
    state = {
        "turn": 1,
        "player": {
            "name": "Kiếm Sĩ",
            "character_type": "warrior",
            "hp": 120,
            "max_hp": 120,
            "atk": 20,
            "mp": 50,
            "max_mp": 50,
            "skill_mp_cost": 25,
            "skill_level": 2,
        },
        "bot": {"name": "Quái", "hp": 100, "max_hp": 100, "def_": 5},
        "logs": [],
        "events": [],
    }

    battle_engine.handle_skill_action(state)

    assert not any(
        event["type"] == "heal" and event["amount"] == 0
        for event in state["events"]
    )


def test_warrior_skill_level_scaling_and_heal_cap(monkeypatch):
    monkeypatch.setattr(battle_engine.random, "uniform", lambda a, b: 1.0)

    # Lv.2: (180 + 25*1)% = 205% ATK; hồi min(25%, 5%*2) = 10% Max HP = 12 HP
    state_lv2 = {
        "turn": 1,
        "player": {
            "name": "Kiếm Sĩ",
            "character_type": "warrior",
            "hp": 80,
            "max_hp": 120,
            "atk": 20,
            "mp": 50,
            "max_mp": 50,
            "skill_mp_cost": 25,
            "skill_level": 2,
        },
        "bot": {"name": "Quái", "hp": 100, "max_hp": 100, "def_": 5},
        "logs": [],
    }
    # int(20 * 2.05) = 41, gây round(41 * 40 / 45) = 36 sát thương.
    battle_engine.handle_skill_action(state_lv2)
    assert state_lv2["bot"]["hp"] == 100 - 36
    assert state_lv2["player"]["hp"] == 80 + 12

    # Lv.6: hồi tối đa 25% Max HP (không vượt cap 25%) = 30 HP
    state_lv6 = {
        "turn": 1,
        "player": {
            "name": "Kiếm Sĩ",
            "character_type": "warrior",
            "hp": 50,
            "max_hp": 120,
            "atk": 20,
            "mp": 50,
            "max_mp": 50,
            "skill_mp_cost": 25,
            "skill_level": 6,
        },
        "bot": {"name": "Quái", "hp": 200, "max_hp": 200, "def_": 5},
        "logs": [],
    }
    # Lv.6 dùng 305% ATK, gây round(61 * 40 / 45) = 54 sát thương.
    battle_engine.handle_skill_action(state_lv6)
    assert state_lv6["bot"]["hp"] == 200 - 54
    assert state_lv6["player"]["hp"] == 50 + 30


def test_archer_skill_ignores_def_and_crits_from_level_2(monkeypatch):
    monkeypatch.setattr(battle_engine.random, "uniform", lambda a, b: 1.0)

    # Lv.1: 150% ATK, bỏ qua 100% DEF (def_ = 50 nhưng vẫn không bị trừ), không chí mạng
    monkeypatch.setattr(battle_engine.random, "random", lambda: 0.0)
    state_lv1 = {
        "turn": 1,
        "player": {
            "name": "Cung Thủ",
            "character_type": "archer",
            "hp": 100,
            "max_hp": 100,
            "atk": 20,
            "mp": 60,
            "max_mp": 60,
            "skill_mp_cost": 25,
            "skill_level": 1,
        },
        "bot": {"name": "Quái", "hp": 100, "max_hp": 100, "def_": 50},
        "logs": [],
    }
    # int(20 * 1.50) = 30 -> bỏ qua DEF -> 30 damage
    battle_engine.handle_skill_action(state_lv1)
    assert state_lv1["bot"]["hp"] == 70

    # Lv.2: 175% ATK, bỏ qua 100% DEF, crit 20% (roll 0.1 < 0.2 => chí mạng x1.5)
    monkeypatch.setattr(battle_engine.random, "random", lambda: 0.1)
    state_lv2 = {
        "turn": 1,
        "player": {
            "name": "Cung Thủ",
            "character_type": "archer",
            "hp": 100,
            "max_hp": 100,
            "atk": 20,
            "mp": 60,
            "max_mp": 60,
            "skill_mp_cost": 25,
            "skill_level": 2,
        },
        "bot": {"name": "Quái", "hp": 100, "max_hp": 100, "def_": 50},
        "logs": [],
    }
    # int(20 * 1.75) = 35 -> crit round(35 * 1.5) = 52
    battle_engine.handle_skill_action(state_lv2)
    assert state_lv2["bot"]["hp"] == 100 - round(35 * battle_engine.ARCHER_CRIT_DAMAGE_MULTIPLIER)
    assert any(e["type"] == "crit" for e in state_lv2["logs"][0]["effects"])


def test_mage_skill_level_scaling_and_two_turn_burn(monkeypatch):
    monkeypatch.setattr(battle_engine.random, "uniform", lambda a, b: 1.0)
    rolls = iter((0.9, 0.0, 0.9, 0.0))
    monkeypatch.setattr(battle_engine.random, "random", lambda: next(rolls))

    battle = battle_engine.start_new_battle(
        battle_engine.StartBattleRequest(player_name="Pháp Sư", character_type="mage")
    )
    battle["player"]["skill_level"] = 2
    battle["bot"]["hp"] = 200
    battle["bot"]["max_hp"] = 200
    battle["bot"]["def_"] = 5
    battle["bot"]["atk"] = 1
    battle["bot"]["ai_profile"] = None
    battle["bot"]["passive"] = None

    # Cầu Lửa Lv.2 dùng 215% ATK, gây round(53 * 40 / 45) = 47 sát thương.
    # + Thiêu đốt 10 * 2 = 20 HP ở lượt 1 (còn 1 lượt thiêu đốt)
    turn1 = battle_engine.process_player_action(battle["battle_id"], "skill")
    assert turn1["bot"]["hp"] == 200 - 47 - 20
    assert turn1["bot"]["burn_turns"] == 1
    after_hit = turn1["hud_phases"]["player"]["bot"]
    after_burn = turn1["hud_phases"]["before_bot"]["bot"]
    assert after_hit["hp"] == 200 - 47
    assert after_burn["hp"] == 200 - 47 - 20
    assert any(
        effect["id"] == "burn" and effect["remaining_turns"] == 2
        for effect in after_hit["status_effects"]
    )
    assert any("thiêu đốt" in line.lower() for line in turn1["logs"])
    assert not any(
        event["phase"] == "player"
        and event["target"] == "bot"
        and event["type"] == "burn"
        for event in turn1["events"]
    )
    assert any(
        event["phase"] == "end_turn"
        and event["target"] == "bot"
        and event["type"] == "burn"
        and event["amount"] == 20
        for event in turn1["events"]
    )

    # Lượt 2 gây round(25 * 40 / 45) = 22 sát thương và 20 sát thương thiêu đốt cuối.
    turn2 = battle_engine.process_player_action(battle["battle_id"], "attack")
    assert turn2["bot"]["hp"] == (200 - 47 - 20) - 22 - 20
    assert turn2["bot"]["burn_turns"] == 0
    assert turn2["bot"]["burn_damage"] == 0

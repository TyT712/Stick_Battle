import pytest

from models.battle_models import StartBattleRequest
from services import battle_engine, bot_logic
from services.boss_sins import SLOTH_SLOW_DURATION, does_skill_pierce_defense


GREED_STAGE = 9
SLOTH_STAGE = 21
BOSS_STAGES_WITHOUT_SLOTH = [3, 6, 9, 12, 15, 18]


@pytest.fixture(autouse=True)
def clear_sessions():
    battle_engine.BATTLE_SESSIONS.clear()
    yield
    battle_engine.BATTLE_SESSIONS.clear()


def _start_boss_battle(stage: int, potions: int = 0) -> dict:
    """Tạo trận mới rồi đặt Boss của màn `stage` làm đối thủ, người chơi đủ HP để không bị hạ gục."""
    battle = battle_engine.start_new_battle(
        StartBattleRequest(player_name="Hero", character_type="warrior")
    )
    battle["bot"] = battle_engine.create_enemy_for_stage(stage)
    battle["bot"]["hp"] = battle["bot"]["max_hp"] = 100000
    battle["bot"]["mp"] = 999
    battle["player"]["hp"] = battle["player"]["max_hp"] = 1000
    battle["player"]["potions"] = potions
    return battle


def _force_bot_action(monkeypatch, action: str) -> list[dict]:
    """Ép Máy luôn chọn `action` và ghi lại trạng thái người chơi mà Máy nhìn thấy lúc ra đòn."""
    seen: list[dict] = []

    def fake_bot_take_turn(bot, player, damage_multiplier=1.0, turn_count=None):
        seen.append(
            {
                "is_defending": player.get("is_defending", False),
                "damage_multiplier": damage_multiplier,
            }
        )
        return {"action": action, "damage": 0, "message": "Máy hành động."}

    monkeypatch.setattr(bot_logic, "bot_take_turn", fake_bot_take_turn)
    return seen


def _player_hp_lost_to_skill(monkeypatch, stage: int, player_action: str) -> int:
    """Cho Boss của màn `stage` tung skill (sát thương gốc cố định 100) và trả về HP người chơi bị mất."""
    monkeypatch.setattr(battle_engine, "calculate_damage", lambda *_: 100)
    _force_bot_action(monkeypatch, "skill")

    battle = _start_boss_battle(stage)
    hp_before = battle["player"]["hp"]
    result = battle_engine.process_player_action(battle["battle_id"], player_action)
    return hp_before - result["player"]["hp"]


# --- Cờ phòng thủ phải còn nguyên trong lúc Máy hành động ---


def test_boss_sees_player_defending_flag_during_its_turn(monkeypatch):
    seen = _force_bot_action(monkeypatch, "none")
    battle = _start_boss_battle(GREED_STAGE)

    battle_engine.process_player_action(battle["battle_id"], "defend")

    assert seen == [{"is_defending": True, "damage_multiplier": 0.5}]


def test_defending_flag_is_cleared_after_the_bot_turn(monkeypatch):
    _force_bot_action(monkeypatch, "none")
    battle = _start_boss_battle(GREED_STAGE)

    result = battle_engine.process_player_action(battle["battle_id"], "defend")

    assert result["player"]["is_defending"] is False
    assert battle["player"]["is_defending"] is False
    status_ids = [effect["id"] for effect in result["player"]["status_effects"]]
    assert "defend" not in status_ids


def test_normal_enemy_still_gets_half_damage_multiplier_when_player_defends(monkeypatch):
    seen = _force_bot_action(monkeypatch, "none")
    battle = battle_engine.start_new_battle(
        StartBattleRequest(player_name="Hero", character_type="warrior")
    )

    battle_engine.process_player_action(battle["battle_id"], "defend")
    battle_engine.process_player_action(battle["battle_id"], "attack")

    assert [entry["damage_multiplier"] for entry in seen] == [0.5, 1.0]
    assert [entry["is_defending"] for entry in seen] == [True, False]


# --- Tham Lam (greed): nội tại khiên khi người chơi đang phòng thủ ---


def test_greed_gains_shield_when_player_defends_even_without_potions(monkeypatch):
    _force_bot_action(monkeypatch, "none")
    battle = _start_boss_battle(GREED_STAGE, potions=0)
    assert battle["bot"]["shield"] == 0

    result = battle_engine.process_player_action(battle["battle_id"], "defend")

    assert result["bot"]["shield"] == 15
    assert any("Tham Lam tích trữ +15 khiên" in line for line in result["logs"])


def test_greed_gains_no_shield_without_potions_and_without_defending(monkeypatch):
    _force_bot_action(monkeypatch, "none")
    battle = _start_boss_battle(GREED_STAGE, potions=0)

    result = battle_engine.process_player_action(battle["battle_id"], "attack")

    assert result["bot"]["shield"] == 0


def test_greed_gains_shield_when_player_still_has_potions(monkeypatch):
    _force_bot_action(monkeypatch, "none")
    battle = _start_boss_battle(GREED_STAGE, potions=2)

    result = battle_engine.process_player_action(battle["battle_id"], "attack")

    assert result["bot"]["shield"] == 15


# --- Lười Biếng (sloth): Áp Lực Trì Trệ xuyên qua phòng thủ ---


def test_sloth_skill_ignores_player_defense_and_clears_the_flag(monkeypatch):
    monkeypatch.setattr(battle_engine, "calculate_damage", lambda *_: 100)
    _force_bot_action(monkeypatch, "skill")
    battle = _start_boss_battle(SLOTH_STAGE)

    result = battle_engine.process_player_action(battle["battle_id"], "defend")

    assert result["player"]["hp"] == 900  # đủ 100 sát thương, không bị giảm còn 50
    assert result["player"]["is_defending"] is False
    assert result["player"]["sloth_slow_turns"] == SLOTH_SLOW_DURATION
    status_ids = [effect["id"] for effect in result["player"]["status_effects"]]
    assert "defend" not in status_ids


def test_sloth_skill_deals_same_damage_whether_or_not_player_defends(monkeypatch):
    lost_when_defending = _player_hp_lost_to_skill(monkeypatch, SLOTH_STAGE, "defend")
    battle_engine.BATTLE_SESSIONS.clear()
    lost_when_attacking = _player_hp_lost_to_skill(monkeypatch, SLOTH_STAGE, "attack")

    assert lost_when_defending == lost_when_attacking == 100


def test_sloth_skill_called_directly_ignores_defense_multiplier(monkeypatch):
    monkeypatch.setattr(battle_engine, "calculate_damage", lambda *_: 100)
    _force_bot_action(monkeypatch, "skill")
    bot = battle_engine.create_enemy_for_stage(SLOTH_STAGE)
    bot["mp"] = 999
    player = {
        "name": "Hero",
        "hp": 1000,
        "max_hp": 1000,
        "mp": 50,
        "def_": 5,
        "is_defending": True,
        "status_effects": [],
    }

    result = battle_engine._execute_bot_turn(bot, player, damage_multiplier=0.5)

    assert result["damage"] == 100
    assert player["hp"] == 900
    assert player["is_defending"] is False


def test_sloth_normal_attack_is_still_halved_when_player_defends(monkeypatch):
    seen = _force_bot_action(monkeypatch, "none")
    battle = _start_boss_battle(SLOTH_STAGE)

    battle_engine.process_player_action(battle["battle_id"], "defend")

    assert seen == [{"is_defending": True, "damage_multiplier": 0.5}]


@pytest.mark.parametrize("stage", BOSS_STAGES_WITHOUT_SLOTH)
def test_other_boss_skills_are_still_halved_by_player_defense(monkeypatch, stage):
    lost_when_defending = _player_hp_lost_to_skill(monkeypatch, stage, "defend")
    battle_engine.BATTLE_SESSIONS.clear()
    lost_when_attacking = _player_hp_lost_to_skill(monkeypatch, stage, "attack")

    assert lost_when_attacking > 0
    assert abs(lost_when_defending * 2 - lost_when_attacking) <= 1


def test_does_skill_pierce_defense_only_for_sloth_skill():
    assert does_skill_pierce_defense({"sin_id": "sloth"}) is True
    assert does_skill_pierce_defense(
        {"signature_skill": {"effect": "nullify_buffs_and_slow"}}
    ) is True
    assert does_skill_pierce_defense({"sin_id": "greed"}) is False
    assert does_skill_pierce_defense({}) is False

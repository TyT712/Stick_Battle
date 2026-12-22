import pytest

from models.battle_models import StartBattleRequest
from services import battle_engine


@pytest.mark.parametrize("action", ["attack", "defend", "skill", "heal"])
@pytest.mark.parametrize("missing_hp", [5, 100])
def test_heal_amount_is_potion_capacity_after_every_action(action, missing_hp):
    started = battle_engine.start_new_battle(
        StartBattleRequest(player_name="Test", character_type="warrior")
    )
    battle = battle_engine.BATTLE_SESSIONS[started["battle_id"]]
    player, bot = battle["player"], battle["bot"]
    player.update(max_hp=200, hp=200 - missing_hp, mp=100, potions=2)
    bot.update(max_hp=10000, hp=10000)

    result = battle_engine.process_player_action(battle["battle_id"], action)

    assert result["heal_amount"] == 70

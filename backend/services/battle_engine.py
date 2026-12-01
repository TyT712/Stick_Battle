from typing import Dict
from models.battle_models import (
    ActionType,
    BattleActionResponse,
    BattleState,
    FighterState,
    TurnSummary,
)
from services.bot_logic import choose_bot_action

BASIC_ATTACK_MP_GAIN = 10
DEFEND_MP_GAIN = 20
BOT_HEAL_RATIO = 0.30


class BattleNotFoundError(Exception):
    """Ném ra khi không tìm thấy trận đấu theo battle_id."""


class BattleActionError(Exception):
    """Ném ra khi hành động không hợp lệ hoặc trận đấu đã kết thúc."""


def _create_demo_battle() -> BattleState:
    """Khởi tạo trận đấu mẫu (Kiếm sĩ vs Quái Màn 1) để phục vụ test nhanh."""
    return BattleState(
        battle_id="demo-1",
        stage=1,
        turn=1,
        status="ongoing",
        player=FighterState(
            name="Kiếm sĩ",
            hp=120,
            max_hp=120,
            atk=18,
            def_stat=8,
            mp=50,
            max_mp=50,
            potions=2,
        ),
        enemy=FighterState(
            name="Quái Màn 1",
            hp=75,
            max_hp=75,
            atk=12,
            def_stat=3,
            mp=40,
            max_mp=40,
            potions=0,
        ),
    )


# Kho lưu trữ trận đấu tạm trong bộ nhớ (kèm sẵn 1 trận mẫu "demo-1")
BATTLES_STORE: Dict[str, BattleState] = {
    "demo-1": _create_demo_battle(),
}


def reset_demo_battle() -> BattleState:
    """Đặt lại trận đấu mẫu 'demo-1' về trạng thái ban đầu."""
    demo = _create_demo_battle()
    BATTLES_STORE["demo-1"] = demo
    return demo


def _calculate_basic_damage(attacker_atk: int, target: FighterState) -> int:
    """Tính sát thương đánh thường, có xét giảm 50% nếu mục tiêu đang phòng thủ."""
    raw_damage = max(1, attacker_atk - target.def_stat)
    if target.is_defending:
        return max(1, raw_damage // 2)
    return raw_damage


def _restore_mp(fighter: FighterState, amount: int) -> int:
    """Hồi MP cho đấu sĩ (không vượt quá max_mp) và trả về lượng MP thực tế đã hồi."""
    actual_gain = min(amount, fighter.max_mp - fighter.mp)
    fighter.mp += actual_gain
    return actual_gain


def _execute_basic_attack(attacker: FighterState, defender: FighterState) -> TurnSummary:
    """Thực hiện đòn đánh thường từ attacker lên defender và hồi nhẹ MP."""
    damage = _calculate_basic_damage(attacker.atk, defender)
    defender.hp = max(0, defender.hp - damage)
    defender.is_defending = False
    mp_gain = _restore_mp(attacker, BASIC_ATTACK_MP_GAIN)
    return TurnSummary(
        actor=attacker.name,
        action=ActionType.ATTACK,
        damage_dealt=damage,
        restored_mp=mp_gain,
    )


def _execute_bot_turn(enemy: FighterState, player: FighterState) -> tuple[TurnSummary, str]:
    """Xử lý lượt phản công của Máy theo hành động được chọn bởi bot_logic."""
    bot_action = choose_bot_action(enemy)

    if bot_action == ActionType.HEAL and enemy.potions > 0:
        heal_amount = max(1, round(enemy.max_hp * BOT_HEAL_RATIO))
        actual_heal = min(heal_amount, enemy.max_hp - enemy.hp)
        enemy.hp += actual_heal
        enemy.potions -= 1
        summary = TurnSummary(
            actor=enemy.name,
            action=ActionType.HEAL,
            healed_hp=actual_heal,
        )
        return summary, f"{enemy.name} dùng bình máu, hồi {actual_heal} HP."

    if bot_action == ActionType.DEFEND:
        enemy.is_defending = True
        mp_gain = _restore_mp(enemy, DEFEND_MP_GAIN)
        summary = TurnSummary(
            actor=enemy.name,
            action=ActionType.DEFEND,
            restored_mp=mp_gain,
        )
        return summary, f"{enemy.name} vào thế Phòng thủ và hồi {mp_gain} MP."

    summary = _execute_basic_attack(enemy, player)
    return (
        summary,
        f"{enemy.name} đánh thường gây {summary.damage_dealt} sát thương lên {player.name}.",
    )


def process_battle_action(battle_id: str, action: ActionType) -> BattleActionResponse:
    """Xử lý 1 lượt đấu: hành động của người chơi và lượt phản công của Máy."""
    battle = BATTLES_STORE.get(battle_id)
    if battle is None:
        raise BattleNotFoundError(f"Không tìm thấy trận đấu '{battle_id}'.")

    if battle.status != "ongoing":
        raise BattleActionError(
            f"Trận đấu '{battle_id}' đã kết thúc với trạng thái '{battle.status}'."
        )

    if action != ActionType.ATTACK:
        raise BattleActionError(
            f"Hành động '{action.value}' chưa được hỗ trợ ở SB-11 (chỉ hỗ trợ 'attack')."
        )

    logs: list[str] = []
    player_summary = _execute_basic_attack(battle.player, battle.enemy)
    logs.append(
        f"{battle.player.name} đánh thường gây {player_summary.damage_dealt} sát thương "
        f"lên {battle.enemy.name} (+{player_summary.restored_mp} MP)."
    )

    if battle.enemy.hp <= 0:
        battle.status = "victory"
        logs.append(f"{battle.enemy.name} đã bị hạ gục! Bạn chiến thắng Màn {battle.stage}.")
        return BattleActionResponse(
            battle_id=battle.battle_id,
            stage=battle.stage,
            turn=battle.turn,
            status=battle.status,
            player_turn=player_summary,
            enemy_turn=None,
            player=battle.player,
            enemy=battle.enemy,
            battle_log=logs,
        )

    enemy_summary, enemy_log = _execute_bot_turn(battle.enemy, battle.player)
    logs.append(enemy_log)

    if battle.player.hp <= 0:
        battle.status = "defeat"
        logs.append(f"{battle.player.name} đã gục ngã! Trận đấu kết thúc.")

    current_turn = battle.turn
    if battle.status == "ongoing":
        battle.turn += 1

    return BattleActionResponse(
        battle_id=battle.battle_id,
        stage=battle.stage,
        turn=current_turn,
        status=battle.status,
        player_turn=player_summary,
        enemy_turn=enemy_summary,
        player=battle.player,
        enemy=battle.enemy,
        battle_log=logs,
    )

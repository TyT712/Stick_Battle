import random

from services.battle_engine import calculate_damage


def bot_take_turn(
    bot: dict,
    player: dict,
    damage_multiplier: float = 1.0,
    turn_count: int | None = None,
) -> dict:
    """Choose to heal or use a skill when available, otherwise attack or defend."""
    if bot["hp"] <= 0 or player["hp"] <= 0:
        return {
            "action": "none",
            "damage": 0,
            "message": "Bot không thể tấn công khi một bên đã bị hạ gục.",
        }

    current_turn = turn_count if turn_count is not None else bot.get("turn_count", 0)
    if (
        bot.get("is_boss", False)
        and current_turn > 0
        and current_turn % 3 == 0
        and bot["mp"] >= bot["skill_mp_cost"]
    ):
        return {
            "action": "skill",
            "damage": 0,
            "message": f'{bot["name"]} tung kỹ năng đặc biệt ở lượt {current_turn}!',
        }

    max_hp = bot.get("max_hp", 0)
    if (
        max_hp > 0
        and bot.get("potions", 0) > 0
        and bot["hp"] * 100 < max_hp * 30
    ):
        return {
            "action": "heal",
            "damage": 0,
            "message": f'{bot["name"]} chọn hồi máu.',
        }

    if bot["mp"] >= bot["skill_mp_cost"] and random.random() < 0.4:
        return {
            "action": "skill",
            "damage": 0,
            "message": f'{bot["name"]} chọn dùng kỹ năng.',
        }

    if random.random() >= 0.8:
        return {
            "action": "defend",
            "damage": 0,
            "message": f'{bot["name"]} chọn phòng thủ.',
        }

    damage = calculate_damage(bot["atk"], player["def_"])
    damage = int(damage * damage_multiplier)
    player["hp"] = max(0, player["hp"] - damage)

    return {
        "action": "attack",
        "damage": damage,
        "message": f'{bot["name"]} đánh thường, gây {damage} sát thương.',
    }

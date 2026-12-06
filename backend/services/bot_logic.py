import random

from services.battle_engine import calculate_damage


def get_bot_skill_probability(stage: int) -> float:
    """Tính tỉ lệ Bot dùng Skill theo màn n: min(70%, 25% + 5% × n)."""
    effective_stage = max(1, stage)
    return round(min(0.70, 0.25 + 0.05 * effective_stage), 4)


def bot_take_turn(
    bot: dict,
    player: dict,
    damage_multiplier: float = 1.0,
    stage: int | None = None,
) -> dict:
    """Choose to heal or use a skill when available, otherwise attack or defend."""
    if bot["hp"] <= 0 or player["hp"] <= 0:
        return {
            "action": "none",
            "damage": 0,
            "message": "Bot không thể tấn công khi một bên đã bị hạ gục.",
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

    current_stage = stage if stage is not None else bot.get("stage", 1)
    skill_prob = get_bot_skill_probability(current_stage)

    if bot["mp"] >= bot["skill_mp_cost"] and random.random() < skill_prob:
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

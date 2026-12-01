from services.battle_engine import calculate_damage


def bot_take_turn(bot: dict, player: dict) -> dict:
    """Make the bot perform a basic attack against the player."""
    if bot["hp"] <= 0 or player["hp"] <= 0:
        return {
            "action": "none",
            "damage": 0,
            "message": "Bot không thể tấn công khi một bên đã bị hạ gục.",
        }

    damage = calculate_damage(bot["atk"], player["def_"])
    player["hp"] = max(0, player["hp"] - damage)

    return {
        "action": "attack",
        "damage": damage,
        "message": f'{bot["name"]} đánh thường, gây {damage} sát thương.',
    }

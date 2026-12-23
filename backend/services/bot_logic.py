import random

from services.battle_engine import apply_damage_multiplier, calculate_damage
from services.boss_sins import should_trigger_wrath_burst

DEFAULT_HEAL_HP_PERCENT = 0.30
DEFAULT_SKILL_CHANCE = 0.40
DEFAULT_DEFEND_CHANCE = 0.20

AI_PROFILE_PRESETS = {
    "balanced": {
        "heal_hp_percent": DEFAULT_HEAL_HP_PERCENT,
        "skill_chance": DEFAULT_SKILL_CHANCE,
        "defend_chance": DEFAULT_DEFEND_CHANCE,
    },
    "defensive": {
        "heal_hp_percent": 0.35,
        "skill_chance": 0.30,
        "defend_chance": 0.45,
    },
    "aggressive": {
        "heal_hp_percent": 0.25,
        "skill_chance": 0.45,
        "defend_chance": 0.10,
    },
    "caster": {
        "heal_hp_percent": 0.30,
        "skill_chance": 0.55,
        "defend_chance": 0.15,
    },
}


def _clamp_probability(value: object, default: float) -> float:
    """Đưa hệ số xác suất/ngưỡng tỉ lệ về khoảng hợp lệ [0.0, 1.0]."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return default
    return max(0.0, min(1.0, float(value)))


def resolve_ai_profile(bot: dict) -> dict[str, float]:
    """Đọc ai_profile của quái (dict hoặc tên preset) với giá trị mặc định chuẩn."""
    profile = bot.get("ai_profile")

    if isinstance(profile, str):
        base = AI_PROFILE_PRESETS.get(profile, AI_PROFILE_PRESETS["balanced"])
        return dict(base)

    if isinstance(profile, dict):
        style = profile.get("style")
        base = AI_PROFILE_PRESETS.get(style, AI_PROFILE_PRESETS["balanced"])
        return {
            "heal_hp_percent": _clamp_probability(
                profile.get("heal_hp_percent"), base["heal_hp_percent"]
            ),
            "skill_chance": _clamp_probability(
                profile.get("skill_chance"), base["skill_chance"]
            ),
            "defend_chance": _clamp_probability(
                profile.get("defend_chance"), base["defend_chance"]
            ),
        }

    return dict(AI_PROFILE_PRESETS["balanced"])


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

    is_boss = bool(bot.get("is_boss", False))
    if is_boss and should_trigger_wrath_burst(bot):
        return {
            "action": "skill",
            "damage": 0,
            "message": f'{bot["name"]} đầy Nộ, tự động bùng nổ kỹ năng!',
        }

    current_turn = turn_count if turn_count is not None else bot.get("turn_count", 0)
    if (
        is_boss
        and current_turn > 0
        and current_turn % 3 == 0
        and bot["mp"] >= bot["skill_mp_cost"]
    ):
        return {
            "action": "skill",
            "damage": 0,
            "message": f'{bot["name"]} tung kỹ năng đặc biệt ở lượt {current_turn}!',
        }

    ai_profile = resolve_ai_profile(bot)
    heal_threshold_hp = round(bot.get("max_hp", 0) * ai_profile["heal_hp_percent"], 10)
    skill_chance = ai_profile["skill_chance"]
    defend_threshold = round(1.0 - ai_profile["defend_chance"], 10)

    max_hp = bot.get("max_hp", 0)
    if (
        max_hp > 0
        and bot.get("potions", 0) > 0
        and bot["hp"] < heal_threshold_hp
    ):
        return {
            "action": "heal",
            "damage": 0,
            "message": f'{bot["name"]} chọn hồi máu.',
        }

    # Boss chỉ tung chiêu theo chu kỳ 3 lượt (đã xử lý ở trên) để cảnh báo luôn đúng
    if (
        not is_boss
        and bot["mp"] >= bot["skill_mp_cost"]
        and random.random() < skill_chance
    ):
        return {
            "action": "skill",
            "damage": 0,
            "message": f'{bot["name"]} chọn dùng kỹ năng.',
        }

    if random.random() >= defend_threshold:
        return {
            "action": "defend",
            "damage": 0,
            "message": f'{bot["name"]} chọn phòng thủ.',
        }

    damage = calculate_damage(bot["atk"], player["def_"])
    damage = apply_damage_multiplier(damage, damage_multiplier)
    player["hp"] = max(0, player["hp"] - damage)

    return {
        "action": "attack",
        "damage": damage,
        "message": f'{bot["name"]} đánh thường, gây {damage} sát thương.',
    }

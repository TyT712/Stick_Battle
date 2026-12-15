from copy import deepcopy
from functools import lru_cache
import json
from pathlib import Path
import random

from services.stage_generator import (
    BOSS_STAGE_INTERVAL,
    Difficulty,
    generate_enemy,
)

NORMAL_ENEMIES_FILE = (
    Path(__file__).resolve().parent.parent / "data" / "normal_enemies.json"
)
NORMAL_ENEMY_CRIT_DAMAGE_MULTIPLIER = 1.5
DEFAULT_LIFESTEAL_RATIO = 0.15
DEFAULT_CRIT_CHANCE = 0.15
DEFAULT_BURN_DAMAGE = 8
DEFAULT_BURN_DURATION = 1


@lru_cache(maxsize=1)
def load_normal_enemies() -> list[dict]:
    """Đọc danh sách 10 Quái thường từ backend/data/normal_enemies.json (cache trong bộ nhớ)."""
    with open(NORMAL_ENEMIES_FILE, "r", encoding="utf-8") as file:
        data = json.load(file)

    if not isinstance(data, list) or len(data) == 0:
        raise ValueError("Dữ liệu normal_enemies.json không hợp lệ hoặc bị rỗng.")
    return data


def choose_normal_enemy(
    previous_enemy_id: str | None = None,
    rng: random.Random | None = None,
) -> dict:
    """Chọn ngẫu nhiên 1 loại Quái thường, không lặp lại cùng 1 loại ở 2 màn thường liên tiếp."""
    enemies = load_normal_enemies()

    if previous_enemy_id and len(enemies) > 1:
        candidates = [enemy for enemy in enemies if enemy["id"] != previous_enemy_id]
        if not candidates:
            candidates = enemies
    else:
        candidates = enemies

    chooser = rng if rng is not None else random
    return deepcopy(chooser.choice(candidates))


def apply_normal_enemy_multipliers(base_stats: dict, enemy_template: dict) -> dict:
    """Áp stat_multipliers của Quái thường lên chỉ số gốc màn n từ stage_generator.py."""
    multipliers = enemy_template.get("stat_multipliers", {})

    hp = max(1, round(base_stats["hp"] * multipliers.get("hp", 1.0)))
    atk = max(1, round(base_stats["atk"] * multipliers.get("atk", 1.0)))
    def_val = max(0, round(base_stats["def_"] * multipliers.get("def_", 1.0)))
    mp = max(0, round(base_stats["mp"] * multipliers.get("mp", 1.0)))

    passive = deepcopy(enemy_template.get("passive"))
    passive_desc = passive.get("description") if isinstance(passive, dict) else None

    return {
        **base_stats,
        "enemy_id": enemy_template["id"],
        "name": enemy_template["name"],
        "archetype": enemy_template["archetype"],
        "hp": hp,
        "max_hp": hp,
        "atk": atk,
        "def_": def_val,
        "mp": mp,
        "max_mp": mp,
        "ai_profile": deepcopy(enemy_template.get("ai_profile")),
        "passive": passive,
        "passive_desc": passive_desc,
        "theme_color": enemy_template.get("theme_color"),
        "avatar_variant": enemy_template.get("avatar_variant"),
    }


def generate_normal_enemy_for_stage(
    stage: int,
    previous_enemy_id: str | None = None,
    difficulty: Difficulty = "normal",
    rng: random.Random | None = None,
) -> dict:
    """Chọn ngẫu nhiên Quái thường cho màn n (không trùng màn thường trước) và áp stat_multipliers lên chỉ số gốc từ stage_generator.py."""
    if stage < 1:
        raise ValueError("Số màn (stage) phải lớn hơn hoặc bằng 1.")
    if stage % BOSS_STAGE_INTERVAL == 0:
        raise ValueError(
            f"Màn {stage} là màn Boss (chia hết cho {BOSS_STAGE_INTERVAL}), không phải màn quái thường."
        )

    base_stats = generate_enemy(stage, difficulty=difficulty)
    enemy_template = choose_normal_enemy(
        previous_enemy_id=previous_enemy_id,
        rng=rng,
    )
    return apply_normal_enemy_multipliers(base_stats, enemy_template)


def _get_normal_enemy_passive(bot: dict) -> dict | None:
    """Lấy thông tin nội tại của quái thường (bỏ qua Boss và quái không có nội tại)."""
    if bot.get("is_boss", False):
        return None
    passive = bot.get("passive")
    if not isinstance(passive, dict):
        return None
    return passive


def apply_normal_enemy_crit_passive(
    bot: dict,
    damage: int,
    rng: random.Random | None = None,
) -> tuple[int, bool, str]:
    """Nội tại chí mạng của Sát Thủ Bóng Đêm: 15% tỉ lệ gây 1.5x sát thương."""
    if damage <= 0:
        return damage, False, ""

    passive = _get_normal_enemy_passive(bot)
    if passive is None or passive.get("type") != "crit":
        return damage, False, ""

    raw_chance = passive.get("value", DEFAULT_CRIT_CHANCE)
    crit_chance = (
        max(0.0, min(1.0, float(raw_chance)))
        if isinstance(raw_chance, (int, float)) and not isinstance(raw_chance, bool)
        else DEFAULT_CRIT_CHANCE
    )
    roller = rng if rng is not None else random
    if roller.random() >= crit_chance:
        return damage, False, ""

    crit_damage = max(damage + 1, round(damage * NORMAL_ENEMY_CRIT_DAMAGE_MULTIPLIER))
    return crit_damage, True, "Đòn đánh chí mạng!"


def apply_normal_enemy_on_hit_passive(
    bot: dict,
    player: dict,
    damage_dealt: int,
) -> dict:
    """Kích hoạt nội tại sau đòn đánh của quái thường đặc biệt (Dơi Hút Máu, Quỷ Lửa Nhỏ)."""
    empty_result = {
        "passive_type": None,
        "hp_healed": 0,
        "burn_damage": 0,
        "burn_turns": 0,
        "effect_message": "",
    }
    if damage_dealt <= 0:
        return empty_result

    passive = _get_normal_enemy_passive(bot)
    if passive is None:
        return empty_result

    passive_type = passive.get("type")

    if passive_type == "lifesteal":
        raw_ratio = passive.get("value", DEFAULT_LIFESTEAL_RATIO)
        ratio = (
            max(0.0, float(raw_ratio))
            if isinstance(raw_ratio, (int, float)) and not isinstance(raw_ratio, bool)
            else DEFAULT_LIFESTEAL_RATIO
        )
        if ratio <= 0:
            return empty_result

        bot_hp = int(bot.get("hp", 0))
        if bot_hp <= 0:
            return empty_result

        bot_max_hp = int(bot.get("max_hp", bot_hp))
        raw_heal = max(1, round(damage_dealt * ratio))
        hp_healed = min(raw_heal, max(0, bot_max_hp - bot_hp))
        bot["hp"] = bot_hp + hp_healed

        effect_message = (
            f'Nội tại Hút máu: {bot["name"]} hồi {hp_healed} HP.'
            if hp_healed > 0
            else ""
        )
        return {
            "passive_type": "lifesteal",
            "hp_healed": hp_healed,
            "burn_damage": 0,
            "burn_turns": 0,
            "effect_message": effect_message,
        }

    if passive_type == "burn":
        if int(player.get("hp", 0)) <= 0:
            return empty_result

        raw_burn = passive.get("value", DEFAULT_BURN_DAMAGE)
        raw_duration = passive.get("duration", DEFAULT_BURN_DURATION)
        burn_damage = (
            max(1, int(raw_burn))
            if isinstance(raw_burn, (int, float)) and not isinstance(raw_burn, bool)
            else DEFAULT_BURN_DAMAGE
        )
        burn_turns = (
            max(1, int(raw_duration))
            if isinstance(raw_duration, (int, float))
            and not isinstance(raw_duration, bool)
            else DEFAULT_BURN_DURATION
        )

        player["burn_damage"] = burn_damage
        player["burn_turns"] = burn_turns
        from services.battle_engine import normalize_status_effects
        normalize_status_effects(player)
        return {
            "passive_type": "burn",
            "hp_healed": 0,
            "burn_damage": burn_damage,
            "burn_turns": burn_turns,
            "effect_message": (
                f"Gây thiêu đốt nhẹ {burn_damage} sát thương trong {burn_turns} lượt."
            ),
        }

    return empty_result


def clear_player_normal_enemy_debuffs(player: dict) -> None:
    """Xóa hiệu ứng thiêu đốt của quái thường trên người chơi khi bước sang màn mới."""
    player["burn_turns"] = 0
    player["burn_damage"] = 0

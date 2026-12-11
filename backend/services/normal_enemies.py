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

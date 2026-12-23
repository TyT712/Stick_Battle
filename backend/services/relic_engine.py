import copy
import json
import random
from functools import lru_cache
from pathlib import Path
from typing import Iterable, Optional


RELICS_FILE = Path(__file__).resolve().parent.parent / "data" / "relics.json"


@lru_cache(maxsize=1)
def _load_relics() -> tuple:
    """Đọc relics.json một lần duy nhất rồi dùng lại cho mọi lượt đánh."""
    with RELICS_FILE.open("r", encoding="utf-8") as file:
        return tuple(json.load(file))


def get_relic(relic_id: str) -> Optional[dict]:
    """Trả về dữ liệu Cổ vật theo id (None nếu id không tồn tại)."""
    for relic in _load_relics():
        if relic["id"] == relic_id:
            return copy.deepcopy(relic)
    return None


def roll_boss_relics(owned_ids: Iterable[str]) -> list[dict]:
    """Rút tối đa 3 cổ vật chưa sở hữu cho phần thưởng sau Boss."""
    owned_id_set = set(owned_ids)
    available_relics = [
        relic for relic in _load_relics() if relic["id"] not in owned_id_set
    ]
    chosen = random.sample(available_relics, k=min(3, len(available_relics)))
    return [copy.deepcopy(relic) for relic in chosen]


def has_relic(player: dict, relic_id: str) -> bool:
    """Người chơi có đang sở hữu Cổ vật này không."""
    return relic_id in player.get("relics", [])


def _owned_relics_with_effect(player: dict, effect_type: str) -> list[dict]:
    owned_ids = set(player.get("relics", []))
    return [
        relic
        for relic in _load_relics()
        if relic["id"] in owned_ids and relic["effect"]["type"] == effect_type
    ]


def get_relic_effect_value(player: dict, effect_type: str) -> float:
    """Tổng giá trị hiệu ứng (đọc từ relics.json) của các Cổ vật người chơi đang có."""
    return sum(
        relic["effect"]["value"]
        for relic in _owned_relics_with_effect(player, effect_type)
    )


def apply_armor_penetration(player: dict, target_def: int) -> int:
    """Kiếm Phá Giáp: bỏ qua một phần phòng thủ hiệu dụng của kẻ địch khi tấn công."""
    ratio = min(1.0, get_relic_effect_value(player, "armor_penetration"))
    if ratio <= 0:
        return target_def
    return max(0, round(target_def * (1 - ratio)))


def get_critical_chance_bonus(player: dict) -> float:
    """Bùa Chí Mạng: tỷ lệ chí mạng cộng thêm."""
    return get_relic_effect_value(player, "critical_chance")


def calculate_lifesteal(player: dict, damage_dealt: int) -> int:
    """Nhẫn Hút Máu: lượng HP hồi lại từ sát thương gây ra (tối thiểu 1 khi có gây sát thương)."""
    ratio = get_relic_effect_value(player, "lifesteal")
    if ratio <= 0 or damage_dealt <= 0:
        return 0
    return max(1, round(damage_dealt * ratio))


def calculate_damage_reflect(player: dict, damage_taken: int) -> int:
    """Giáp Gai: sát thương phản lại kẻ địch (tối thiểu 1 khi có nhận sát thương)."""
    ratio = get_relic_effect_value(player, "damage_reflect")
    if ratio <= 0 or damage_taken <= 0:
        return 0
    return max(1, round(damage_taken * ratio))


def get_effective_skill_mp_cost(player: dict, base_cost: int) -> int:
    """Ngọc Giảm MP Skill: MP thực tế phải trả cho kỹ năng (không nhỏ hơn 0)."""
    reduction = int(get_relic_effect_value(player, "skill_mp_cost_reduction"))
    return max(0, base_cost - reduction)


def get_extra_potions(player: dict) -> int:
    """Bình Vĩnh Cửu: số bình máu cộng thêm khi bắt đầu mỗi màn."""
    return int(get_relic_effect_value(player, "extra_potion"))


def apply_turn_end_regeneration(player: dict) -> list[str]:
    """Mặt Dây Hồi MP / Trái Tim Hồi Phục: hồi tài nguyên cuối lượt, không vượt mức tối đa."""
    if player.get("hp", 0) <= 0:
        return []

    messages = []
    regeneration_rules = (
        ("hp_per_turn", "hp", "max_hp", "HP"),
        ("mp_per_turn", "mp", "max_mp", "MP"),
    )
    for effect_type, stat, max_stat, label in regeneration_rules:
        for relic in _owned_relics_with_effect(player, effect_type):
            current = player.get(stat, 0)
            maximum = player.get(max_stat, current)
            recovered = min(int(relic["effect"]["value"]), max(0, maximum - current))
            if recovered > 0:
                player[stat] = current + recovered
                messages.append(f'{relic["name"]} hồi {recovered} {label}.')
    return messages

from services.boss_sins import get_boss_sin_for_stage
from typing import Literal

BASE_ENEMY_HP = 75
BASE_ENEMY_ATK = 12
BASE_ENEMY_DEF = 3
BASE_ENEMY_MP = 40

HP_GROWTH = 1.20
ATK_GROWTH = 1.16
DEF_GROWTH = 1.15

LATE_HARD_HP_GROWTH = 1.10
LATE_HARD_ATK_GROWTH = 1.08
LATE_HARD_DEF_GROWTH = 1.08

BOSS_HP_MULTIPLIER = 1.45
BOSS_ATK_MULTIPLIER = 1.20
BOSS_DEF_MULTIPLIER = 1.20

BOSS_STAGE_INTERVAL = 3
NORMAL_STAGE_POTENTIAL_POINTS = 3
BOSS_STAGE_POTENTIAL_POINTS = 5
BOSS_STAGE_SKILL_POINTS = 1
HIGH_HP_BONUS_POTENTIAL_POINTS = 1

Difficulty = Literal["easy", "normal", "nightmare"]
DIFFICULTY_STAT_MULTIPLIERS = {
    "easy": 0.85,
    "normal": 1.0,
    "nightmare": 1.25,
}


def _get_enemy_potions(stage: int) -> int:
    """Số bình máu theo màn: 0 (Màn 1), 1 (Màn 2-5), 2 (từ Màn 6)."""
    if stage == 1:
        return 0
    if stage <= 5:
        return 1
    return 2


def _get_difficulty_multiplier(difficulty: Difficulty) -> float:
    try:
        return DIFFICULTY_STAT_MULTIPLIERS[difficulty]
    except KeyError as exc:
        raise ValueError(f"Độ khó không hợp lệ: {difficulty}.") from exc


def _get_base_enemy_stats(stage: int) -> tuple[int, int, int]:
    if stage <= 9:
        exponent = stage - 1
        hp = round(BASE_ENEMY_HP * (HP_GROWTH ** exponent))
        atk = round(BASE_ENEMY_ATK * (ATK_GROWTH ** exponent))
        def_val = round(BASE_ENEMY_DEF * (DEF_GROWTH ** exponent))
        return hp, atk, def_val

    stage_9_hp = round(BASE_ENEMY_HP * (HP_GROWTH ** 8))
    stage_9_atk = round(BASE_ENEMY_ATK * (ATK_GROWTH ** 8))
    stage_9_def = round(BASE_ENEMY_DEF * (DEF_GROWTH ** 8))
    exponent = stage - 9
    hp = round(stage_9_hp * (LATE_HARD_HP_GROWTH ** exponent))
    atk = round(stage_9_atk * (LATE_HARD_ATK_GROWTH ** exponent))
    def_val = round(stage_9_def * (LATE_HARD_DEF_GROWTH ** exponent))
    return hp, atk, def_val


def _get_boss_potions(sin_id: str) -> int:
    return 2 if sin_id == "sloth" else 1


def generate_enemy(stage: int, difficulty: Difficulty = "normal") -> dict:
    """Sinh chỉ số quái thường/Boss màn n và áp hệ số theo độ khó."""
    if stage < 1:
        raise ValueError("Số màn (stage) phải lớn hơn hoặc bằng 1.")

    difficulty_multiplier = _get_difficulty_multiplier(difficulty)
    exponent = stage - 1
    hp, atk, def_val = _get_base_enemy_stats(stage)
    mp = BASE_ENEMY_MP + 10 * exponent
    potions = _get_enemy_potions(stage)

    is_boss = stage % BOSS_STAGE_INTERVAL == 0
    if is_boss:
        sin = get_boss_sin_for_stage(stage)
        multipliers = sin["stat_multipliers"]
        hp = round(hp * multipliers["hp"])
        atk = round(atk * multipliers["atk"])
        def_val = round(def_val * multipliers["def_"])
        potions = _get_boss_potions(sin["id"])

        cycle = sin["cycle"]
        cycle_suffix = f" (Vòng {cycle})" if cycle > 1 else ""
        name = f'{sin["name"]} - {sin["title"]}{cycle_suffix}'
        hp = round(hp * difficulty_multiplier)
        atk = round(atk * difficulty_multiplier)
        def_val = round(def_val * difficulty_multiplier)
        mp = round(mp * difficulty_multiplier)

        return {
            "name": name,
            "stage": stage,
            "is_boss": True,
            "sin_id": sin["id"],
            "title": sin["title"],
            "cycle": cycle,
            "theme_color": sin["theme_color"],
            "avatar_variant": sin["avatar_variant"],
            "signature_skill": sin["signature_skill"],
            "passive": sin["passive"],
            "skill_mp_cost": sin["signature_skill"].get("mp_cost", 25),
            "hp": hp,
            "max_hp": hp,
            "atk": atk,
            "def_": def_val,
            "mp": mp,
            "max_mp": mp,
            "potions": potions,
        }

    hp = round(hp * difficulty_multiplier)
    atk = round(atk * difficulty_multiplier)
    def_val = round(def_val * difficulty_multiplier)
    mp = round(mp * difficulty_multiplier)

    return {
        "name": f"Quái Màn {stage}",
        "stage": stage,
        "is_boss": False,
        "hp": hp,
        "max_hp": hp,
        "atk": atk,
        "def_": def_val,
        "mp": mp,
        "max_mp": mp,
        "potions": potions,
    }


def calculate_stage_reward(
    stage: int,
    player_hp: int,
    player_max_hp: int,
    difficulty: Difficulty = "normal",
) -> dict:
    """Tính thưởng màn n; Boss nightmare được cộng thêm 1 Điểm Tiềm Năng."""
    if stage < 1:
        raise ValueError("Số màn (stage) phải lớn hơn hoặc bằng 1.")
    if player_max_hp <= 0:
        raise ValueError("max_hp của người chơi phải lớn hơn 0.")
    if player_hp < 0:
        raise ValueError("hp của người chơi không được nhỏ hơn 0.")

    _get_difficulty_multiplier(difficulty)
    is_boss = stage % BOSS_STAGE_INTERVAL == 0
    base_potential_points = (
        BOSS_STAGE_POTENTIAL_POINTS if is_boss else NORMAL_STAGE_POTENTIAL_POINTS
    )
    difficulty_bonus_potential_points = (
        1 if is_boss and difficulty == "nightmare" else 0
    )
    # So sánh nguyên (hp * 10 > max_hp * 7) để tránh sai số dấu phẩy động tại mốc đúng 70%
    has_high_hp_bonus = player_hp * 10 > player_max_hp * 7
    hp_bonus_potential_points = (
        HIGH_HP_BONUS_POTENTIAL_POINTS if has_high_hp_bonus else 0
    )
    skill_points = BOSS_STAGE_SKILL_POINTS if is_boss else 0

    return {
        "stage": stage,
        "is_boss": is_boss,
        "base_potential_points": base_potential_points,
        "hp_bonus_potential_points": hp_bonus_potential_points,
        "difficulty_bonus_potential_points": difficulty_bonus_potential_points,
        "potential_points": (
            base_potential_points
            + hp_bonus_potential_points
            + difficulty_bonus_potential_points
        ),
        "skill_points": skill_points,
        "has_high_hp_bonus": has_high_hp_bonus,
    }
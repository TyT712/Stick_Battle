BASE_ENEMY_HP = 75
BASE_ENEMY_ATK = 12
BASE_ENEMY_DEF = 3
BASE_ENEMY_MP = 40

HP_GROWTH = 1.20
ATK_GROWTH = 1.16
DEF_GROWTH = 1.15


def _get_enemy_potions(stage: int) -> int:
    """Số bình máu theo màn: 0 (Màn 1), 1 (Màn 2-5), 2 (từ Màn 6)."""
    if stage == 1:
        return 0
    if stage <= 5:
        return 1
    return 2


def generate_enemy(stage: int) -> dict:
    """Sinh chỉ số quái thường cho màn n (n >= 1) theo cấp số nhân."""
    if stage < 1:
        raise ValueError("Số màn (stage) phải lớn hơn hoặc bằng 1.")

    exponent = stage - 1
    hp = round(BASE_ENEMY_HP * (HP_GROWTH ** exponent))
    atk = round(BASE_ENEMY_ATK * (ATK_GROWTH ** exponent))
    def_val = round(BASE_ENEMY_DEF * (DEF_GROWTH ** exponent))
    mp = BASE_ENEMY_MP + 10 * exponent

    return {
        "name": f"Quái Màn {stage}",
        "stage": stage,
        "hp": hp,
        "max_hp": hp,
        "atk": atk,
        "def_": def_val,
        "mp": mp,
        "max_mp": mp,
        "potions": _get_enemy_potions(stage),
    }
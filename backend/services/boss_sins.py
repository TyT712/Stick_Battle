from copy import deepcopy
from functools import lru_cache
import json
from pathlib import Path

BOSS_SINS_FILE = Path(__file__).resolve().parent.parent / "data" / "boss_sins.json"
BOSS_STAGE_INTERVAL = 3

PRIDE_SOLO_DAMAGE_MULTIPLIER = 1.15
PRIDE_SKILL_IGNORE_DEF_RATIO = 0.30

WRATH_RAGE_MAX = 100

GREED_STEAL_MP_AMOUNT = 20
GREED_PASSIVE_SHIELD_GAIN = 15

ENVY_MIRROR_DURATION = 2
ENVY_PASSIVE_COOLDOWN = 3

GLUTTONY_LIFESTEAL_RATIO = 0.30
GLUTTONY_GROWTH_INTERVAL = 2
GLUTTONY_GROWTH_RATIO = 0.05

LUST_BETRAYAL_MARK_DURATION = 2
LUST_BETRAYAL_RECOIL_RATIO = 0.50

SLOTH_SLOW_DURATION = 2
SLOTH_SLOW_DAMAGE_MULTIPLIER = 0.85


@lru_cache(maxsize=1)
def load_boss_sins() -> list[dict]:
    """Đọc danh sách 7 Đại Tội từ backend/data/boss_sins.json (cache trong bộ nhớ)."""
    with open(BOSS_SINS_FILE, "r", encoding="utf-8") as file:
        data = json.load(file)

    if not isinstance(data, list) or len(data) == 0:
        raise ValueError("Dữ liệu boss_sins.json không hợp lệ hoặc bị rỗng.")
    return data


def get_boss_sin_for_stage(stage: int) -> dict:
    """Xoay vòng 7 Đại Tội theo chu kỳ màn Boss (Màn 3 -> 21, lặp lại ở Vòng 2+)."""
    if stage < 1:
        raise ValueError("Số màn (stage) phải lớn hơn hoặc bằng 1.")
    if stage % BOSS_STAGE_INTERVAL != 0:
        raise ValueError(f"Màn {stage} không phải màn Boss (chỉ hỗ trợ màn chia hết cho 3).")

    sins = load_boss_sins()
    boss_order = stage // BOSS_STAGE_INTERVAL
    sin_index = (boss_order - 1) % len(sins)
    cycle = ((boss_order - 1) // len(sins)) + 1

    sin = deepcopy(sins[sin_index])
    sin["boss_order"] = boss_order
    sin["cycle"] = cycle
    return sin


def init_boss_sin_combat_state(enemy: dict) -> dict:
    """Khởi tạo các trường trạng thái riêng cho Boss Đại Tội (rage, shield, mirror)."""
    sin_id = enemy.get("sin_id")
    if sin_id == "wrath":
        enemy.setdefault("rage", 0)
        enemy.setdefault("max_rage", WRATH_RAGE_MAX)
    elif sin_id == "greed":
        enemy.setdefault("shield", 0)
    elif sin_id == "envy":
        enemy.setdefault("envy_mirror_turns", 0)
        enemy.setdefault("envy_passive_cooldown", 0)
    return enemy


def clear_player_boss_debuffs(player: dict) -> None:
    """Xóa các hiệu ứng suy yếu do Boss gắn lên người chơi khi bước sang màn mới."""
    player["betrayal_mark_turns"] = 0
    player["sloth_slow_turns"] = 0


def get_boss_skill_name(bot: dict) -> str:
    """Lấy tên chiêu đặc trưng của Boss (trả về chuỗi rỗng nếu là quái thường)."""
    skill = bot.get("signature_skill")
    if isinstance(skill, dict) and skill.get("name"):
        return str(skill["name"])
    return ""


def is_boss_immune_to_debuff(bot: dict) -> bool:
    """Kiêu Ngạo (pride): Miễn nhiễm mọi hiệu ứng bất lợi (thiêu đốt, khống chế, giảm chỉ số)."""
    return bot.get("sin_id") == "pride"


def does_skill_pierce_defense(bot: dict) -> bool:
    """Lười Biếng (sloth): 'Áp Lực Trì Trệ' xóa buff phòng thủ trước khi tính sát thương, không bị giảm 50%."""
    skill = bot.get("signature_skill")
    skill_effect = skill.get("effect") if isinstance(skill, dict) else None
    return bot.get("sin_id") == "sloth" or skill_effect == "nullify_buffs_and_slow"


def is_crit_nullified_by_boss(bot: dict) -> bool:
    """Lười Biếng (sloth): Nội tại 'Chậm Lại Đi' vô hiệu hóa chí mạng của cả hai phe."""
    return bot.get("sin_id") == "sloth"


def get_boss_damage_multiplier(bot: dict) -> float:
    """Kiêu Ngạo (pride): +15% sát thương khi chiến đấu một mình trên sân (1v1)."""
    if bot.get("sin_id") == "pride":
        return PRIDE_SOLO_DAMAGE_MULTIPLIER
    return 1.0


def get_effective_target_def(bot: dict, target_def: int, is_skill: bool = False) -> int:
    """Kiêu Ngạo (pride) khi tung Skill bỏ qua 30% DEF của người chơi."""
    if is_skill and bot.get("sin_id") == "pride":
        return round(max(0, target_def) * (1.0 - PRIDE_SKILL_IGNORE_DEF_RATIO))
    return max(0, target_def)


def get_boss_skill_damage_multiplier(bot: dict, default_multiplier: float = 1.8) -> float:
    """Lấy hệ số sát thương Skill từ signature_skill.damage_percent của Boss (nếu có)."""
    skill = bot.get("signature_skill")
    if isinstance(skill, dict) and isinstance(skill.get("damage_percent"), (int, float)):
        return skill["damage_percent"] / 100.0
    return default_multiplier


def absorb_damage_with_boss_shield(bot: dict, damage: int) -> tuple[int, int]:
    """Tham Lam (greed): Khiên hấp thụ sát thương trước khi trừ vào HP.

    Trả về (sát_thương_còn_lại_vào_HP, sát_thương_khiên_đã_chặn).
    """
    current_shield = max(0, int(bot.get("shield", 0)))
    if current_shield <= 0 or damage <= 0:
        return damage, 0

    absorbed = min(current_shield, damage)
    bot["shield"] = current_shield - absorbed
    return damage - absorbed, absorbed


def add_wrath_rage(bot: dict, damage_taken: int) -> int:
    """Phẫn Nộ (wrath): Chuyển hóa sát thương nhận vào thành điểm Nộ (tối đa 100)."""
    if bot.get("sin_id") != "wrath" or damage_taken <= 0:
        return int(bot.get("rage", 0))

    max_rage = int(bot.get("max_rage", WRATH_RAGE_MAX))
    new_rage = min(max_rage, int(bot.get("rage", 0)) + damage_taken)
    bot["rage"] = new_rage
    from services.battle_engine import normalize_status_effects
    normalize_status_effects(bot)
    return new_rage


def should_trigger_wrath_burst(bot: dict) -> bool:
    """Phẫn Nộ (wrath): Đầy Nộ (>= max_rage) -> tự động tung chiêu bất kể chưa tới lượt."""
    if bot.get("sin_id") != "wrath":
        return False
    max_rage = int(bot.get("max_rage", WRATH_RAGE_MAX))
    return int(bot.get("rage", 0)) >= max_rage


def _mirror_higher_stats_for_envy(bot: dict, player: dict) -> tuple[list[str], int]:
    """Đố Kỵ (envy): Nếu người chơi có ATK hoặc DEF cao hơn, nâng ngang bằng trong 2 lượt."""
    base_atk = int(bot.get("envy_base_atk", bot.get("atk", 0)))
    base_def = int(bot.get("envy_base_def_", bot.get("def_", 0)))
    player_atk = int(player.get("atk", 0))
    player_def = int(player.get("def_", 0))

    copied: list[str] = []
    if player_atk > int(bot.get("atk", 0)):
        bot.setdefault("envy_base_atk", base_atk)
        bot.setdefault("envy_base_def_", base_def)
        bot["atk"] = player_atk
        copied.append(f"ATK={player_atk}")

    if player_def > int(bot.get("def_", 0)):
        bot.setdefault("envy_base_atk", base_atk)
        bot.setdefault("envy_base_def_", base_def)
        bot["def_"] = player_def
        copied.append(f"DEF={player_def}")

    if copied:
        bot["envy_mirror_turns"] = ENVY_MIRROR_DURATION
        return copied, ENVY_MIRROR_DURATION
    return [], int(bot.get("envy_mirror_turns", 0))


def apply_sloth_slow_to_player_damage(player: dict, raw_damage: int) -> tuple[int, str]:
    """Lười Biếng (sloth): Khi người chơi đang bị trì trệ, giảm 15% sát thương gây ra."""
    slow_turns = int(player.get("sloth_slow_turns", 0))
    if slow_turns <= 0 or raw_damage <= 0:
        return raw_damage, ""

    reduced_damage = max(1, round(raw_damage * SLOTH_SLOW_DAMAGE_MULTIPLIER))
    player["sloth_slow_turns"] = slow_turns - 1
    from services.battle_engine import normalize_status_effects
    normalize_status_effects(player)
    return (
        reduced_damage,
        f' Bị Áp Lực Trì Trệ làm giảm 15% sát thương (còn {player["sloth_slow_turns"]} lượt).',
    )


def apply_lust_betrayal_recoil(player: dict, damage_dealt: int) -> tuple[int, str]:
    """Sắc Dục (lust): Người chơi mang Ấn Ký Phản Bội chịu 50% sát thương dội ngược khi tấn công."""
    mark_turns = int(player.get("betrayal_mark_turns", 0))
    if mark_turns <= 0 or damage_dealt <= 0:
        return 0, ""

    recoil = max(1, round(damage_dealt * LUST_BETRAYAL_RECOIL_RATIO))
    player["hp"] = max(0, int(player.get("hp", 0)) - recoil)
    player["betrayal_mark_turns"] = mark_turns - 1
    return (
        recoil,
        f' Ấn Ký Phản Bội kích hoạt: {player["name"]} chịu {recoil} sát thương dội ngược!',
    )


def apply_boss_turn_start_passive(bot: dict, player: dict) -> str:
    """Kích hoạt nội tại đầu lượt của Boss (Tham Lam nhận khiên; Đố Kỵ sao chép chỉ số cao hơn)."""
    sin_id = bot.get("sin_id")

    if sin_id == "greed":
        has_player_resource_or_buff = (
            player.get("potions", 0) > 0 or bool(player.get("is_defending", False))
        )
        if not has_player_resource_or_buff:
            return ""
        bot["shield"] = int(bot.get("shield", 0)) + GREED_PASSIVE_SHIELD_GAIN
        return (
            f'Tham Lam tích trữ +{GREED_PASSIVE_SHIELD_GAIN} khiên '
            f'(Khiên hiện tại: {bot["shield"]}).'
        )

    if sin_id == "envy":
        # Sau khi hiệu ứng sao chép hết hạn, nội tại phải chờ vài lượt mới được kích hoạt lại
        cooldown = int(bot.get("envy_passive_cooldown", 0))
        if cooldown > 0:
            bot["envy_passive_cooldown"] = cooldown - 1
            return ""
        copied, turns = _mirror_higher_stats_for_envy(bot, player)
        if not copied:
            return ""
        return (
            f'Ngươi Có Gì, Ta Phải Có: sao chép {", ".join(copied)} '
            f"trong {turns} lượt."
        )

    return ""


def _apply_pride_skill(_bot: dict, _player: dict, _damage_dealt: int) -> dict:
    return {
        "mp_stolen": 0,
        "shield_gained": 0,
        "hp_healed": 0,
        "effect_message": "Thiên Phạt Độc Tôn xuyên qua 30% DEF!",
    }


def _apply_wrath_skill(bot: dict, _player: dict, _damage_dealt: int) -> dict:
    """Phẫn Nộ: chỉ tiêu hao Nộ khi đã đầy Nộ (bùng nổ thật); chưa đầy thì giữ Nộ để tiếp tục tích lũy."""
    rage_used = int(bot.get("rage", 0))
    if rage_used > 0 and should_trigger_wrath_burst(bot):
        bot["rage"] = 0
        from services.battle_engine import normalize_status_effects
        normalize_status_effects(bot)
        return {
            "mp_stolen": 0,
            "shield_gained": 0,
            "hp_healed": 0,
            "effect_message": f"Bùng Nổ Cuồng Nộ giải phóng {rage_used} điểm Nộ!",
        }
    return {"mp_stolen": 0, "shield_gained": 0, "hp_healed": 0, "effect_message": ""}


def _apply_greed_skill(bot: dict, player: dict, _damage_dealt: int) -> dict:
    """Tham Lam: Đánh cắp tối đa 20 MP của người chơi và chuyển hóa thành lớp khiên bảo vệ."""
    player_mp = max(0, int(player.get("mp", 0)))
    mp_stolen = min(GREED_STEAL_MP_AMOUNT, player_mp)
    player["mp"] = player_mp - mp_stolen

    bot["shield"] = int(bot.get("shield", 0)) + mp_stolen
    return {
        "mp_stolen": mp_stolen,
        "shield_gained": mp_stolen,
        "hp_healed": 0,
        "effect_message": (
            f'Của Ngươi Là Của Ta: cướp {mp_stolen} MP chuyển thành +{mp_stolen} khiên '
            f'(Khiên hiện tại: {bot["shield"]}).'
        ),
    }


def _apply_envy_skill(bot: dict, player: dict, _damage_dealt: int) -> dict:
    """Đố Kỵ: Skill 'Nhân Bản Ganh Tỵ' sao chép các chỉ số cao hơn của mục tiêu trong 2 lượt."""
    copied, turns = _mirror_higher_stats_for_envy(bot, player)
    if copied:
        msg = f'Nhân Bản Ganh Tỵ: sao chép {", ".join(copied)} trong {turns} lượt!'
    elif int(bot.get("envy_mirror_turns", 0)) > 0:
        bot["envy_mirror_turns"] = ENVY_MIRROR_DURATION
        msg = f"Nhân Bản Ganh Tỵ: gia hạn sao chép chỉ số thêm {ENVY_MIRROR_DURATION} lượt!"
    else:
        msg = "Nhân Bản Ganh Tỵ: không có chỉ số nào cao hơn để sao chép."
    return {
        "mp_stolen": 0,
        "shield_gained": 0,
        "hp_healed": 0,
        "copied_stats": copied,
        "effect_message": msg,
    }


def _apply_gluttony_skill(bot: dict, _player: dict, damage_dealt: int) -> dict:
    """Phàm Ăn: Hút 30% lượng sát thương gây ra thành HP (không vượt quá max_hp)."""
    raw_heal = round(damage_dealt * GLUTTONY_LIFESTEAL_RATIO) if damage_dealt > 0 else 0
    bot_hp = int(bot.get("hp", 0))
    bot_max_hp = int(bot.get("max_hp", bot_hp))
    hp_healed = min(raw_heal, max(0, bot_max_hp - bot_hp))
    bot["hp"] = bot_hp + hp_healed

    return {
        "mp_stolen": 0,
        "shield_gained": 0,
        "hp_healed": hp_healed,
        "effect_message": f"Nuốt Chửng Sinh Lực: hồi {hp_healed} HP từ sát thương gây ra.",
    }


def _apply_lust_skill(_bot: dict, player: dict, _damage_dealt: int) -> dict:
    """Sắc Dục: Skill 'Ấn Ký Phản Bội' gắn ấn ký dội ngược 50% sát thương trong 2 lượt."""
    player["betrayal_mark_turns"] = LUST_BETRAYAL_MARK_DURATION
    return {
        "mp_stolen": 0,
        "shield_gained": 0,
        "hp_healed": 0,
        "betrayal_mark_turns": LUST_BETRAYAL_MARK_DURATION,
        "effect_message": (
            f"Ấn Ký Phản Bội được gắn ({LUST_BETRAYAL_MARK_DURATION} lượt): "
            "khi tấn công sẽ chịu 50% sát thương dội ngược!"
        ),
    }


def _apply_sloth_skill(_bot: dict, player: dict, _damage_dealt: int) -> dict:
    """Lười Biếng: Skill 'Áp Lực Trì Trệ' xóa buff phòng thủ và làm suy yếu sát thương 2 lượt."""
    player["is_defending"] = False
    player["sloth_slow_turns"] = SLOTH_SLOW_DURATION
    from services.battle_engine import normalize_status_effects
    normalize_status_effects(player)
    return {
        "mp_stolen": 0,
        "shield_gained": 0,
        "hp_healed": 0,
        "sloth_slow_turns": SLOTH_SLOW_DURATION,
        "effect_message": (
            f"Áp Lực Trì Trệ: xóa buff và làm giảm 15% sát thương của người chơi "
            f"trong {SLOTH_SLOW_DURATION} lượt!"
        ),
    }


_BOSS_SKILL_EFFECT_HANDLERS = {
    "pride": _apply_pride_skill,
    "wrath": _apply_wrath_skill,
    "greed": _apply_greed_skill,
    "envy": _apply_envy_skill,
    "gluttony": _apply_gluttony_skill,
    "lust": _apply_lust_skill,
    "sloth": _apply_sloth_skill,
}


def apply_boss_skill_effect(bot: dict, player: dict, damage_dealt: int) -> dict:
    """Áp dụng hiệu ứng đặc trưng khi Boss tung Skill."""
    handler = _BOSS_SKILL_EFFECT_HANDLERS.get(bot.get("sin_id"))
    if handler is None:
        return {"mp_stolen": 0, "shield_gained": 0, "hp_healed": 0, "effect_message": ""}
    return handler(bot, player, damage_dealt)


def apply_boss_turn_end_passive(bot: dict) -> str:
    """Xử lý nội tại cuối lượt của Boss (Phàm Ăn tăng chỉ số mỗi 2 lượt; Đố Kỵ đếm ngược sao chép)."""
    sin_id = bot.get("sin_id")

    if sin_id == "gluttony":
        turn_count = int(bot.get("turn_count", 0))
        if turn_count <= 0 or turn_count % GLUTTONY_GROWTH_INTERVAL != 0:
            return ""
        atk_gain = max(1, round(int(bot.get("atk", 0)) * GLUTTONY_GROWTH_RATIO))
        def_gain = max(1, round(int(bot.get("def_", 0)) * GLUTTONY_GROWTH_RATIO))
        bot["atk"] = int(bot.get("atk", 0)) + atk_gain
        bot["def_"] = int(bot.get("def_", 0)) + def_gain
        return (
            f'Ăn Tất Cả Để Mạnh Lên: tăng vĩnh viễn +{atk_gain} ATK, +{def_gain} DEF '
            f'(ATK: {bot["atk"]}, DEF: {bot["def_"]}).'
        )

    if sin_id == "envy":
        mirror_turns = int(bot.get("envy_mirror_turns", 0))
        if mirror_turns <= 0:
            return ""
        remaining = mirror_turns - 1
        bot["envy_mirror_turns"] = remaining
        if remaining == 0:
            if "envy_base_atk" in bot:
                bot["atk"] = bot.pop("envy_base_atk")
            if "envy_base_def_" in bot:
                bot["def_"] = bot.pop("envy_base_def_")
            bot["envy_passive_cooldown"] = ENVY_PASSIVE_COOLDOWN
            return "Hiệu ứng sao chép chỉ số của Đố Kỵ đã hết, trở về chỉ số gốc."

    return ""

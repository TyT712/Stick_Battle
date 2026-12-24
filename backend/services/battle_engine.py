import random
import threading
import time
import uuid
import json
from contextlib import contextmanager
from copy import deepcopy
from functools import lru_cache
from pathlib import Path
from typing import Optional
from models.battle_models import StartBattleRequest
from services.stage_generator import (
    BOSS_STAGE_INTERVAL,
    Difficulty,
    calculate_stage_reward,
    generate_enemy,
)
from services.normal_enemies import (
    apply_normal_enemy_crit_passive,
    apply_normal_enemy_on_hit_passive,
    clear_player_normal_enemy_debuffs,
    generate_normal_enemy_for_stage,
)
from services.relic_engine import (
    apply_armor_penetration,
    apply_turn_end_regeneration,
    calculate_damage_reflect,
    calculate_lifesteal,
    get_critical_chance_bonus,
    get_effective_skill_mp_cost,
    get_extra_potions,
    get_relic,
    roll_boss_relics,
)
# Bộ nhớ tạm lưu trữ trạng thái các trận đấu trên server theo battle_id
BATTLE_SESSIONS = {}
BATTLE_LOCKS: dict[str, threading.Lock] = {}
_SESSIONS_META_LOCK = threading.Lock()
_BATTLE_LOCK_REFS: dict[str, int] = {}
SESSION_TTL_SECONDS = 2 * 60 * 60
MAX_SESSIONS = 1000

CHARACTERS_FILE = Path(__file__).resolve().parent.parent / "data" / "characters.json"

HP_PER_POTENTIAL_POINT = 15
ATK_PER_POTENTIAL_POINT = 3
DEF_PER_POTENTIAL_POINT = 3
MP_PER_POTENTIAL_POINT = 10
DEFENSE_DAMAGE_SCALING_K = 40
DEFAULT_PLAYER_POTIONS = 1
PLAYER_MIN_HEAL_AMOUNT = 30
PLAYER_HEAL_PERCENT = 0.35
NORMAL_BOT_HEAL_PERCENT = 0.30
BOSS_HEAL_PERCENT = 0.15
PLAYER_DEFEND_MP_RECOVERY = 20
PLAYER_ATTACK_MP_RECOVERY = 5
# Sau màn thường hồi thêm 50% Max MP (giữ MP còn dư); sau màn Boss hồi đầy 100% Max MP
NORMAL_STAGE_MP_RECOVERY_PERCENT = 0.50
PLAYER_SKILL_DAMAGE_MULTIPLIER = 1.8
SKILL_LEVEL_BONUS_PER_LEVEL = 0.25
WARRIOR_SKILL_BASE_MULTIPLIER = 1.80
WARRIOR_HEAL_PER_LEVEL = 0.05
WARRIOR_MAX_HEAL_PERCENT = 0.25
ARCHER_SKILL_BASE_MULTIPLIER = 1.50
ARCHER_CRIT_CHANCE_PER_LEVEL = 0.20
ARCHER_MAX_CRIT_CHANCE = 1.0
ARCHER_CRIT_DAMAGE_MULTIPLIER = 1.5
MAGE_SKILL_BASE_MULTIPLIER = 1.90
MAGE_BURN_DAMAGE_PER_LEVEL = 10
MAGE_BURN_DURATION = 2
DEFAULT_SKILL_MP_COST = 25
BOT_SKILL_DAMAGE_MULTIPLIER = 1.8
BOT_DEFEND_DAMAGE_MULTIPLIER = 0.5

ACTION_ERROR_MESSAGES = {
    "NOT_ENOUGH_MP": "Không đủ MP để sử dụng kỹ năng.",
    "OUT_OF_POTIONS": "Bạn đã hết bình máu.",
    "HP_ALREADY_FULL": "HP đã đầy, không thể hồi máu.",
}


def calculate_player_heal_amount(max_hp: int) -> int:
    """Lượng hồi của bình máu người chơi; ít nhất 30 HP và không vượt max_hp."""
    max_hp = max(0, int(max_hp))
    return min(max_hp, max(PLAYER_MIN_HEAL_AMOUNT, round(max_hp * PLAYER_HEAL_PERCENT)))


STATUS_EFFECT_DEFINITIONS = {
    "burn": ("burn", "Thiêu đốt", "debuff"),
    "thiêu đốt": ("burn", "Thiêu đốt", "debuff"),
    "defend": ("defend", "Phòng thủ", "buff"),
    "phòng thủ": ("defend", "Phòng thủ", "buff"),
    "weaken": ("weaken", "Suy yếu", "debuff"),
    "suy yếu": ("weaken", "Suy yếu", "debuff"),
    "sloth_slow": ("weaken", "Suy yếu", "debuff"),
    "rage": ("rage", "Cuồng nộ", "buff"),
    "cuồng nộ": ("rage", "Cuồng nộ", "buff"),
    "wrath": ("rage", "Cuồng nộ", "buff"),
    "shield": ("shield", "Khiên", "buff"),
    "betrayal_mark": ("betrayal_mark", "Ấn Ký", "debuff"),
    "envy_mirror": ("envy_mirror", "Phản Chiếu", "buff"),
}


def normalize_status_effects(fighter: dict) -> list[dict]:
    """Đồng bộ status_effects chuẩn với các trường trạng thái runtime legacy."""
    normalized = {}

    for raw_effect in fighter.get("status_effects", []) or []:
        if not isinstance(raw_effect, dict):
            continue

        raw_id = str(raw_effect.get("id", "")).strip().lower()
        definition = STATUS_EFFECT_DEFINITIONS.get(raw_id)
        if definition is not None:
            effect_id, label, kind = definition
        else:
            effect_id = raw_id or "unknown"
            label = str(raw_effect.get("label", effect_id)).strip() or effect_id
            kind = raw_effect.get("kind")
            kind = kind if kind in ("buff", "debuff") else "debuff"

        # Các trạng thái chuẩn được tái tạo hoàn toàn từ trường runtime bên dưới.
        if effect_id in {
            "burn",
            "defend",
            "weaken",
            "rage",
            "shield",
            "betrayal_mark",
            "envy_mirror",
        }:
            continue

        try:
            remaining_turns = max(0, int(raw_effect.get("remaining_turns", 0)))
        except (TypeError, ValueError):
            remaining_turns = 0

        normalized[effect_id] = {
            "id": effect_id,
            "label": label,
            "kind": kind,
            "remaining_turns": remaining_turns,
        }

    burn_turns = max(0, int(fighter.get("burn_turns", 0) or 0))
    if burn_turns > 0:
        normalized["burn"] = {
            "id": "burn",
            "label": "Thiêu đốt",
            "kind": "debuff",
            "remaining_turns": burn_turns,
        }

    if bool(fighter.get("is_defending", False)):
        normalized["defend"] = {
            "id": "defend",
            "label": "Phòng thủ",
            "kind": "buff",
            "remaining_turns": 1,
        }

    weaken_turns = max(0, int(fighter.get("sloth_slow_turns", 0) or 0))
    if weaken_turns > 0:
        normalized["weaken"] = {
            "id": "weaken",
            "label": "Suy yếu",
            "kind": "debuff",
            "remaining_turns": weaken_turns,
        }

    rage = max(0, int(fighter.get("rage", 0) or 0))
    if rage > 0:
        normalized["rage"] = {
            "id": "rage",
            "label": "Cuồng nộ",
            "kind": "buff",
            "remaining_turns": 0,
            "value": rage,
            "max_value": max(1, int(fighter.get("max_rage", 100) or 100)),
        }

    shield = max(0, int(fighter.get("shield", 0) or 0))
    if shield > 0:
        normalized["shield"] = {
            "id": "shield",
            "label": "Khiên",
            "kind": "buff",
            "remaining_turns": 0,
            "value": shield,
        }

    for field, effect_id, label, kind in (
        ("betrayal_mark_turns", "betrayal_mark", "Ấn Ký", "debuff"),
        ("envy_mirror_turns", "envy_mirror", "Phản Chiếu", "buff"),
    ):
        remaining_turns = max(0, int(fighter.get(field, 0) or 0))
        if remaining_turns > 0:
            normalized[effect_id] = {
                "id": effect_id,
                "label": label,
                "kind": kind,
                "remaining_turns": remaining_turns,
            }

    normalized_effects = list(normalized.values())
    fighter["status_effects"] = normalized_effects
    return normalized_effects


def sync_battle_status_effects(battle: dict) -> None:
    normalize_status_effects(battle["player"])
    normalize_status_effects(battle["bot"])


def calculate_boss_turns_until_skill(bot: dict) -> Optional[int]:
    """Return turns until the next third bot turn, if this boss can use its skill.

    ``turn_count`` tracks completed bot turns, so an exact multiple of three
    means the skill turn just passed and the next one is three turns away.
    """
    if not bot.get("is_boss", False):
        return None

    # Phẫn Nộ đầy Nộ sẽ tự bùng nổ chiêu ở lượt kế, kể cả khi hết MP
    from services.boss_sins import should_trigger_wrath_burst

    if should_trigger_wrath_burst(bot):
        return 1

    try:
        current_mp = int(bot.get("mp", 0))
        skill_mp_cost = int(bot.get("skill_mp_cost", DEFAULT_SKILL_MP_COST))
        turn_count = max(0, int(bot.get("turn_count", 0)))
    except (TypeError, ValueError):
        return None

    if current_mp < skill_mp_cost:
        return None

    return 3 - (turn_count % 3)


def _create_initial_run_stats() -> dict:
    return {
        "total_damage_dealt": 0,
        "total_damage_taken": 0,
        "total_hp_healed": 0,
        "bosses_defeated": 0,
        "total_turns": 0,
    }


def _ensure_run_stats(battle: dict) -> dict:
    run_stats = battle.get("run_stats")
    if not isinstance(run_stats, dict):
        run_stats = _create_initial_run_stats()
        battle["run_stats"] = run_stats
    else:
        for key, default_value in _create_initial_run_stats().items():
            run_stats.setdefault(key, default_value)
    battle.setdefault("highest_stage_cleared", 0)
    battle.setdefault("leaderboard_submitted", False)
    return run_stats


def _record_turn_run_stats(
    battle: dict,
    combat_events: list[dict],
    *,
    stage_cleared: bool = False,
    boss_defeated: bool = False,
) -> None:
    """Cập nhật thống kê chuẩn phía server sau mỗi lượt đánh từ danh sách combat_events."""
    run_stats = _ensure_run_stats(battle)
    run_stats["total_turns"] += 1

    for event in combat_events:
        target = event.get("target")
        event_type = event.get("type")
        amount = int(event.get("amount", 0))

        if target == "bot":
            if event_type in ("damage", "burn", "recoil") and amount > 0:
                run_stats["total_damage_dealt"] += amount
            elif event_type == "shield" and amount < 0:
                # Sát thương bị khiên Boss Tham Lam hấp thụ vẫn tính là sát thương người chơi gây ra
                run_stats["total_damage_dealt"] += -amount
        elif target == "player":
            if event_type in ("damage", "burn", "recoil") and amount > 0:
                run_stats["total_damage_taken"] += amount
            elif event_type == "heal" and amount > 0:
                run_stats["total_hp_healed"] += amount

    if stage_cleared:
        cleared_stage = max(1, int(battle.get("stage", 1)))
        battle["highest_stage_cleared"] = max(
            int(battle.get("highest_stage_cleared", 0)),
            cleared_stage,
        )
        if boss_defeated:
            run_stats["bosses_defeated"] += 1


def build_battle_response(battle: dict, **extra_fields) -> dict:
    if "heal_amount" not in extra_fields:
        player = battle.get("player") or {}
        if "max_hp" in player:
            extra_fields["heal_amount"] = calculate_player_heal_amount(
                int(player.get("max_hp", 0))
            )
    run_stats = _ensure_run_stats(battle)
    response = {
        **battle,
        **extra_fields,
        "boss_turns_until_skill": calculate_boss_turns_until_skill(battle["bot"]),
        "highest_stage_cleared": int(battle.get("highest_stage_cleared", 0)),
        "run_stats": dict(run_stats),
    }
    response.pop("last_accessed_at", None)
    response.pop("leaderboard_submitted", None)
    if "events" in response:
        # Đòn của Bot vẫn diễn ra khi phòng thủ làm sát thương về 0.
        response["events"] = [
            event
            for event in response["events"]
            if event["amount"] != 0
            or (event["phase"] == "bot" and event["type"] == "damage")
        ]
    # Ngọc Giảm MP Skill: trả về MP kỹ năng thực tế để nút Kỹ năng sáng đúng ngưỡng.
    # Chỉ sửa bản sao gửi cho client, giữ nguyên chỉ số gốc trong phiên đấu.
    player = battle.get("player") or {}
    base_cost = player.get("skill_mp_cost")
    if base_cost is not None:
        effective_cost = get_effective_skill_mp_cost(player, base_cost)
        if effective_cost != base_cost:
            response["player"] = {**player, "skill_mp_cost": effective_cost}
    return response


def _calculate_win_reward(battle: dict, player: dict) -> dict:
    reward = calculate_stage_reward(
        stage=battle.get("stage", 1),
        player_hp=player["hp"],
        player_max_hp=player["max_hp"],
        difficulty=battle.get("difficulty", "normal"),
    )
    if reward["is_boss"]:
        reward["relic_choices"] = roll_boss_relics(player.get("relics", []))
    return reward


def create_initial_fighter(character_type: str, name: str) -> dict:
    # Khởi tạo chỉ số cơ bản theo lớp nhân vật
    if character_type == "archer":
        return {
            "name": name,
            "character_type": "archer",
            "relics": [],
            "status_effects": [],
            "is_defending": False,
            "burn_damage": 0,
            "burn_turns": 0,
            "sloth_slow_turns": 0,
            "rage": 0,
            "max_rage": 100,
            "hp": 100,
            "max_hp": 100,
            "potions": 1,
            "atk": 22,
            "def_": 4,
            "mp": 60,
            "max_mp": 60,
            "skill_mp_cost": 25,
            "skill_level": 1,
        }
    elif character_type == "mage":
        return {
            "name": name,
            "character_type": "mage",
            "relics": [],
            "status_effects": [],
            "is_defending": False,
            "burn_damage": 0,
            "burn_turns": 0,
            "sloth_slow_turns": 0,
            "rage": 0,
            "max_rage": 100,
            "hp": 85,
            "max_hp": 85,
            "potions": 1,
            "atk": 25,
            "def_": 3,
            "mp": 100,
            "max_mp": 100,
            "skill_mp_cost": 30,
            "skill_level": 1,
        }
    else:  # mặc định là warrior
        return {
            "name": name,
            "character_type": "warrior",
            "relics": [],
            "status_effects": [],
            "is_defending": False,
            "burn_damage": 0,
            "burn_turns": 0,
            "sloth_slow_turns": 0,
            "rage": 0,
            "max_rage": 100,
            "hp": 120,
            "max_hp": 120,
            "potions": 1,
            "atk": 18,
            "def_": 8,
            "mp": 50,
            "max_mp": 50,
            "skill_mp_cost": 25,
            "skill_level": 1,
        }


@lru_cache(maxsize=1)
def _load_characters(characters_file: Path) -> list[dict]:
    if not characters_file.exists():
        raise BattleError(
            f"Không tìm thấy file dữ liệu tại: {characters_file}",
            status_code=404,
        )

    try:
        with open(characters_file, "r", encoding="utf-8") as file:
            return json.load(file)
    except Exception as error:
        raise BattleError(
            f"Lỗi cấu trúc file characters.json: {str(error)}",
            status_code=500,
        )


def load_character_config(character_type: str) -> dict:
    characters = _load_characters(CHARACTERS_FILE.resolve())
    characters = deepcopy(characters)
    selected = next(
        (character for character in characters if character.get("id") == character_type),
        None,
    )
    if not selected:
        raise BattleError(
            f"Character type '{character_type}' không hợp lệ! Vui lòng chọn warrior, archer hoặc mage.",
            status_code=400,
        )
    return selected


load_character_config.cache_clear = _load_characters.cache_clear


def _acquire_battle_lock(battle_id: str) -> threading.Lock:
    with _SESSIONS_META_LOCK:
        lock = BATTLE_LOCKS.get(battle_id)
        if lock is None:
            lock = threading.Lock()
            BATTLE_LOCKS[battle_id] = lock
        _BATTLE_LOCK_REFS[battle_id] = _BATTLE_LOCK_REFS.get(battle_id, 0) + 1
    lock.acquire()
    return lock


def _release_battle_lock(battle_id: str, lock: threading.Lock) -> None:
    lock.release()
    with _SESSIONS_META_LOCK:
        refs = _BATTLE_LOCK_REFS.get(battle_id, 1) - 1
        if refs > 0:
            _BATTLE_LOCK_REFS[battle_id] = refs
        else:
            _BATTLE_LOCK_REFS.pop(battle_id, None)
            if BATTLE_LOCKS.get(battle_id) is lock:
                BATTLE_LOCKS.pop(battle_id, None)


@contextmanager
def lock_battle_session(battle_id: str):
    """Khóa độc quyền phiên đấu theo battle_id để đọc/cập nhật an toàn đa luồng."""
    lock = _acquire_battle_lock(battle_id)
    try:
        with _SESSIONS_META_LOCK:
            battle = BATTLE_SESSIONS.get(battle_id)
        if battle is not None:
            _touch_battle_session(battle)
        yield battle
    finally:
        _release_battle_lock(battle_id, lock)


def _touch_battle_session(battle: dict) -> None:
    battle["last_accessed_at"] = time.time()


def _cleanup_stale_sessions(now: float | None = None) -> None:
    current_time = time.time() if now is None else now
    with _SESSIONS_META_LOCK:
        stale_ids = [
            battle_id
            for battle_id, battle in BATTLE_SESSIONS.items()
            if current_time - float(battle.get("last_accessed_at", 0)) > SESSION_TTL_SECONDS
        ]
        for battle_id in stale_ids:
            if _BATTLE_LOCK_REFS.get(battle_id, 0) == 0:
                BATTLE_SESSIONS.pop(battle_id, None)
                BATTLE_LOCKS.pop(battle_id, None)

        overflow_count = len(BATTLE_SESSIONS) - MAX_SESSIONS
        if overflow_count > 0:
            removable_ids = [
                battle_id
                for battle_id in BATTLE_SESSIONS
                if _BATTLE_LOCK_REFS.get(battle_id, 0) == 0
            ]
            oldest_ids = sorted(
                removable_ids,
                key=lambda battle_id: float(
                    BATTLE_SESSIONS[battle_id].get("last_accessed_at", 0)
                ),
            )[:overflow_count]
            for battle_id in oldest_ids:
                if _BATTLE_LOCK_REFS.get(battle_id, 0) == 0:
                    BATTLE_SESSIONS.pop(battle_id, None)
                    BATTLE_LOCKS.pop(battle_id, None)


def create_enemy_for_stage(
    stage: int,
    difficulty: Difficulty = "normal",
    previous_enemy_id: Optional[str] = None,
) -> dict:
    """Sinh dữ liệu Quái thường ngẫu nhiên / Boss từ stage_generator và gắn trường chiến đấu mặc định."""
    if stage >= 1 and stage % BOSS_STAGE_INTERVAL != 0:
        enemy = generate_normal_enemy_for_stage(
            stage,
            previous_enemy_id=previous_enemy_id,
            difficulty=difficulty,
        )
    else:
        enemy = generate_enemy(stage, difficulty)
    enemy.setdefault("skill_mp_cost", 25)
    enemy.setdefault("skill_level", 1)
    enemy.setdefault("turn_count", 0)
    from services.boss_sins import init_boss_sin_combat_state

    init_boss_sin_combat_state(enemy)
    enemy.setdefault("status_effects", [])
    enemy.setdefault("is_defending", False)
    enemy.setdefault("burn_damage", 0)
    enemy.setdefault("burn_turns", 0)
    enemy.setdefault("sloth_slow_turns", 0)
    normalize_status_effects(enemy)
    return enemy


def start_new_battle(
    request: StartBattleRequest,
    selected_character: Optional[dict] = None,
) -> dict:
    if selected_character is None:
        selected_character = load_character_config(request.character_type)
    battle_id = str(uuid.uuid4())
    stats = selected_character.get("stats", {})
    skill = selected_character.get("skill", {})
    player_data = create_initial_fighter(
        request.character_type,
        f"{request.player_name} ({selected_character.get('name', 'Chiến binh')})",
    )
    player_data.update(
        {
            "hp": stats.get("hp", player_data["hp"]),
            "max_hp": stats.get("max_hp", player_data["max_hp"]),
            "potions": stats.get("potions", player_data["potions"]),
            "atk": stats.get("atk", player_data["atk"]),
            "def_": stats.get("def_", stats.get("def", player_data["def_"])),
            "mp": stats.get("mp", player_data["mp"]),
            "max_mp": stats.get("max_mp", player_data["max_mp"]),
            "skill_mp_cost": skill.get("mp_cost", player_data["skill_mp_cost"]),
        }
    )
    bot_data = create_enemy_for_stage(1, request.difficulty)

    battle_state = {
        "battle_id": battle_id,
        "status": "ongoing",
        "player": player_data,
        "bot": bot_data,
        "turn": "player",
        "stage": 1,
        "difficulty": request.difficulty,
        "last_normal_enemy_id": bot_data.get("enemy_id"),
        "highest_stage_cleared": 0,
        "run_stats": _create_initial_run_stats(),
        "leaderboard_submitted": False,
        "last_accessed_at": time.time(),
    }

    with _SESSIONS_META_LOCK:
        BATTLE_SESSIONS[battle_id] = battle_state
    _cleanup_stale_sessions()
    # Trả về CHÍNH đối tượng đang lưu trong BATTLE_SESSIONS (không phải bản sao),
    # để sửa status/stage/reward trên kết quả trả về cũng sửa luôn phiên đấu.
    # Khi cần trả JSON cho client thì tầng router gọi build_battle_response().
    return battle_state


def calculate_damage(attacker_atk: int, defender_def_: int) -> int:
    """Giảm sát thương theo tỷ lệ DEF, kèm biến thiên ngẫu nhiên ±10%."""
    atk = max(1, int(attacker_atk))
    def_ = max(0, int(defender_def_))
    base_damage = atk * DEFENSE_DAMAGE_SCALING_K / (DEFENSE_DAMAGE_SCALING_K + def_)
    multiplier = random.uniform(0.9, 1.1)
    return max(1, round(base_damage * multiplier))


def apply_damage_multiplier(damage: int, multiplier: float) -> int:
    """Nhân sát thương với hệ số (VD: phòng thủ giảm 50%) nhưng đòn đã trúng luôn gây tối thiểu 1 sát thương."""
    if damage <= 0:
        return 0
    return max(1, int(damage * multiplier))


class BattleError(Exception):
    """Lỗi khi xử lý trận đấu, kèm mã HTTP để router trả về cho client."""

    def __init__(self, message: str, status_code: int = 400):
        super().__init__(message)
        self.message = message
        self.status_code = status_code


def handle_defend(player: dict, bot: dict) -> list[str]:
    """Recover up to 20 MP, then take the bot's counterattack at half damage."""
    turn_state = {"turn": 1, "player": player, "bot": bot, "logs": [], "error": None}
    handle_defend_action(turn_state)
    bot_result = _execute_bot_turn(bot, player, damage_multiplier=0.5)
    player["is_defending"] = False
    normalize_status_effects(player)
    return [*(entry["message"] for entry in turn_state["logs"]), bot_result["message"]]


def _execute_bot_turn(
    bot: dict, player: dict, damage_multiplier: float = 1.0
) -> dict:
    # Import tại đây để tránh vòng lặp import (bot_logic cũng import battle_engine)
    from services.boss_sins import (
        apply_boss_skill_effect,
        apply_boss_turn_end_passive,
        apply_boss_turn_start_passive,
        does_skill_pierce_defense,
        get_boss_damage_multiplier,
        get_boss_skill_damage_multiplier,
        get_boss_skill_name,
        get_effective_target_def,
        should_trigger_wrath_burst,
    )
    from services.bot_logic import bot_take_turn

    bot["turn_count"] = bot.get("turn_count", 0) + 1
    boss_dmg_mult = get_boss_damage_multiplier(bot)
    effective_multiplier = damage_multiplier * boss_dmg_mult

    shield_before_start = int(bot.get("shield", 0))
    start_passive_msg = apply_boss_turn_start_passive(bot, player)
    bot_result_events: list[dict] = []
    shield_after_start = int(bot.get("shield", 0))
    if shield_after_start > shield_before_start:
        bot_result_events.append({
            "phase": "bot",
            "target": "bot",
            "type": "shield",
            "amount": shield_after_start - shield_before_start,
            "is_crit": False,
        })
    is_wrath_burst = (
        bot.get("hp", 0) > 0
        and player.get("hp", 0) > 0
        and should_trigger_wrath_burst(bot)
    )

    if is_wrath_burst:
        bot_result = {
            "action": "skill",
            "damage": 0,
            "message": f'{bot["name"]} đầy Nộ, tự động bùng nổ kỹ năng!',
        }
    else:
        bot_result = bot_take_turn(bot, player, damage_multiplier=effective_multiplier)

    action = bot_result["action"]

    if action == "attack":
        damage = bot_result.get("damage", 0)
        crit_damage, is_crit, crit_msg = apply_normal_enemy_crit_passive(bot, damage)
        if is_crit:
            extra_damage = crit_damage - damage
            player["hp"] = max(0, player["hp"] - extra_damage)
            damage = crit_damage
            bot_result["damage"] = damage
            bot_result["is_crit"] = True
            bot_result["message"] = (
                f'{bot["name"]} đánh thường, gây {damage} sát thương. {crit_msg}'
            )

        bot_result_events.append({
            "phase": "bot",
            "target": "player",
            "type": "damage",
            "amount": damage,
            "is_crit": bool(bot_result.get("is_crit", False)),
        })
        normal_passive_result = apply_normal_enemy_on_hit_passive(bot, player, damage)
        if normal_passive_result["passive_type"] is not None:
            bot_result["normal_passive"] = normal_passive_result
        normal_hp_healed = int(normal_passive_result.get("hp_healed", 0) or 0)
        if normal_hp_healed > 0:
            bot_result_events.append({
                "phase": "bot",
                "target": "bot",
                "type": "heal",
                "amount": normal_hp_healed,
                "is_crit": False,
            })
        if normal_passive_result["effect_message"]:
            bot_result["message"] = (
                f'{bot_result["message"]} {normal_passive_result["effect_message"]}'
            )
    elif action == "heal":
        heal_percent = BOSS_HEAL_PERCENT if bot.get("is_boss", False) else NORMAL_BOT_HEAL_PERCENT
        heal_amount = max(1, round(bot["max_hp"] * heal_percent))
        hp_recovered = min(heal_amount, bot["max_hp"] - bot["hp"])
        bot["hp"] += hp_recovered
        bot["potions"] -= 1
        bot_result["message"] = (
            f'{bot["name"]} dùng bình máu, hồi {hp_recovered} HP '
            f'({bot["potions"]} bình còn lại).'
        )
        if hp_recovered > 0:
            bot_result_events.append({
                "phase": "bot",
                "target": "bot",
                "type": "heal",
                "amount": hp_recovered,
                "is_crit": False,
            })
    elif action == "skill":
        mp_cost = 0 if is_wrath_burst else bot["skill_mp_cost"]
        bot["mp"] = max(0, bot["mp"] - mp_cost)
        if mp_cost > 0:
            bot_result_events.append({
                "phase": "bot",
                "target": "bot",
                "type": "mp",
                "amount": -mp_cost,
                "is_crit": False,
            })

        skill_mult = get_boss_skill_damage_multiplier(bot, BOT_SKILL_DAMAGE_MULTIPLIER)
        skill_atk = int(bot["atk"] * skill_mult)
        target_def = get_effective_target_def(bot, player["def_"], is_skill=True)
        damage = calculate_damage(skill_atk, target_def)
        skill_multiplier = effective_multiplier
        if player.get("is_defending", False) and does_skill_pierce_defense(bot):
            # Áp Lực Trì Trệ xóa buff phòng thủ trước khi tính sát thương: bỏ mức giảm 50%
            skill_multiplier = boss_dmg_mult
        damage = apply_damage_multiplier(damage, skill_multiplier)
        damage, is_crit, crit_msg = apply_normal_enemy_crit_passive(bot, damage)
        player["hp"] = max(0, player["hp"] - damage)
        bot_result["damage"] = damage
        if is_crit:
            bot_result["is_crit"] = True

        effect_result = apply_boss_skill_effect(bot, player, damage)
        bot_result["sin_effect"] = effect_result
        bot_result_events.append({
            "phase": "bot",
            "target": "player",
            "type": "damage",
            "amount": damage,
            "is_crit": bool(bot_result.get("is_crit", False)),
        })
        mp_stolen = int(effect_result.get("mp_stolen", 0) or 0)
        if mp_stolen > 0:
            bot_result_events.append({
                "phase": "bot",
                "target": "player",
                "type": "mp",
                "amount": -mp_stolen,
                "is_crit": False,
            })
        shield_gained = int(effect_result.get("shield_gained", 0) or 0)
        if shield_gained > 0:
            bot_result_events.append({
                "phase": "bot",
                "target": "bot",
                "type": "shield",
                "amount": shield_gained,
                "is_crit": False,
            })
        hp_healed = int(effect_result.get("hp_healed", 0) or 0)
        if hp_healed > 0:
            bot_result_events.append({
                "phase": "bot",
                "target": "bot",
                "type": "heal",
                "amount": hp_healed,
                "is_crit": False,
            })

        normal_passive_result = apply_normal_enemy_on_hit_passive(bot, player, damage)
        if normal_passive_result["passive_type"] is not None:
            bot_result["normal_passive"] = normal_passive_result
        normal_hp_healed = int(normal_passive_result.get("hp_healed", 0) or 0)
        if normal_hp_healed > 0:
            bot_result_events.append({
                "phase": "bot",
                "target": "bot",
                "type": "heal",
                "amount": normal_hp_healed,
                "is_crit": False,
            })

        skill_name = get_boss_skill_name(bot)
        skill_label = f" [{skill_name}]" if skill_name else ""

        if is_wrath_burst:
            message = f'{bot["name"]} đầy Nộ tung kỹ năng{skill_label}, gây {damage} sát thương!'
        else:
            message = (
                f'{bot["name"]} dùng kỹ năng{skill_label}, gây {damage} sát thương '
                f'và tiêu hao {mp_cost} MP.'
            )
        if crit_msg:
            message += f" {crit_msg}"
        if effect_result["effect_message"]:
            message += f' {effect_result["effect_message"]}'
        if normal_passive_result["effect_message"]:
            message += f' {normal_passive_result["effect_message"]}'
        bot_result["message"] = message
    elif action == "defend":
        bot["is_defending"] = True
        normalize_status_effects(bot)
        bot_result["message"] = (
            f'{bot["name"]} phòng thủ, giảm 50% sát thương từ đòn đánh kế tiếp.'
        )
        bot_result_events.append({
            "phase": "bot",
            "target": "bot",
            "type": "defend",
            "amount": 50,
            "is_crit": False,
        })

    # Giáp Gai: phản lại một phần sát thương người chơi vừa nhận
    if action in ("attack", "skill"):
        reflect_damage = calculate_damage_reflect(player, bot_result.get("damage", 0))
        if reflect_damage > 0:
            bot["hp"] = max(0, bot["hp"] - reflect_damage)
            bot_result["reflect_damage"] = reflect_damage
            bot_result["message"] = (
                f'{bot_result["message"]} Giáp Gai phản lại {reflect_damage} sát thương '
                f'lên {bot["name"]}!'
            )
            bot_result_events.append({
                "phase": "bot",
                "target": "bot",
                "type": "recoil",
                "amount": reflect_damage,
                "is_crit": False,
            })

    end_notes = []
    if action != "none" and bot.get("hp", 0) > 0:
        end_passive_msg = apply_boss_turn_end_passive(bot)
        if end_passive_msg:
            end_notes.append(end_passive_msg)

    message_parts = []
    bot_name = bot.get("name", "")
    if start_passive_msg:
        if bot_name and not start_passive_msg.startswith(bot_name):
            message_parts.append(f"{bot_name}: {start_passive_msg}")
        else:
            message_parts.append(start_passive_msg)
    if bot_result.get("message"):
        message_parts.append(bot_result["message"])
    if end_notes:
        message_parts.extend(end_notes)
    bot_result["message"] = " ".join(message_parts)

    bot_result["events"] = bot_result_events
    return bot_result


def _apply_damage_to_bot(
    bot: dict,
    raw_damage: int,
    events: Optional[list[dict]] = None,
    *,
    is_crit: bool = False,
) -> tuple[int, str]:
    """Áp dụng sát thương lên bot (tính phòng thủ, khiên Tham Lam và tích Nộ Phẫn Nộ)."""
    from services.boss_sins import absorb_damage_with_boss_shield, add_wrath_rage

    damage = raw_damage
    bot_was_defending = bot.get("is_defending", False)
    if bot_was_defending:
        damage = apply_damage_multiplier(damage, BOT_DEFEND_DAMAGE_MULTIPLIER)
        bot["is_defending"] = False
        normalize_status_effects(bot)

    hp_damage, shield_absorbed = absorb_damage_with_boss_shield(bot, damage)
    bot["hp"] = max(0, bot.get("hp", 0) - hp_damage)
    if hp_damage > 0:
        add_wrath_rage(bot, hp_damage)
    normalize_status_effects(bot)

    notes = []
    if bot_was_defending:
        notes.append(" Bot đã giảm 50% sát thương nhờ phòng thủ.")
    if shield_absorbed > 0:
        notes.append(f" Khiên của Boss đã chặn {shield_absorbed} sát thương.")
        if events is not None:
            events.append({
                "phase": "player",
                "target": "bot",
                "type": "shield",
                "amount": -shield_absorbed,
                "is_crit": False,
            })
    if events is not None and hp_damage > 0:
        events.append({
            "phase": "player",
            "target": "bot",
            "type": "damage",
            "amount": hp_damage,
            "is_crit": is_crit,
        })
    return damage, "".join(notes)


def _roll_player_crit(
    player: dict, bot: dict, raw_damage: int, base_crit_chance: float = 0.0
) -> tuple[int, bool, bool]:
    """Tung chí mạng cho người chơi (tỷ lệ gốc + Bùa Chí Mạng).

    Trả về (sát thương, có chí mạng không, chí mạng có bị Boss Lười Biếng vô hiệu hóa không).
    """
    from services.boss_sins import is_crit_nullified_by_boss

    crit_chance = min(
        ARCHER_MAX_CRIT_CHANCE, base_crit_chance + get_critical_chance_bonus(player)
    )
    if crit_chance <= 0:
        return raw_damage, False, False
    if is_crit_nullified_by_boss(bot):
        return raw_damage, False, True
    if random.random() < crit_chance:
        return round(raw_damage * ARCHER_CRIT_DAMAGE_MULTIPLIER), True, False
    return raw_damage, False, False


def _apply_player_lifesteal(player: dict, damage_dealt: int) -> tuple[int, str]:
    """Nhẫn Hút Máu: hồi HP theo sát thương gây ra (không vượt max_hp)."""
    lifesteal = calculate_lifesteal(player, damage_dealt)
    if lifesteal <= 0:
        return 0, ""
    max_hp = player.get("max_hp", player.get("hp", 0))
    healed = min(lifesteal, max(0, max_hp - player.get("hp", 0)))
    if healed <= 0:
        return 0, ""
    player["hp"] = player.get("hp", 0) + healed
    return healed, f" Nhẫn Hút Máu hồi {healed} HP."


def _handle_attack_action(battle_state: dict) -> dict:
    """Thực hiện đánh thường của người chơi và ghi log chuẩn hóa."""
    from services.boss_sins import (
        apply_lust_betrayal_recoil,
        apply_sloth_slow_to_player_damage,
    )

    player = battle_state["player"]
    bot = battle_state["bot"]
    events = battle_state.setdefault("events", [])

    target_def = apply_armor_penetration(player, bot["def_"])
    raw_damage = calculate_damage(player["atk"], target_def)
    raw_damage, slow_message = apply_sloth_slow_to_player_damage(player, raw_damage)
    raw_damage, is_crit, crit_nullified = _roll_player_crit(player, bot, raw_damage)
    damage, defend_message = _apply_damage_to_bot(bot, raw_damage, events, is_crit=is_crit)
    lifesteal_healed, lifesteal_message = _apply_player_lifesteal(player, damage)
    recoil_damage, recoil_message = apply_lust_betrayal_recoil(player, damage)

    effects = [{"type": "damage", "target": "bot", "amount": damage}]
    crit_message = ""
    if is_crit:
        crit_message = " Đòn đánh chí mạng!"
        effects.append({"type": "crit", "target": "bot", "amount": damage})
    elif crit_nullified:
        crit_message = f' Chậm Lại Đi của {bot["name"]} vô hiệu hóa chí mạng!'
    if lifesteal_healed > 0:
        effects.append({"type": "heal", "target": "player", "amount": lifesteal_healed})
        events.append({
            "phase": "player",
            "target": "player",
            "type": "heal",
            "amount": lifesteal_healed,
            "is_crit": False,
        })
    if recoil_damage > 0:
        effects.append({"type": "recoil", "target": "player", "amount": recoil_damage})
        events.append({
            "phase": "player",
            "target": "player",
            "type": "recoil",
            "amount": recoil_damage,
            "is_crit": False,
        })

    # Đánh thường hồi nhẹ MP (không vượt max_mp) để có đường tích MP ngoài phòng thủ
    current_mp = player.get("mp", 0)
    max_mp = player.get("max_mp", 50)
    mp_recovered = min(PLAYER_ATTACK_MP_RECOVERY, max(0, max_mp - current_mp))
    player["mp"] = current_mp + mp_recovered
    mp_message = ""
    if mp_recovered > 0:
        events.append({
            "phase": "player",
            "target": "player",
            "type": "mp",
            "amount": mp_recovered,
            "is_crit": False,
        })
        mp_message = f" Hồi {mp_recovered} MP."

    new_log = {
        "turn": battle_state.get("turn", 1),
        "actor": "player",
        "action": "attack",
        "message": (
            f'{player["name"]} đánh thường, gây {damage} sát thương.'
            f"{slow_message}{defend_message}{crit_message}"
            f"{lifesteal_message}{recoil_message}{mp_message}"
        ),
        "effects": effects,
    }

    battle_state.setdefault("logs", []).append(new_log)
    battle_state["error"] = None
    return battle_state


def handle_defend_action(battle_state: dict) -> dict:
    """Phòng thủ: hồi tối đa 20 MP (không vượt max_mp) và bật giảm 50% sát thương lượt này."""
    player = battle_state["player"]

    current_mp = player.get("mp", 0)
    max_mp = player.get("max_mp", 50)
    mp_recovered = min(PLAYER_DEFEND_MP_RECOVERY, max(0, max_mp - current_mp))
    player["mp"] = current_mp + mp_recovered

    # Đánh dấu trạng thái phòng thủ cho lượt này (giảm 50% sát thương nhận)
    player["is_defending"] = True
    normalize_status_effects(player)

    battle_state.setdefault("events", []).append({
        "phase": "player",
        "target": "player",
        "type": "defend",
        "amount": 50,
        "is_crit": False,
    })
    if mp_recovered > 0:
        battle_state["events"].append({
            "phase": "player",
            "target": "player",
            "type": "mp",
            "amount": mp_recovered,
            "is_crit": False,
        })

    new_log = {
        "turn": battle_state.get("turn", 1),
        "actor": "player",
        "action": "defend",
        "message": f"{player['name']} thực hiện phòng thủ, hồi {mp_recovered} MP và sẵn sàng giảm 50% sát thương nhận vào!",
        "effects": [
            {"type": "mana_recovery", "target": "player", "amount": mp_recovered},
            {"type": "buff", "target": "player", "amount": 50},
        ],
    }

    battle_state.setdefault("logs", []).append(new_log)
    battle_state["error"] = None
    return battle_state


def _resolve_character_type(player: dict) -> str:
    """Xác định lớp nhân vật (warrior / archer / mage) từ dữ liệu player."""
    char_type = player.get("character_type")
    if char_type in ("warrior", "archer", "mage"):
        return char_type

    name_lower = str(player.get("name", "")).lower()
    if "archer" in name_lower or "cung thủ" in name_lower:
        return "archer"
    if "mage" in name_lower or "pháp sư" in name_lower or player.get("skill_mp_cost") == 30:
        return "mage"
    return "warrior"


def calculate_skill_multiplier(character_type: str, skill_level: int = 1) -> float:
    """Tính hệ số sát thương kỹ năng theo lớp nhân vật và cấp độ L (Lv.1, 2, 3, ...)."""
    level = max(1, int(skill_level))
    base_multipliers = {
        "warrior": WARRIOR_SKILL_BASE_MULTIPLIER,
        "archer": ARCHER_SKILL_BASE_MULTIPLIER,
        "mage": MAGE_SKILL_BASE_MULTIPLIER,
    }
    base = base_multipliers.get(character_type, PLAYER_SKILL_DAMAGE_MULTIPLIER)
    return round(base + SKILL_LEVEL_BONUS_PER_LEVEL * (level - 1), 4)


def apply_burn_effect(target: dict) -> Optional[dict]:
    """Áp dụng sát thương thiêu đốt theo lượt; đi qua khiên Tham Lam và tích Nộ Phẫn Nộ như mọi sát thương khác."""
    from services.boss_sins import absorb_damage_with_boss_shield, add_wrath_rage

    burn_turns = int(target.get("burn_turns", 0))
    if burn_turns <= 0 or target.get("hp", 0) <= 0:
        return None

    burn_damage = max(0, int(target.get("burn_damage", 0)))
    hp_damage, shield_absorbed = absorb_damage_with_boss_shield(target, burn_damage)
    target["hp"] = max(0, target["hp"] - hp_damage)
    if hp_damage > 0:
        add_wrath_rage(target, hp_damage)
    target["burn_turns"] = burn_turns - 1
    if target["burn_turns"] <= 0:
        target["burn_damage"] = 0
    normalize_status_effects(target)

    message = f'{target["name"]} bị thiêu đốt, mất {hp_damage} HP.'
    if shield_absorbed > 0:
        message += f" Khiên của Boss đã chặn {shield_absorbed} sát thương."
    return {
        "damage": hp_damage,
        "shield_absorbed": shield_absorbed,
        "remaining_turns": target["burn_turns"],
        "message": message,
    }


def handle_skill_action(battle_state: dict, skill_name: Optional[str] = None) -> dict:
    """Kỹ năng đặc biệt: kiểm tra đủ MP, trừ MP, tính sát thương/hiệu ứng theo cấp độ L và ghi log."""
    player = battle_state["player"]
    bot = battle_state["bot"]

    skill_costs = {
        "fireball": 25,
        "slash": 15,
        "heal": 20,
    }
    if "skill_mp_cost" in player:
        cost = player["skill_mp_cost"]
    else:
        cost = skill_costs.get(skill_name, DEFAULT_SKILL_MP_COST)

    cost = get_effective_skill_mp_cost(player, cost)

    current_mp = player.get("mp", 0)
    if current_mp < cost:
        battle_state["error"] = "NOT_ENOUGH_MP"
        return battle_state

    player["mp"] = current_mp - cost
    if cost > 0:
        battle_state.setdefault("events", []).append({
            "phase": "player",
            "target": "player",
            "type": "mp",
            "amount": -cost,
            "is_crit": False,
        })

    extra_messages = []
    extra_effects = []

    if "atk" in player:
        from services.boss_sins import (
            apply_lust_betrayal_recoil,
            apply_sloth_slow_to_player_damage,
            is_boss_immune_to_debuff,
        )

        char_type = _resolve_character_type(player)
        skill_level = max(1, int(player.get("skill_level", 1)))
        multiplier = calculate_skill_multiplier(char_type, skill_level)
        skill_atk = int(player["atk"] * multiplier)

        target_def = (
            0
            if char_type == "archer"
            else apply_armor_penetration(player, bot.get("def_", 0))
        )
        raw_damage = calculate_damage(skill_atk, target_def)
        raw_damage, slow_message = apply_sloth_slow_to_player_damage(player, raw_damage)
        if slow_message:
            extra_messages.append(slow_message)

        archer_crit_chance = 0.0
        if char_type == "archer" and skill_level >= 2:
            archer_crit_chance = ARCHER_CRIT_CHANCE_PER_LEVEL * (skill_level - 1)
        raw_damage, is_crit, crit_nullified = _roll_player_crit(
            player, bot, raw_damage, archer_crit_chance
        )
        if crit_nullified:
            extra_messages.append(
                f' Chậm Lại Đi của {bot["name"]} vô hiệu hóa chí mạng!'
            )

        damage, defend_message = _apply_damage_to_bot(
            bot,
            raw_damage,
            battle_state.setdefault("events", []),
            is_crit=is_crit,
        )
        if is_crit:
            extra_messages.append(" Đòn đánh chí mạng!")
            extra_effects.append({"type": "crit", "target": "bot", "amount": damage})

        lifesteal_healed, lifesteal_message = _apply_player_lifesteal(player, damage)
        if lifesteal_healed > 0:
            extra_messages.append(lifesteal_message)
            extra_effects.append(
                {"type": "heal", "target": "player", "amount": lifesteal_healed}
            )
            battle_state["events"].append({
                "phase": "player",
                "target": "player",
                "type": "heal",
                "amount": lifesteal_healed,
                "is_crit": False,
            })

        if char_type == "mage":
            if is_boss_immune_to_debuff(bot):
                extra_messages.append(
                    f' {bot["name"]} miễn nhiễm hiệu ứng thiêu đốt!'
                )
            else:
                burn_damage = MAGE_BURN_DAMAGE_PER_LEVEL * skill_level
                bot["burn_damage"] = burn_damage
                bot["burn_turns"] = MAGE_BURN_DURATION
                normalize_status_effects(bot)
                extra_messages.append(
                    f" Gây thiêu đốt {burn_damage} sát thương/lượt trong {MAGE_BURN_DURATION} lượt."
                )
                extra_effects.append(
                    {
                        "type": "burn",
                        "target": "bot",
                        "amount": burn_damage,
                        "turns": MAGE_BURN_DURATION,
                    }
                )
        elif char_type == "warrior" and skill_level >= 2:
            heal_percent = min(
                WARRIOR_MAX_HEAL_PERCENT,
                WARRIOR_HEAL_PER_LEVEL * skill_level,
            )
            max_hp = player.get("max_hp", player.get("hp", 0))
            heal_amount = round(max_hp * heal_percent)
            actual_healed = min(heal_amount, max(0, max_hp - player.get("hp", 0)))
            player["hp"] = player.get("hp", 0) + actual_healed
            extra_messages.append(f" Hồi phục {actual_healed} HP.")
            extra_effects.append(
                {"type": "heal", "target": "player", "amount": actual_healed}
            )
            if actual_healed > 0:
                battle_state["events"].append({
                    "phase": "player",
                    "target": "player",
                    "type": "heal",
                    "amount": actual_healed,
                    "is_crit": False,
                })

        recoil_damage, recoil_message = apply_lust_betrayal_recoil(player, damage)
        if recoil_message:
            extra_messages.append(recoil_message)
            extra_effects.append(
                {"type": "recoil", "target": "player", "amount": recoil_damage}
            )
            battle_state["events"].append({
                "phase": "player",
                "target": "player",
                "type": "recoil",
                "amount": recoil_damage,
                "is_crit": False,
            })
    else:
        skill_damages = {
            "fireball": 35,
            "slash": 25,
            "heal": 0,
        }
        damage = skill_damages.get(skill_name, 25)
        defend_message = ""
        if damage > 0:
            bot["hp"] = max(0, bot.get("hp", 0) - damage)
            battle_state.setdefault("events", []).append({
                "phase": "player",
                "target": "bot",
                "type": "damage",
                "amount": damage,
                "is_crit": False,
            })

    skill_label = f" {skill_name}" if skill_name else ""
    new_log = {
        "turn": battle_state.get("turn", 1),
        "actor": "player",
        "action": "skill",
        "message": (
            f"{player['name']} sử dụng kỹ năng{skill_label}, "
            f"gây {damage} sát thương và tiêu hao {cost} MP!{defend_message}"
            f"{''.join(extra_messages)}"
        ),
        "effects": [
            {"type": "damage", "target": "bot", "amount": damage},
            {"type": "mana_cost", "target": "player", "amount": cost},
            *extra_effects,
        ],
    }

    battle_state.setdefault("logs", []).append(new_log)
    battle_state["error"] = None
    return battle_state


def handle_heal_action(battle_state: dict) -> dict:
    """Hồi HP cho người chơi bằng bình máu, kiểm tra số bình và không vượt quá max_hp."""
    player = battle_state["player"]

    # 1. Kiểm tra số lượng bình máu còn lại
    potions = player.get("potions", 1)
    if potions <= 0:
        battle_state["error"] = "OUT_OF_POTIONS"
        return battle_state

    max_hp = player.get("max_hp", 100)
    current_hp = player.get("hp", 100)

    # 2. Nếu HP đã đầy thì không tiêu hao bình máu
    if current_hp >= max_hp:
        battle_state["error"] = "HP_ALREADY_FULL"
        return battle_state

    # 3. Hồi HP theo công thức chung của người chơi, không vượt quá max_hp
    heal_amount = calculate_player_heal_amount(max_hp)
    new_hp = min(max_hp, current_hp + heal_amount)
    actual_healed = new_hp - current_hp

    player["hp"] = new_hp
    player["potions"] = potions - 1
    battle_state.setdefault("events", []).append({
        "phase": "player",
        "target": "player",
        "type": "heal",
        "amount": actual_healed,
        "is_crit": False,
    })

    # 4. Ghi nhận log chi tiết theo chuẩn BE-0
    new_log = {
        "turn": battle_state.get("turn", 1),
        "actor": "player",
        "action": "heal",
        "message": f"{player['name']} sử dụng bình máu, hồi phục {actual_healed} HP!",
        "effects": [
            {"type": "heal", "target": "player", "amount": actual_healed},
            {"type": "item_consume", "target": "player", "amount": 1},
        ],
    }

    battle_state.setdefault("logs", []).append(new_log)
    battle_state["error"] = None
    return battle_state


PLAYER_ACTION_HANDLERS = {
    "attack": _handle_attack_action,
    "defend": handle_defend_action,
    "skill": handle_skill_action,
    "heal": handle_heal_action,
}


def _capture_combat_hud(battle: dict) -> dict:
    snapshot = {}
    for side in ("player", "bot"):
        fighter = battle[side]
        snapshot[side] = {
            "hp": fighter["hp"],
            "mp": fighter.get("mp", 0),
            "potions": fighter.get("potions", 0),
            "status_effects": normalize_status_effects(fighter.copy()),
        }
    return snapshot


PLAYER_DEBUFF_TURN_KEYS = ("betrayal_mark_turns", "sloth_slow_turns")


def _tick_idle_player_debuffs(player: dict, turns_before: dict) -> None:
    """Ấn Ký Phản Bội / Áp Lực Trì Trệ tính theo lượt: Phòng thủ và Hồi máu cũng phải trừ 1 lượt.

    Đòn đánh / Skill đã tự trừ khi debuff phát huy tác dụng nên bỏ qua để không trừ 2 lần.
    """
    changed = False
    for key, before in turns_before.items():
        if before > 0 and int(player.get(key, 0) or 0) == before:
            player[key] = before - 1
            changed = True
    if changed:
        normalize_status_effects(player)


def _process_player_action_unlocked(battle_id: str, action: str) -> dict:
    """Xử lý 1 lượt: Người chơi hành động -> kiểm tra thắng/thua -> Máy đánh trả -> kiểm tra thắng/thua."""
    battle = BATTLE_SESSIONS.get(battle_id)
    if battle is None:
        raise BattleError("Không tìm thấy trận đấu.", 404)
    _touch_battle_session(battle)
    if battle["status"] != "ongoing":
        raise BattleError("Trận đấu đã kết thúc.", 400)

    handler = PLAYER_ACTION_HANDLERS.get(action)
    if handler is None:
        raise BattleError("Hành động này chưa được hỗ trợ.", 400)

    player = battle["player"]
    bot = battle["bot"]
    sync_battle_status_effects(battle)
    turn_number = battle.get("turn_count", 0) + 1

    turn_state = {
        "battle_id": battle_id,
        "status": battle["status"],
        "turn": turn_number,
        "player": player,
        "bot": bot,
        "logs": [],
        "events": [],
        "error": None,
    }

    # 1. Thực thi hành động người chơi qua handler tương ứng
    debuff_turns_before = {
        key: int(player.get(key, 0) or 0) for key in PLAYER_DEBUFF_TURN_KEYS
    }
    handler(turn_state)
    if turn_state.get("error"):
        error_code = turn_state["error"]
        raise BattleError(ACTION_ERROR_MESSAGES.get(error_code, error_code), 400)
    _tick_idle_player_debuffs(player, debuff_turns_before)

    logs = [entry["message"] for entry in turn_state["logs"]]
    combat_events = list(turn_state.get("events", []))
    hud_phases = {"player": _capture_combat_hud(battle)}
    turn_details = {"logs": logs, "events": combat_events, "hud_phases": hud_phases}

    # 2. Nếu Máy bị hạ gục thì kết thúc luôn, Máy không được đánh trả
    #    (trừ khi Người chơi cũng gục do dội ngược: đồng quy vu tận thì Máy thắng, xử lý ở bước 2.2)
    if bot["hp"] <= 0 and player["hp"] > 0:
        bot["hp"] = 0
        battle["status"] = "player_win"
        battle["turn"] = "player"
        battle["turn_count"] = turn_number
        reward = _calculate_win_reward(battle, player)
        battle["reward"] = reward
        _record_turn_run_stats(
            battle,
            combat_events,
            stage_cleared=True,
            boss_defeated=bool(bot.get("is_boss") or reward.get("is_boss")),
        )
        logs.append(f'{bot["name"]} đã bị hạ gục. {player["name"]} chiến thắng!')
        sync_battle_status_effects(battle)
        return build_battle_response(
            battle,
            reward=reward,
            **turn_details,
        )

    # 2.2. Nếu Người chơi gục ngã do sát thương dội ngược (ví dụ Ấn Ký Phản Bội): Máy thắng,
    #      kể cả khi Máy cũng vừa gục ở đòn đó (đồng quy vu tận)
    if player["hp"] <= 0:
        player["hp"] = 0
        battle["status"] = "bot_win"
        battle["turn"] = "player"
        battle["turn_count"] = turn_number
        _record_turn_run_stats(battle, combat_events)
        logs.append(f'{player["name"]} đã bị hạ gục. {bot["name"]} chiến thắng!')
        sync_battle_status_effects(battle)
        return build_battle_response(battle, **turn_details)

    # 2.5. Xử lý sát thương thiêu đốt (nếu Máy đang bị dính hiệu ứng từ Pháp sư)
    burn_result = apply_burn_effect(bot)
    if burn_result is not None:
        logs.append(burn_result["message"])
        if burn_result["shield_absorbed"] > 0:
            combat_events.append({
                "phase": "end_turn",
                "target": "bot",
                "type": "shield",
                "amount": -burn_result["shield_absorbed"],
                "is_crit": False,
            })
        if burn_result["damage"] > 0:
            combat_events.append({
                "phase": "end_turn",
                "target": "bot",
                "type": "burn",
                "amount": burn_result["damage"],
                "is_crit": False,
            })
        if bot["hp"] <= 0:
            bot["hp"] = 0
            battle["status"] = "player_win"
            battle["turn"] = "player"
            battle["turn_count"] = turn_number
            reward = _calculate_win_reward(battle, player)
            battle["reward"] = reward
            _record_turn_run_stats(
                battle,
                combat_events,
                stage_cleared=True,
                boss_defeated=bool(bot.get("is_boss") or reward.get("is_boss")),
            )
            logs.append(f'{bot["name"]} đã bị hạ gục. {player["name"]} chiến thắng!')
            sync_battle_status_effects(battle)
            return build_battle_response(
                battle,
                reward=reward,
                **turn_details,
            )

    # 2.6. Xử lý sát thương thiêu đốt trên Người chơi (ví dụ nội tại Quỷ Lửa Nhỏ)
    player_burn_result = apply_burn_effect(player)
    if player_burn_result is not None:
        logs.append(player_burn_result["message"])
        if player_burn_result["damage"] > 0:
            combat_events.append({
                "phase": "end_turn",
                "target": "player",
                "type": "burn",
                "amount": player_burn_result["damage"],
                "is_crit": False,
            })
        if player["hp"] <= 0:
            player["hp"] = 0
            battle["status"] = "bot_win"
            battle["turn"] = "player"
            battle["turn_count"] = turn_number
            _record_turn_run_stats(battle, combat_events)
            logs.append(f'{player["name"]} đã bị hạ gục. {bot["name"]} chiến thắng!')
            sync_battle_status_effects(battle)
            return build_battle_response(battle, **turn_details)

    if burn_result is not None or player_burn_result is not None:
        hud_phases["before_bot"] = _capture_combat_hud(battle)

    # 3. Lượt Máy: áp dụng giảm 50% sát thương nếu người chơi đang phòng thủ
    damage_multiplier = (
        BOT_DEFEND_DAMAGE_MULTIPLIER if player.get("is_defending", False) else 1.0
    )

    # Giữ cờ phòng thủ trong lúc Máy hành động để Boss (Tham Lam, Lười Biếng) còn nhìn thấy
    bot_result = _execute_bot_turn(bot, player, damage_multiplier=damage_multiplier)
    combat_events.extend(bot_result.get("events", []))
    player["is_defending"] = False
    logs.append(bot_result["message"])
    hud_phases["bot"] = _capture_combat_hud(battle)

    reward = None
    if player["hp"] <= 0:
        # 4. Người chơi bị hạ gục thì Máy thắng (ưu tiên khi cả hai cùng gục)
        player["hp"] = 0
        battle["status"] = "bot_win"
        logs.append(f'{player["name"]} đã bị hạ gục. {bot["name"]} chiến thắng!')
    elif bot["hp"] <= 0:
        # 4.1. Máy gục do Giáp Gai phản đòn: Người chơi thắng và nhận thưởng
        bot["hp"] = 0
        battle["status"] = "player_win"
        reward = _calculate_win_reward(battle, player)
        battle["reward"] = reward
        logs.append(f'{bot["name"]} đã bị hạ gục. {player["name"]} chiến thắng!')
    else:
        # 4.2. Cổ vật hồi HP/MP cuối lượt khi trận còn tiếp tục
        hp_before_regeneration = int(player.get("hp", 0))
        mp_before_regeneration = int(player.get("mp", 0))
        logs.extend(apply_turn_end_regeneration(player))
        hp_regenerated = int(player.get("hp", 0)) - hp_before_regeneration
        mp_regenerated = int(player.get("mp", 0)) - mp_before_regeneration
        if hp_regenerated > 0:
            combat_events.append({
                "phase": "end_turn",
                "target": "player",
                "type": "heal",
                "amount": hp_regenerated,
                "is_crit": False,
            })
        if mp_regenerated > 0:
            combat_events.append({
                "phase": "end_turn",
                "target": "player",
                "type": "mp",
                "amount": mp_regenerated,
                "is_crit": False,
            })

    battle["turn"] = "player"
    battle["turn_count"] = turn_number
    stage_cleared = battle["status"] == "player_win"
    _record_turn_run_stats(
        battle,
        combat_events,
        stage_cleared=stage_cleared,
        boss_defeated=bool(
            stage_cleared and (bot.get("is_boss") or (reward and reward.get("is_boss")))
        ),
    )
    sync_battle_status_effects(battle)
    if reward is not None:
        turn_details["reward"] = reward
    return build_battle_response(battle, **turn_details)


def process_player_action(battle_id: str, action: str) -> dict:
    lock = _acquire_battle_lock(battle_id)
    try:
        with _SESSIONS_META_LOCK:
            battle = BATTLE_SESSIONS.get(battle_id)
        if battle is None:
            raise BattleError("Không tìm thấy trận đấu.", 404)
        _touch_battle_session(battle)
        _cleanup_stale_sessions()
        # Sao chép khi còn giữ khóa để lượt sau không sửa response trước lúc serialize
        return deepcopy(_process_player_action_unlocked(battle_id, action))
    finally:
        _release_battle_lock(battle_id, lock)


def _upgrade_battle_and_advance_unlocked(
    battle_id: str,
    hp_points: int = 0,
    atk_points: int = 0,
    def_points: int = 0,
    mp_points: int = 0,
    upgrade_skill: bool = False,
    selected_relic_id: Optional[str] = None,
) -> dict:
    """Validate điểm thưởng, cộng chỉ số/skill_level, hồi đầy HP, hồi MP phân tầng và sinh Quái cho màn n + 1."""
    battle = BATTLE_SESSIONS.get(battle_id)
    if battle is None:
        raise BattleError("Không tìm thấy trận đấu.", 404)
    _touch_battle_session(battle)
    if battle.get("status") != "player_win":
        raise BattleError("Chỉ có thể nâng cấp sau khi chiến thắng màn hiện tại.", 400)

    if any(p < 0 for p in (hp_points, atk_points, def_points, mp_points)):
        raise BattleError("Số điểm cộng không được nhỏ hơn 0.", 400)

    player = battle["player"]
    current_stage = battle.get("stage", 1)
    reward = battle.get("reward") or calculate_stage_reward(
        stage=current_stage,
        player_hp=player["hp"],
        player_max_hp=player["max_hp"],
        difficulty=battle.get("difficulty", "normal"),
    )

    if selected_relic_id is not None:
        if not reward.get("is_boss"):
            raise BattleError("Chỉ có thể chọn Cổ vật sau khi đánh bại Boss.", 400)
        relic_choices = reward.get("relic_choices", [])
        if selected_relic_id not in {relic.get("id") for relic in relic_choices}:
            raise BattleError(
                "Cổ vật đã chọn không nằm trong danh sách phần thưởng của Boss.", 400
            )
        owned_relics = player.get("relics", [])
        if selected_relic_id in owned_relics:
            raise BattleError("Bạn đã sở hữu Cổ vật này.", 400)

    total_potential_used = hp_points + atk_points + def_points + mp_points
    available_potential = reward["potential_points"]
    if total_potential_used > available_potential:
        raise BattleError(
            f"Tổng số điểm tiềm năng sử dụng ({total_potential_used}) vượt quá số điểm đang có ({available_potential}).",
            400,
        )

    available_skill = reward["skill_points"]
    if upgrade_skill and available_skill < 1:
        raise BattleError(
            "Không có điểm kỹ năng. Chỉ có thể nâng cấp kỹ năng sau khi đánh bại Boss.",
            400,
        )

    if selected_relic_id is not None:
        player.setdefault("relics", []).append(selected_relic_id)

    hp_gain = hp_points * HP_PER_POTENTIAL_POINT
    atk_gain = atk_points * ATK_PER_POTENTIAL_POINT
    def_gain = def_points * DEF_PER_POTENTIAL_POINT
    mp_gain = mp_points * MP_PER_POTENTIAL_POINT

    player["max_hp"] += hp_gain
    player["atk"] += atk_gain
    player["def_"] += def_gain
    player["max_mp"] += mp_gain

    if upgrade_skill:
        player["skill_level"] = player.get("skill_level", 1) + 1
    else:
        player.setdefault("skill_level", 1)

    # Hồi đầy HP, hồi MP phân tầng, làm mới bình máu và xóa debuff Boss/Quái khi bước sang màn mới
    from services.boss_sins import clear_player_boss_debuffs

    player["hp"] = player["max_hp"]
    mp_before_recovery = player.get("mp", 0)
    is_boss_stage = bool(reward.get("is_boss"))
    if is_boss_stage:
        # Sau màn Boss: hồi đầy 100% Max MP (tính trên Max MP mới nếu vừa cộng điểm MP)
        player["mp"] = player["max_mp"]
    else:
        # Sau màn thường: giữ MP còn dư + hồi thêm 50% Max MP (Max MP mới), chặn trần max_mp
        mp_bonus = round(player["max_mp"] * NORMAL_STAGE_MP_RECOVERY_PERCENT)
        player["mp"] = min(player["max_mp"], mp_before_recovery + mp_bonus)
    mp_recovered = player["mp"] - mp_before_recovery
    player["potions"] = DEFAULT_PLAYER_POTIONS + get_extra_potions(player)
    clear_player_boss_debuffs(player)
    clear_player_normal_enemy_debuffs(player)
    player["is_defending"] = False
    normalize_status_effects(player)

    current_bot = battle.get("bot", {})
    last_normal_enemy_id = (
        current_bot.get("enemy_id")
        if not current_bot.get("is_boss", False) and current_bot.get("enemy_id")
        else battle.get("last_normal_enemy_id")
    )

    next_stage = current_stage + 1
    next_enemy = create_enemy_for_stage(
        next_stage,
        battle.get("difficulty", "normal"),
        previous_enemy_id=last_normal_enemy_id,
    )

    battle["stage"] = next_stage
    battle["bot"] = next_enemy
    battle["last_normal_enemy_id"] = (
        next_enemy.get("enemy_id")
        if not next_enemy.get("is_boss", False)
        else last_normal_enemy_id
    )
    battle["status"] = "ongoing"
    battle["turn"] = "player"
    battle["reward"] = None

    logs = []
    stat_changes = []
    if hp_gain > 0:
        stat_changes.append(f"+{hp_gain} Max HP")
    if atk_gain > 0:
        stat_changes.append(f"+{atk_gain} ATK")
    if def_gain > 0:
        stat_changes.append(f"+{def_gain} DEF")
    if mp_gain > 0:
        stat_changes.append(f"+{mp_gain} Max MP")
    if stat_changes:
        logs.append(f'{player["name"]} đã nâng cấp chỉ số: {", ".join(stat_changes)}.')
    if upgrade_skill:
        logs.append(f'{player["name"]} đã nâng cấp Kỹ năng lên Lv.{player["skill_level"]}.')
    if selected_relic_id is not None:
        relic = get_relic(selected_relic_id)
        relic_name = relic["name"] if relic else selected_relic_id
        relic_note = f': {relic["description"]}' if relic else "."
        logs.append(f'{player["name"]} đã nhận Cổ vật {relic_name}{relic_note}')
    if is_boss_stage:
        logs.append(f'{player["name"]} hồi đầy HP/MP.')
    else:
        logs.append(
            f'{player["name"]} hồi đầy HP và hồi '
            f"{round(NORMAL_STAGE_MP_RECOVERY_PERCENT * 100)}% MP (+{mp_recovered} MP)."
        )
    logs.append(f'Bước sang Màn {next_stage}! Đối thủ mới: {next_enemy["name"]}.')

    return build_battle_response(battle, logs=logs)


def upgrade_battle_and_advance(
    battle_id: str,
    hp_points: int = 0,
    atk_points: int = 0,
    def_points: int = 0,
    mp_points: int = 0,
    upgrade_skill: bool = False,
    selected_relic_id: Optional[str] = None,
) -> dict:
    lock = _acquire_battle_lock(battle_id)
    try:
        with _SESSIONS_META_LOCK:
            battle = BATTLE_SESSIONS.get(battle_id)
        if battle is None:
            raise BattleError("Không tìm thấy trận đấu.", 404)
        _touch_battle_session(battle)
        _cleanup_stale_sessions()
        response = _upgrade_battle_and_advance_unlocked(
            battle_id=battle_id,
            hp_points=hp_points,
            atk_points=atk_points,
            def_points=def_points,
            mp_points=mp_points,
            upgrade_skill=upgrade_skill,
            selected_relic_id=selected_relic_id,
        )
        return deepcopy(response)
    finally:
        _release_battle_lock(battle_id, lock)

import random
import uuid
from backend.models.battle_models import StartBattleRequest
from backend.services.stage_generator import calculate_stage_reward, generate_enemy
# Bộ nhớ tạm lưu trữ trạng thái các trận đấu trên server theo battle_id
BATTLE_SESSIONS = {}

HP_PER_POTENTIAL_POINT = 15
ATK_PER_POTENTIAL_POINT = 3
DEF_PER_POTENTIAL_POINT = 2
MP_PER_POTENTIAL_POINT = 10
DEFAULT_PLAYER_POTIONS = 1
DEFAULT_HEAL_AMOUNT = 30
BOT_HEAL_PERCENT = 0.30
BOT_SKILL_DAMAGE_MULTIPLIER = 1.8
BOT_DEFEND_DAMAGE_MULTIPLIER = 0.5

def create_initial_fighter(character_type: str, name: str) -> dict:
    # Khởi tạo chỉ số cơ bản theo lớp nhân vật
    if character_type == "archer":
        return {
            "name": name,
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

def create_enemy_for_stage(stage: int) -> dict:
    """Sinh dữ liệu Quái/Boss từ stage_generator và gắn các trường chiến đấu mặc định."""
    enemy = generate_enemy(stage)
    enemy.setdefault("skill_mp_cost", 25)
    enemy.setdefault("skill_level", 1)
    enemy.setdefault("turn_count", 0)
    return enemy


def start_new_battle(request: StartBattleRequest) -> dict:
    battle_id = str(uuid.uuid4())
    player_data = create_initial_fighter(request.character_type, request.player_name)
    bot_data = create_enemy_for_stage(1)

    battle_state = {
        "battle_id": battle_id,
        "status": "ongoing",
        "player": player_data,
        "bot": bot_data,
        "turn": "player",
        "stage": 1,
    }

    BATTLE_SESSIONS[battle_id] = battle_state
    return battle_state


def calculate_damage(attacker_atk: int, defender_def_: int) -> int:
    """Tính sát thương cơ bản: max(1, atk - def) kèm biến thiên ngẫu nhiên ±10%."""
    base_damage = max(1, attacker_atk - defender_def_)
    multiplier = random.uniform(0.9, 1.1)
    return max(1, round(base_damage * multiplier))


class BattleError(Exception):
    """Lỗi khi xử lý trận đấu, kèm mã HTTP để router trả về cho client."""

    def __init__(self, message: str, status_code: int = 400):
        super().__init__(message)
        self.message = message
        self.status_code = status_code


def handle_defend(player: dict, bot: dict) -> list[str]:
    """Recover up to 20 MP, then take the bot's counterattack at half damage."""
    mp_recovered = min(20, max(0, player["max_mp"] - player["mp"]))
    player["mp"] += mp_recovered

    bot_result = _execute_bot_turn(bot, player, damage_multiplier=0.5)
    return [
        f'{player["name"]} phòng thủ, hồi {mp_recovered} MP.',
        bot_result["message"],
    ]


def _execute_bot_turn(
    bot: dict, player: dict, damage_multiplier: float = 1.0
) -> dict:
    # Import tại đây để tránh vòng lặp import (bot_logic cũng import battle_engine)
    from services.bot_logic import bot_take_turn

    bot["turn_count"] = bot.get("turn_count", 0) + 1
    bot_result = bot_take_turn(bot, player, damage_multiplier=damage_multiplier)
    action = bot_result["action"]

    if action == "heal":
        heal_amount = max(1, int(bot["max_hp"] * BOT_HEAL_PERCENT))
        hp_recovered = min(heal_amount, bot["max_hp"] - bot["hp"])
        bot["hp"] += hp_recovered
        bot["potions"] -= 1
        bot_result["message"] = (
            f'{bot["name"]} dùng bình máu, hồi {hp_recovered} HP '
            f'({bot["potions"]} bình còn lại).'
        )
    elif action == "skill":
        mp_cost = bot["skill_mp_cost"]
        bot["mp"] -= mp_cost
        skill_atk = int(bot["atk"] * BOT_SKILL_DAMAGE_MULTIPLIER)
        damage = calculate_damage(skill_atk, player["def_"])
        damage = int(damage * damage_multiplier)
        player["hp"] = max(0, player["hp"] - damage)
        bot_result["damage"] = damage
        bot_result["message"] = (
            f'{bot["name"]} dùng kỹ năng, gây {damage} sát thương '
            f'và tiêu hao {mp_cost} MP.'
        )
    elif action == "defend":
        bot["is_defending"] = True
        bot_result["message"] = (
            f'{bot["name"]} phòng thủ, giảm 50% sát thương từ đòn đánh kế tiếp.'
        )

    return bot_result


def process_player_action(battle_id: str, action: str) -> dict:
    """Xử lý 1 lượt: Người chơi hành động -> kiểm tra thắng/thua -> Máy đánh trả -> kiểm tra thắng/thua."""
    battle = BATTLE_SESSIONS.get(battle_id)
    if battle is None:
        raise BattleError("Không tìm thấy trận đấu.", 404)
    if battle["status"] != "ongoing":
        raise BattleError("Trận đấu đã kết thúc.", 400)
    if action not in ("attack", "defend"):
        # Skill và heal chưa được hỗ trợ.
        raise BattleError("Hành động này chưa được hỗ trợ.", 400)

    player = battle["player"]
    bot = battle["bot"]

    if action == "defend":
        logs = handle_defend(player, bot)
        if player["hp"] <= 0:
            battle["status"] = "bot_win"
            logs.append(f'{player["name"]} đã bị hạ gục. {bot["name"]} chiến thắng!')
        return {**battle, "logs": logs}

    logs = []

    # 1. Lượt Người chơi: đánh thường
    damage = calculate_damage(player["atk"], bot["def_"])
    bot_was_defending = bot.get("is_defending", False)
    if bot_was_defending:
        damage = int(damage * BOT_DEFEND_DAMAGE_MULTIPLIER)
        bot["is_defending"] = False
    bot["hp"] = max(0, bot["hp"] - damage)
    defend_message = (
        " Bot đã giảm 50% sát thương nhờ phòng thủ." if bot_was_defending else ""
    )
    logs.append(
        f'{player["name"]} đánh thường, gây {damage} sát thương.{defend_message}'
    )

    # 2. Máy bị hạ gục thì kết thúc luôn, Máy không được đánh trả
    if bot["hp"] <= 0:
        battle["status"] = "player_win"
        logs.append(f'{bot["name"]} đã bị hạ gục. {player["name"]} chiến thắng!')
        return {**battle, "logs": logs}

    # 3. Lượt Máy: đánh trả
    bot_result = _execute_bot_turn(bot, player)
    logs.append(bot_result["message"])

    # 4. Người chơi bị hạ gục thì Máy thắng
    if player["hp"] <= 0:
        battle["status"] = "bot_win"
        logs.append(f'{player["name"]} đã bị hạ gục. {bot["name"]} chiến thắng!')

    return {**battle, "logs": logs}

def handle_defend_action(battle_state: dict) -> dict:
    player = battle_state["player"]
    
    # 1. Hồi +20 MP (giới hạn tối đa không quá max_mp nếu có)
    max_mp = player.get("max_mp", 50)
    player["mp"] = min(max_mp, player.get("mp", 0) + 20)
    
    # 2. Đánh dấu trạng thái phòng thủ cho lượt này (giảm 50% sát thương nhận)
    player["is_defending"] = True
    
    # 3. Tạo cấu trúc log theo chuẩn BE-0
    new_log = {
        "turn": battle_state.get("turn", 1),
        "actor": "player",
        "action": "defend",
        "message": f"{player['name']} thực hiện Phòng thủ, hồi 20 MP và sẵn sàng giảm 50% sát thương nhận vào!",
        "effects": [
            {"type": "mana_recovery", "target": "player", "amount": 20},
            {"type": "buff", "target": "player", "amount": 50}
        ]
    }
    
    battle_state["logs"].append(new_log)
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

    # 3. Hồi HP cố định nhưng không vượt quá max_hp
    new_hp = min(max_hp, current_hp + DEFAULT_HEAL_AMOUNT)
    actual_healed = new_hp - current_hp

    player["hp"] = new_hp
    player["potions"] = potions - 1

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


def upgrade_battle_and_advance(
    battle_id: str,
    hp_points: int = 0,
    atk_points: int = 0,
    def_points: int = 0,
    mp_points: int = 0,
    upgrade_skill: bool = False,
) -> dict:
    """Validate điểm thưởng, cộng chỉ số/skill_level, hồi đầy HP/MP và sinh Quái cho màn n + 1."""
    battle = BATTLE_SESSIONS.get(battle_id)
    if battle is None:
        raise BattleError("Không tìm thấy trận đấu.", 404)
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
    )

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

    # Hồi đầy HP/MP và làm mới bình máu khi bước sang màn mới
    player["hp"] = player["max_hp"]
    player["mp"] = player["max_mp"]
    player["potions"] = DEFAULT_PLAYER_POTIONS

    next_stage = current_stage + 1
    next_enemy = create_enemy_for_stage(next_stage)

    battle["stage"] = next_stage
    battle["bot"] = next_enemy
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
    logs.append(f'Bước sang Màn {next_stage}! Đối thủ mới: {next_enemy["name"]}.')

    return {**battle, "logs": logs}
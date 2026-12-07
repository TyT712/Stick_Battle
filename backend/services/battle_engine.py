import random
import uuid
from models.battle_models import StartBattleRequest
# Bộ nhớ tạm lưu trữ trạng thái các trận đấu trên server theo battle_id
BATTLE_SESSIONS = {}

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
        }

def start_new_battle(request: StartBattleRequest) -> dict:
    battle_id = str(uuid.uuid4())
    player_data = create_initial_fighter(request.character_type, request.player_name)
    bot_data = create_initial_fighter("warrior", "Máy (Bot)")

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

    # Import tại đây để tránh vòng lặp import (bot_logic cũng import battle_engine)
    from services.bot_logic import bot_take_turn

    bot_result = bot_take_turn(bot, player, damage_multiplier=0.5)
    return [
        f'{player["name"]} phòng thủ, hồi {mp_recovered} MP.',
        bot_result["message"],
    ]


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

    # Import tại đây để tránh vòng lặp import (bot_logic cũng import battle_engine)
    from services.bot_logic import bot_take_turn

    logs = []

    # 1. Lượt Người chơi: đánh thường
    damage = calculate_damage(player["atk"], bot["def_"])
    bot["hp"] = max(0, bot["hp"] - damage)
    logs.append(f'{player["name"]} đánh thường, gây {damage} sát thương.')

    # 2. Máy bị hạ gục thì kết thúc luôn, Máy không được đánh trả
    if bot["hp"] <= 0:
        battle["status"] = "player_win"
        logs.append(f'{bot["name"]} đã bị hạ gục. {player["name"]} chiến thắng!')
        return {**battle, "logs": logs}

    # 3. Lượt Máy: đánh trả
    bot_result = bot_take_turn(bot, player)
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

def handle_skill_action(battle_state: dict, skill_name: str) -> dict:
    player = battle_state["player"]
    bot = battle_state["bot"]
    
    # Định nghĩa chi phí và sát thương mẫu cho các kỹ năng (có thể tùy chỉnh theo dữ liệu game của bạn)
    skill_costs = {
        "fireball": 25,
        "slash": 15,
        "heal": 20
    }
    
    skill_damages = {
        "fireball": 35,
        "slash": 25,
        "heal": 0
    }
    
    cost = skill_costs.get(skill_name, 20)
    damage = skill_damages.get(skill_name, 25)
    
    # 1. Kiểm tra đủ MP hay không
    current_mp = player.get("mp", 0)
    if current_mp < cost:
        battle_state["error"] = "NOT_ENOUGH_MP"
        return battle_state
    
    # 2. Trừ MP của người chơi
    player["mp"] = current_mp - cost
    
    # 3. Gây sát thương lên bot (nếu skill có gây sát thương)
    if damage > 0:
        bot["hp"] = max(0, bot.get("hp", 0) - damage)
    
    # 4. Ghi nhận log chi tiết theo chuẩn BE-0
    new_log = {
        "turn": battle_state.get("turn", 1),
        "actor": "player",
        "action": "skill",
        "message": f"{player['name']} sử dụng kỹ năng {skill_name}, gây {damage} sát thương và tốn {cost} MP!",
        "effects": [
            {"type": "damage", "target": "bot", "amount": damage},
            {"type": "mana_cost", "target": "player", "amount": cost}
        ]
    }
    
    battle_state["logs"].append(new_log)
    battle_state["error"] = None
    return battle_state


    def handle_heal_action(battle_state: dict) -> dict:
    player = battle_state["player"]
    
    # Kiểm tra số lượng bình máu (nếu có trường potions trong player)
    potions = player.get("potions", 1)
    if potions <= 0:
        battle_state["error"] = "OUT_OF_POTIONS"
        return battle_state
    
    max_hp = player.get("max_hp", 100)
    current_hp = player.get("hp", 100)
    
    # Nếu HP đã đầy thì không cho hồi hoặc báo lỗi tùy logic game
    if current_hp >= max_hp:
        battle_state["error"] = "HP_ALREADY_FULL"
        return battle_state
    
    # Lượng máu hồi mỗi lần (ví dụ: +30 HP)
    heal_amount = 30
    new_hp = min(max_hp, current_hp + heal_amount)
    actual_healed = new_hp - current_hp
    
    # Cập nhật lại chỉ số HP và trừ số lượng bình máu
    player["hp"] = new_hp
    player["potions"] = potions - 1
    
    # Ghi nhận log chi tiết theo chuẩn BE-0
    new_log = {
        "turn": battle_state.get("turn", 1),
        "actor": "player",
        "action": "heal",
        "message": f"{player['name']} sử dụng bình máu, hồi phục {actual_healed} HP!",
        "effects": [
            {"type": "heal", "target": "player", "amount": actual_healed},
            {"type": "item_consume", "target": "player", "amount": 1}
        ]
    }
    
    battle_state["logs"].append(new_log)
    battle_state["error"] = None
    return battle_state
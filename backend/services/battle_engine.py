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


def process_player_action(battle_id: str, action: str) -> dict:
    """Xử lý 1 lượt: Người chơi hành động -> kiểm tra thắng/thua -> Máy đánh trả -> kiểm tra thắng/thua."""
    battle = BATTLE_SESSIONS.get(battle_id)
    if battle is None:
        raise BattleError("Không tìm thấy trận đấu.", 404)
    if battle["status"] != "ongoing":
        raise BattleError("Trận đấu đã kết thúc.", 400)
    if action != "attack":
        # SB-6 sẽ bổ sung defend / skill / heal tại đây
        raise BattleError("Hành động này chưa được hỗ trợ.", 400)

    # Import tại đây để tránh vòng lặp import (bot_logic cũng import battle_engine)
    from services.bot_logic import bot_take_turn

    player = battle["player"]
    bot = battle["bot"]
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
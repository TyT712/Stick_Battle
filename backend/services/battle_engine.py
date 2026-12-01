import random
import uuid
from models.battle_models import StartBattleRequest
# Bộ nhớ tạm lưu trữ trạng thái các trận đấu trên server theo battle_id
BATTLE_SESSIONS = {}

def create_initial_fighter(char_type: str, name: str) -> dict:
    # Khởi tạo chỉ số cơ bản theo lớp nhân vật
    if char_type == "archer":
        return {"name": name, "hp": 100, "max_hp": 100, "atk": 22, "def_": 4, "mp": 60, "max_mp": 60}
    elif char_type == "mage":
        return {"name": name, "hp": 85, "max_hp": 85, "atk": 25, "def_": 3, "mp": 100, "max_mp": 100}
    else:  # mặc định là warrior
        return {"name": name, "hp": 120, "max_hp": 120, "atk": 18, "def_": 8, "mp": 50, "max_mp": 50}

def start_new_battle(req_data: StartBattleRequest) -> dict:
    battle_id = str(uuid.uuid4())
    player_data = create_initial_fighter(req_data.character_type, req_data.player_name)
    bot_data = create_initial_fighter("warrior", "Máy (Bot)")
    
    battle_state = {
        "battle_id": battle_id,
        "status": "ongoing",
        "player": player_data,
        "bot": bot_data,
        "turn": "player"
    }
    
    BATTLE_SESSIONS[battle_id] = battle_state
    return battle_state


def calculate_damage(attacker_atk: int, defender_def: int) -> int:
    """Tính sát thương cơ bản: max(1, atk - def) kèm biến thiên ngẫu nhiên ±10%."""
    base_damage = max(1, attacker_atk - defender_def)
    multiplier = random.uniform(0.9, 1.1)
    return max(1, round(base_damage * multiplier))


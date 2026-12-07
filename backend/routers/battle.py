
import json
import uuid
from pathlib import Path
from fastapi import APIRouter, HTTPException

try:
    from models.battle_models import (
        ActionRequest,
        ActionResponse,
        StartBattleRequest,
        UpgradeRequest,
        UpgradeResponse,
    )
    from services.battle_engine import (
        BATTLE_SESSIONS,
        BattleError,
        process_player_action,
        upgrade_battle_and_advance,
    )
except ModuleNotFoundError:
    from backend.models.battle_models import (
        ActionRequest,
        ActionResponse,
        StartBattleRequest,
        UpgradeRequest,
        UpgradeResponse,
    )
    from backend.services.battle_engine import (
        BATTLE_SESSIONS,
        BattleError,
        process_player_action,
        upgrade_battle_and_advance,
    )

# 1. Khởi tạo Router
router = APIRouter(prefix="/api", tags=["Battle & Characters"])

# Đường dẫn file dữ liệu nhân vật
CHARACTERS_FILE = Path(__file__).resolve().parent.parent / "data" / "characters.json"


@router.get("/characters")
def get_characters():
    """API lấy danh sách 3 lớp nhân vật Stickman"""
    if not CHARACTERS_FILE.exists():
        raise HTTPException(status_code=404, detail="Không tìm thấy file backend/data/characters.json!")
    
    with open(CHARACTERS_FILE, "r", encoding="utf-8") as file:
        return json.load(file)


@router.post("/battle/start")
def start_battle(payload: StartBattleRequest):
    """API Khởi tạo trận đấu Màn 1 dựa trên character_type người chơi chọn"""
    
    # 1. Kiểm tra sự tồn tại của file characters.json
    if not CHARACTERS_FILE.exists():
        raise HTTPException(
            status_code=404, 
            detail=f"Không tìm thấy file dữ liệu tại: {CHARACTERS_FILE}"
        )

    try:
        with open(CHARACTERS_FILE, "r", encoding="utf-8") as f:
            characters = json.load(f)
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Lỗi cấu trúc file characters.json: {str(e)}"
        )

   
    selected_char = next((c for c in characters if c.get("id") == payload.character_type), None)

    if not selected_char:
        raise HTTPException(
            status_code=400,
            detail=f"Character type '{payload.character_type}' không hợp lệ! Vui lòng chọn warrior, archer hoặc mage."
        )

 
    stats = selected_char.get("stats", {})
    skill = selected_char.get("skill", {})
    battle_id = str(uuid.uuid4())

    battle_state = {
        "battle_id": battle_id,
        "stage": 1,
        "status": "ongoing",
        "turn": "player",
        "player": {
            "name": f"{payload.player_name} ({selected_char.get('name', 'Chiến binh')})",
            "hp": stats.get("hp", 120),
            "max_hp": stats.get("max_hp", 120),
            "potions": stats.get("potions", 1),
            "atk": stats.get("atk", 18),
            "def_": stats.get("def_", stats.get("def", 5)),
            "mp": stats.get("mp", 50),
            "max_mp": stats.get("max_mp", 50),
            "skill_mp_cost": skill.get("mp_cost", 25),
            "skill_level": 1,
            "is_boss": False,
        },
        "bot": {
            "name": "Quái Thường (Màn 1)",
            "hp": 75,
            "max_hp": 75,
            "potions": 0,
            "atk": 12,
            "def_": 3,
            "mp": 40,
            "max_mp": 40,
            "skill_mp_cost": 25,
            "skill_level": 1,
            "is_boss": False,
        },
    }

    BATTLE_SESSIONS[battle_id] = battle_state

    return {
        **battle_state,
        "logs": [
            f"Trận đấu bắt đầu! Bạn đã chọn {selected_char.get('name', 'Chiến binh')} ({selected_char.get('class_name', 'Kiếm sĩ')}).",
            "Đối thủ của bạn ở Màn 1 là Quái Thường.",
        ],
    }


@router.post("/battle/action", response_model=ActionResponse)
def api_battle_action(request: ActionRequest):
    """Xử lý lượt đánh của người chơi và hành động đáp trả của Bot."""
    try:
        return process_player_action(request.battle_id, request.action)
    except BattleError as e:
        raise HTTPException(status_code=e.status_code, detail=e.message)


@router.post("/battle/upgrade", response_model=UpgradeResponse)
def api_upgrade_battle(request: UpgradeRequest):
    """API cộng Điểm Tiềm Năng, nâng Level Kỹ năng (sau Boss) và sinh Quái cho màn tiếp theo."""
    try:
        return upgrade_battle_and_advance(
            battle_id=request.battle_id,
            hp_points=request.hp_points,
            atk_points=request.atk_points,
            def_points=request.def_points,
            mp_points=request.mp_points,
            upgrade_skill=request.upgrade_skill,
        )
    except BattleError as e:
        raise HTTPException(status_code=e.status_code, detail=e.message)
import json
from pathlib import Path
from functools import lru_cache
from fastapi import APIRouter, HTTPException

from models.battle_models import (
    ActionRequest,
    ActionResponse,
    StartBattleRequest,
    StartBattleResponse,
    UpgradeRequest,
    UpgradeResponse,
)
from services.battle_engine import (
    BattleError,
    build_battle_response,
    load_character_config,
    process_player_action,
    start_new_battle,
    upgrade_battle_and_advance,
)

# 1. Khởi tạo Router
router = APIRouter(prefix="/api", tags=["Battle & Characters"])

# Đường dẫn file dữ liệu nhân vật
CHARACTERS_FILE = Path(__file__).resolve().parent.parent / "data" / "characters.json"


@lru_cache(maxsize=1)
def _load_characters_for_api() -> list:
    if not CHARACTERS_FILE.exists():
        raise HTTPException(
            status_code=500,
            detail="Lỗi đọc dữ liệu nhân vật: không tìm thấy file backend/data/characters.json.",
        )

    try:
        with open(CHARACTERS_FILE, "r", encoding="utf-8") as file:
            return json.load(file)
    except json.JSONDecodeError as error:
        raise HTTPException(
            status_code=500,
            detail=f"Lỗi đọc dữ liệu nhân vật: {error.msg}",
        )
    except UnicodeDecodeError as error:
        raise HTTPException(
            status_code=500,
            detail=f"Lỗi đọc dữ liệu nhân vật: file không hợp lệ UTF-8 ({error.reason})",
        )
    except OSError as error:
        raise HTTPException(
            status_code=500,
            detail=f"Lỗi đọc dữ liệu nhân vật: {error}",
        )


@router.get("/characters")
def get_characters():
    """API lấy danh sách 3 lớp nhân vật Stickman"""
    return _load_characters_for_api()


@router.post("/battle/start", response_model=StartBattleResponse)
def start_battle(payload: StartBattleRequest):
    """API Khởi tạo trận đấu Màn 1 dựa trên character_type người chơi chọn"""
    try:
        selected_character = load_character_config(payload.character_type)
        battle_state = start_new_battle(payload, selected_character=selected_character)
        enemy_name = battle_state["bot"].get("name", "Kẻ địch")
        return build_battle_response(
            battle_state,
            logs=[
                f"Trận đấu bắt đầu! Bạn đã chọn "
                f"{selected_character.get('name', 'Chiến binh')} "
                f"({selected_character.get('class_name', 'Chiến binh')}).",
                f"Đối thủ của bạn ở Màn 1 là {enemy_name}.",
            ],
        )
    except BattleError as error:
        raise HTTPException(status_code=error.status_code, detail=error.message)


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
            selected_relic_id=request.selected_relic_id,
        )
    except BattleError as e:
        raise HTTPException(status_code=e.status_code, detail=e.message)
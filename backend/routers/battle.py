from fastapi import APIRouter, HTTPException
from models.battle_models import (
    StartBattleRequest,
    BattleStateResponse,
    ActionRequest,
    ActionResponse,
)
from services.battle_engine import start_new_battle, process_player_action, BattleError

router = APIRouter(prefix="/api/battle", tags=["Battle"])

@router.post("/start", response_model=BattleStateResponse)
def api_start_battle(request: StartBattleRequest):
    """API khởi tạo trận đấu 1v1 PvC cơ bản giữa Người chơi và Máy."""
    new_battle = start_new_battle(request)
    return new_battle


@router.post("/action", response_model=ActionResponse)
def api_battle_action(request: ActionRequest):
    """API xử lý 1 lượt: Người chơi đánh thường, nếu Máy còn sống thì Máy đánh trả."""
    try:
        return process_player_action(request.battle_id, request.action)
    except BattleError as e:
        raise HTTPException(status_code=e.status_code, detail=e.message)
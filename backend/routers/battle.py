from fastapi import APIRouter
from models.battle_models import StartBattleRequest, BattleStateResponse
from services.battle_engine import start_new_battle

router = APIRouter(prefix="/api/battle", tags=["Battle"])

@router.post("/start", response_model=BattleStateResponse)
def api_start_battle(request: StartBattleRequest):
    """API khởi tạo trận đấu 1v1 PvC cơ bản giữa Người chơi và Máy."""
    new_battle = start_new_battle(request)
    return new_battle
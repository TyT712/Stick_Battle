from fastapi import APIRouter, HTTPException
from models.battle_models import BattleActionRequest, BattleActionResponse
from services.battle_engine import (
    BattleActionError,
    BattleNotFoundError,
    process_battle_action,
)

router = APIRouter(prefix="/api/battle", tags=["Battle"])


@router.post("/action", response_model=BattleActionResponse)
def handle_battle_action(payload: BattleActionRequest):
    """Xử lý hành động của người chơi và lượt phản công của Máy."""
    try:
        return process_battle_action(payload.battle_id, payload.action)
    except BattleNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except BattleActionError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

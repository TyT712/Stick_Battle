import logging
from typing import List, Optional

from fastapi import APIRouter, HTTPException

from models.leaderboard_models import (
    CharacterType,
    Difficulty,
    LeaderboardCreateRequest,
    LeaderboardCreateResponse,
    LeaderboardRankedEntry,
)
from services.leaderboard_service import (
    LeaderboardBattleError,
    LeaderboardStorageError,
    add_entry,
    add_entry_from_battle,
    get_top_entries,
)

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api", tags=["Leaderboard"])


@router.post("/leaderboard", response_model=LeaderboardCreateResponse)
def api_create_leaderboard_entry(request: LeaderboardCreateRequest):
    """Lưu kỷ lục của một lượt chơi leo tháp và trả về thứ hạng vừa đạt được."""
    try:
        if request.battle_id:
            entry, rank = add_entry_from_battle(request.battle_id, request.player_name)
        else:
            entry, rank = add_entry(request)
    except LeaderboardBattleError as error:
        raise HTTPException(
            status_code=error.status_code,
            detail=error.message,
        )
    except LeaderboardStorageError as error:
        logger.error("Lỗi lưu bảng xếp hạng: %s", error)
        raise HTTPException(
            status_code=500,
            detail="Không lưu được bảng xếp hạng, hãy thử lại sau.",
        )
    return LeaderboardCreateResponse(rank=rank, entry=entry)


@router.get("/leaderboard", response_model=List[LeaderboardRankedEntry])
def api_get_leaderboard(
    difficulty: Optional[Difficulty] = None,
    character_type: Optional[CharacterType] = None,
):
    """Lấy Top 10 kỷ lục, có thể lọc theo độ khó và/hoặc nhân vật."""
    try:
        top_entries = get_top_entries(difficulty=difficulty, character_type=character_type)
    except LeaderboardStorageError as error:
        logger.error("Lỗi đọc bảng xếp hạng: %s", error)
        raise HTTPException(
            status_code=500,
            detail="Không đọc được bảng xếp hạng, hãy thử lại sau.",
        )
    return [
        LeaderboardRankedEntry(rank=position, entry=entry)
        for position, entry in enumerate(top_entries, start=1)
    ]
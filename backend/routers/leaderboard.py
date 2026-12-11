import logging

from fastapi import APIRouter, HTTPException

from models.leaderboard_models import (
    LeaderboardCreateRequest,
    LeaderboardCreateResponse,
)
from services.leaderboard_service import LeaderboardStorageError, add_entry

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api", tags=["Leaderboard"])


@router.post("/leaderboard", response_model=LeaderboardCreateResponse)
def api_create_leaderboard_entry(request: LeaderboardCreateRequest):
    """Lưu kỷ lục của một lượt chơi leo tháp và trả về thứ hạng vừa đạt được."""
    try:
        entry, rank = add_entry(request)
    except LeaderboardStorageError as error:
        logger.error("Lỗi lưu bảng xếp hạng: %s", error)
        raise HTTPException(
            status_code=500,
            detail="Không lưu được bảng xếp hạng, hãy thử lại sau.",
        )
    return LeaderboardCreateResponse(rank=rank, entry=entry)
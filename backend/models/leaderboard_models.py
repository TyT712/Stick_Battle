from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

# Cùng danh sách giá trị với StartBattleRequest (battle_models.py) và chế độ Độ khó (SB-20)
CharacterType = Literal["warrior", "archer", "mage"]
Difficulty = Literal["easy", "normal", "nightmare"]


class RunStats(BaseModel):
    """Thống kê của một lượt chơi leo tháp (tính từ màn 1 đến khi thua)."""

    total_damage_dealt: int = Field(ge=0)
    total_damage_taken: int = Field(ge=0)
    total_hp_healed: int = Field(ge=0)
    bosses_defeated: int = Field(ge=0)
    total_turns: int = Field(ge=0)


class LeaderboardCreateRequest(BaseModel):
    """Dữ liệu frontend gửi lên khi bấm "Lưu Kỷ Lục" (POST /api/leaderboard)."""

    # Tự cắt khoảng trắng đầu/cuối, nên tên chỉ toàn dấu cách sẽ bị coi là rỗng
    model_config = ConfigDict(
        str_strip_whitespace=True,
        json_schema_extra={
            "examples": [
                {
                    "player_name": "Kiếm Sĩ",
                    "character_type": "warrior",
                    "difficulty": "normal",
                    "highest_stage_cleared": 7,
                    "stats": {
                        "total_damage_dealt": 520,
                        "total_damage_taken": 310,
                        "total_hp_healed": 60,
                        "bosses_defeated": 2,
                        "total_turns": 41,
                    },
                }
            ]
        },
    )

    player_name: str = Field(min_length=1, max_length=20)
    character_type: CharacterType
    difficulty: Difficulty = "normal"
    highest_stage_cleared: int = Field(ge=0)
    stats: RunStats


class LeaderboardEntry(LeaderboardCreateRequest):
    """Một bản ghi đã lưu trong backend/data/leaderboard.json."""

    id: str
    created_at: datetime


class LeaderboardCreateResponse(BaseModel):
    """Kết quả sau khi lưu kỷ lục: bản ghi đã lưu và thứ hạng vừa đạt được (1 là cao nhất)."""

    rank: int = Field(ge=1)
    entry: LeaderboardEntry


class LeaderboardRankedEntry(BaseModel):
    """Một dòng trong bảng xếp hạng (GET /api/leaderboard): hạng và bản ghi."""

    rank: int = Field(ge=1)
    entry: LeaderboardEntry
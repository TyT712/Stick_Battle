from datetime import datetime
from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict, Field, model_validator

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
    """Dữ liệu frontend gửi lên khi bấm "Lưu Kỷ Lục" (POST /api/leaderboard).

    - Khi có `battle_id`: backend lấy số liệu xác thực trực tiếp từ `BATTLE_SESSIONS[battle_id]`,
      bỏ qua các chỉ số do client tự gửi để chống giả mạo và tránh sai lệch sát thương.
    - Khi không có `battle_id` (tương thích unit test cũ): yêu cầu đủ `character_type`,
      `highest_stage_cleared` và `stats`.
    """

    # Tự cắt khoảng trắng đầu/cuối, nên tên chỉ toàn dấu cách sẽ bị coi là rỗng
    model_config = ConfigDict(
        str_strip_whitespace=True,
        json_schema_extra={
            "examples": [
                {
                    "battle_id": "550e8400-e29b-41d4-a716-446655440000",
                    "player_name": "Kiếm Sĩ",
                }
            ]
        },
    )

    battle_id: Optional[str] = None
    player_name: str = Field(min_length=1, max_length=20)
    character_type: Optional[CharacterType] = None
    difficulty: Difficulty = "normal"
    highest_stage_cleared: Optional[int] = Field(default=None, ge=0)
    stats: Optional[RunStats] = None

    @model_validator(mode="after")
    def validate_manual_fields_when_no_battle_id(self) -> "LeaderboardCreateRequest":
        if self.battle_id == "":
            self.battle_id = None

        if self.battle_id is None:
            missing = [
                field_name
                for field_name in ("character_type", "highest_stage_cleared", "stats")
                if getattr(self, field_name) is None
            ]
            if missing:
                raise ValueError(
                    f"Thiếu trường bắt buộc khi không truyền battle_id: {', '.join(missing)}"
                )
        return self


class LeaderboardEntry(BaseModel):
    """Một bản ghi đã lưu trong backend/data/leaderboard.json."""

    model_config = ConfigDict(str_strip_whitespace=True)

    player_name: str = Field(min_length=1, max_length=20)
    character_type: CharacterType
    difficulty: Difficulty = "normal"
    highest_stage_cleared: int = Field(ge=0)
    stats: RunStats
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
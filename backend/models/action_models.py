from pydantic import BaseModel, Field
from typing import List, Literal, Optional

class FighterState(BaseModel):
    name: str
    hp: int
    max_hp: int
    mp: Optional[int] = None
    max_mp: Optional[int] = None

class EffectItem(BaseModel):
    type: str = Field(..., description="Loại tác động: damage, mana_cost, heal, v.v.")
    target: str = Field(..., description="Mục tiêu chịu tác động: player hoặc bot")
    amount: int = Field(..., description="Số lượng cộng/trừ HP hoặc MP")

class LogEntry(BaseModel):
    turn: int
    actor: Literal["player", "bot"]
    action: str = Field(..., description="Tên hành động: attack, defend, skill, heal")
    message: str = Field(..., description="Thông điệp diễn biến lượt đi")
    effects: List[EffectItem]

class ActionRequest(BaseModel):
    battle_id: str = Field(..., description="Mã định danh trận đấu")
    action_type: Literal["attack", "defend", "skill", "heal"] = Field(..., description="Hành động người chơi chọn")
    skill_name: Optional[str] = Field(None, description="Tên kỹ năng cụ thể nếu action_type là skill")

class ActionResponse(BaseModel):
    battle_id: str
    status: Literal["ongoing", "player_win", "bot_win"]
    player: FighterState
    bot: FighterState
    logs: List[LogEntry]
    error: Optional[str] = Field(None, description="Mã lỗi nếu hành động không hợp lệ (VD: NOT_ENOUGH_MP)")

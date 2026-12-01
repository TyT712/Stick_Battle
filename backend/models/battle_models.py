from enum import Enum
from typing import List, Literal
from pydantic import BaseModel, Field


class ActionType(str, Enum):
    """Các loại hành động hợp lệ trong một lượt đấu."""

    ATTACK = "attack"
    SKILL = "skill"
    DEFEND = "defend"
    HEAL = "heal"


class FighterState(BaseModel):
    """Trạng thái chỉ số hiện tại của một đấu sĩ (Người chơi hoặc Máy)."""

    name: str
    hp: int = Field(ge=0)
    max_hp: int = Field(gt=0)
    atk: int = Field(ge=0)
    def_stat: int = Field(ge=0, alias="def")
    mp: int = Field(ge=0)
    max_mp: int = Field(ge=0)
    potions: int = Field(default=0, ge=0)
    is_defending: bool = False

    model_config = {"populate_by_name": True}


class BattleState(BaseModel):
    """Trạng thái tổng thể của một trận đấu đang diễn ra."""

    battle_id: str
    stage: int = Field(default=1, ge=1)
    turn: int = Field(default=1, ge=1)
    status: Literal["ongoing", "victory", "defeat"] = "ongoing"
    player: FighterState
    enemy: FighterState


class BattleActionRequest(BaseModel):
    """Dữ liệu client gửi lên khi thực hiện hành động trong lượt."""

    battle_id: str = Field(default="demo-1", min_length=1)
    action: ActionType = ActionType.ATTACK


class TurnSummary(BaseModel):
    """Tóm tắt hành động và sát thương của một bên trong lượt."""

    actor: str
    action: ActionType
    damage_dealt: int = 0
    healed_hp: int = 0
    restored_mp: int = 0


class BattleActionResponse(BaseModel):
    """Kết quả trả về sau khi xử lý xong lượt người chơi và lượt phản công của Máy."""

    battle_id: str
    stage: int
    turn: int
    status: Literal["ongoing", "victory", "defeat"]
    player_turn: TurnSummary
    enemy_turn: TurnSummary | None = None
    player: FighterState
    enemy: FighterState
    battle_log: List[str]

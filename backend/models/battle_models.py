from pydantic import BaseModel
from typing import Literal, List


class Fighter(BaseModel):
    name: str
    hp: int
    max_hp: int
    potions: int = 1
    atk: int
    def_: int
    mp: int
    max_mp: int
    skill_mp_cost: int = 25

class StartBattleRequest(BaseModel):
    player_name: str = "Stickman"
    character_type: Literal["warrior", "archer", "mage"] = "warrior"

class BattleStateResponse(BaseModel):
    battle_id: str
    status: str
    player: Fighter
    bot: Fighter
    turn: str
    stage: int = 1

class ActionRequest(BaseModel):
    battle_id: str
    # Sprint 1 chỉ có đánh thường; SB-6 sẽ bổ sung "defend", "skill", "heal"
    action: Literal["attack"] = "attack"


class ActionResponse(BattleStateResponse):
    # Diễn biến của lượt vừa rồi (người chơi đánh, máy đánh trả...)
    logs: List[str]


class StageReward(BaseModel):
    stage: int
    is_boss: bool
    base_potential_points: int
    hp_bonus_potential_points: int
    potential_points: int
    skill_points: int
    has_high_hp_bonus: bool
from pydantic import BaseModel
from typing import Optional

class Fighter(BaseModel):
    name: str
    hp: int
    max_hp: int
    atk: int
    def_: int
    mp: int
    max_mp: int

class StartBattleRequest(BaseModel):
    player_name: str = "Stickman"
    character_type: Literal["warrior", "archer", "mage"] = "warrior"

class BattleStateResponse(BaseModel):
    battle_id: str
    status: str
    player: Fighter
    bot: Fighter
    turn: str
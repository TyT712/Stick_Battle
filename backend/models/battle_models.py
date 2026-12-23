from pydantic import AliasChoices, BaseModel, Field, field_validator
from typing import Dict, Literal, List, Optional, Any

from models.leaderboard_models import RunStats


class StatusEffect(BaseModel):
    id: str
    label: str
    kind: Literal["buff", "debuff"]
    remaining_turns: int = Field(default=0, ge=0)
    value: Optional[int] = Field(default=None, ge=0)
    max_value: Optional[int] = Field(default=None, gt=0)


class Fighter(BaseModel):
    name: str
    character_type: Optional[str] = None
    relics: List[str] = Field(default_factory=list)
    status_effects: List[StatusEffect] = Field(default_factory=list)
    is_defending: bool = False
    burn_damage: int = 0
    burn_turns: int = Field(default=0, ge=0)
    sloth_slow_turns: int = Field(default=0, ge=0)
    rage: int = Field(default=0, ge=0)
    max_rage: int = Field(default=100, ge=0)
    shield: int = Field(default=0, ge=0)
    betrayal_mark_turns: int = Field(default=0, ge=0)
    envy_mirror_turns: int = Field(default=0, ge=0)
    hp: int
    max_hp: int
    potions: int = 1
    atk: int
    def_: int
    mp: int
    max_mp: int
    skill_mp_cost: int = 25
    skill_level: int = 1
    is_boss: bool = False
    title: Optional[str] = None
    cycle: int = Field(default=1, ge=1)
    sin_key: Optional[str] = Field(
        default=None, validation_alias=AliasChoices("sin_key", "sin_id")
    )
    enemy_id: Optional[str] = None
    archetype: Optional[str] = None
    ai_profile: Optional[Dict[str, Any]] = None
    signature_skill: Optional[Dict[str, Any]] = None
    passive: Optional[Dict[str, Any]] = None
    passive_desc: Optional[str] = None
    theme_color: Optional[str] = None
    avatar_variant: Optional[str] = None

class StartBattleRequest(BaseModel):
    player_name: str = Field(default="Stickman", min_length=1, max_length=20)
    character_type: Literal["warrior", "archer", "mage"] = "warrior"
    difficulty: Literal["easy", "normal", "nightmare"] = "normal"

    @field_validator("player_name", mode="before")
    @classmethod
    def normalize_player_name(cls, value: Any) -> Any:
        if isinstance(value, str):
            cleaned = value.strip()
            return cleaned or "Stickman"
        return value

class BattleStateResponse(BaseModel):
    battle_id: str
    status: str
    player: Fighter
    bot: Fighter
    turn: str
    boss_turns_until_skill: Optional[int] = None
    stage: int = 1
    difficulty: Literal["easy", "normal", "nightmare"] = "normal"
    heal_amount: Optional[int] = None
    highest_stage_cleared: int = Field(default=0, ge=0)
    turn_count: int = Field(default=0, ge=0)
    run_stats: Optional[RunStats] = None


class CombatEvent(BaseModel):
    """Một hiệu ứng trong thứ tự xử lý lượt, với MP và khiên dùng giá trị có dấu."""

    phase: Literal["player", "bot", "end_turn"]
    target: Literal["player", "bot"]
    type: Literal["damage", "heal", "mp", "shield", "recoil", "burn", "defend"]
    amount: int
    is_crit: bool = False


class CombatantHUD(BaseModel):
    hp: int
    mp: int
    potions: int
    status_effects: list[StatusEffect]


class CombatPhaseHUD(BaseModel):
    player: CombatantHUD
    bot: CombatantHUD


class ActionRequest(BaseModel):
    battle_id: str
    action: Literal["attack", "defend", "skill", "heal"] = "attack"


class StageReward(BaseModel):
    stage: int
    is_boss: bool
    base_potential_points: int
    hp_bonus_potential_points: int
    # BUG-H7: thưởng +1 Điểm Tiềm Năng khi hạ Boss ở độ khó Ác Mộng (tách riêng khỏi base/hp bonus)
    difficulty_bonus_potential_points: int = 0
    potential_points: int
    skill_points: int
    has_high_hp_bonus: bool
    relic_choices: List[Dict[str, Any]] = Field(default_factory=list)


class ActionResponse(BattleStateResponse):
    # Diễn biến của lượt vừa rồi (người chơi đánh, máy đánh trả...)
    logs: List[str]
    reward: Optional[StageReward] = None
    events: list[CombatEvent] = Field(default_factory=list)
    hud_phases: dict[Literal["player", "before_bot", "bot"], CombatPhaseHUD] = Field(
        default_factory=dict
    )


class StartBattleResponse(BattleStateResponse):
    logs: List[str]


class UpgradeRequest(BaseModel):
    battle_id: str
    selected_relic_id: Optional[str] = None
    hp_points: int = Field(default=0, ge=0)
    atk_points: int = Field(default=0, ge=0)
    def_points: int = Field(default=0, ge=0)
    mp_points: int = Field(default=0, ge=0)
    upgrade_skill: bool = False


class UpgradeResponse(BattleStateResponse):
    logs: List[str]

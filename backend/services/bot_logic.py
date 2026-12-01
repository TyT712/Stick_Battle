import random
from models.battle_models import ActionType, FighterState


def choose_bot_action(enemy: FighterState) -> ActionType:
    """Chọn hành động cho Bot cơ bản dựa trên luật if/else và ngẫu nhiên.

    - Nếu HP < 30% Max HP và còn bình máu -> ưu tiên hồi máu.
    - Ngược lại -> ngẫu nhiên Đánh thường (80%) hoặc Phòng thủ (20%).
    """
    if enemy.potions > 0 and enemy.hp < 0.3 * enemy.max_hp:
        return ActionType.HEAL

    if random.random() < 0.8:
        return ActionType.ATTACK

    return ActionType.DEFEND

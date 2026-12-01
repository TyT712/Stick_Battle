"""Logic hành động của Máy (Bot PvC) - rule-based, không dùng AI."""


def choose_action(bot: dict, player: dict) -> str:
    """Chọn hành động của Máy ở lượt của nó.

    Sprint 1: Bot luôn đánh thường để phản công người chơi.
    Sprint 2 sẽ mở rộng: hồi máu, kỹ năng, phòng thủ.
    """
    return "attack"
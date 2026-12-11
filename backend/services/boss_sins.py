from copy import deepcopy
from functools import lru_cache
import json
from pathlib import Path

BOSS_SINS_FILE = Path(__file__).resolve().parent.parent / "data" / "boss_sins.json"
BOSS_STAGE_INTERVAL = 3


@lru_cache(maxsize=1)
def load_boss_sins() -> list[dict]:
    """Đọc danh sách 7 Đại Tội từ backend/data/boss_sins.json (cache trong bộ nhớ)."""
    with open(BOSS_SINS_FILE, "r", encoding="utf-8") as file:
        data = json.load(file)

    if not isinstance(data, list) or len(data) == 0:
        raise ValueError("Dữ liệu boss_sins.json không hợp lệ hoặc bị rỗng.")
    return data


def get_boss_sin_for_stage(stage: int) -> dict:
    """Xoay vòng 7 Đại Tội theo chu kỳ màn Boss (Màn 3 -> 21, lặp lại ở Vòng 2+)."""
    if stage < 1:
        raise ValueError("Số màn (stage) phải lớn hơn hoặc bằng 1.")
    if stage % BOSS_STAGE_INTERVAL != 0:
        raise ValueError(f"Màn {stage} không phải màn Boss (chỉ hỗ trợ màn chia hết cho 3).")

    sins = load_boss_sins()
    boss_order = stage // BOSS_STAGE_INTERVAL
    sin_index = (boss_order - 1) % len(sins)
    cycle = ((boss_order - 1) // len(sins)) + 1

    sin = deepcopy(sins[sin_index])
    sin["boss_order"] = boss_order
    sin["cycle"] = cycle
    return sin

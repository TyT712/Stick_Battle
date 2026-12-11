import json
import random
from pathlib import Path
from typing import Iterable


RELICS_FILE = Path(__file__).resolve().parent.parent / "data" / "relics.json"


def roll_boss_relics(owned_ids: Iterable[str]) -> list[dict]:
    """Rút tối đa 3 cổ vật chưa sở hữu cho phần thưởng sau Boss."""
    with RELICS_FILE.open("r", encoding="utf-8") as file:
        relics = json.load(file)

    owned_id_set = set(owned_ids)
    available_relics = [
        relic for relic in relics if relic["id"] not in owned_id_set
    ]
    return random.sample(available_relics, k=min(3, len(available_relics)))

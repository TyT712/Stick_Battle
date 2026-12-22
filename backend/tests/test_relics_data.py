import json

from services import relic_engine


VALID_RARITIES = {"common", "uncommon", "rare", "epic", "legendary"}


def _load_relics() -> list[dict]:
    with relic_engine.RELICS_FILE.open("r", encoding="utf-8") as file:
        return json.load(file)


def test_all_relics_define_valid_icon_and_rarity_metadata():
    relics = _load_relics()

    assert len(relics) >= 8
    icons = set()
    for relic in relics:
        assert isinstance(relic.get("icon"), str) and relic["icon"].strip()
        assert relic.get("rarity") in VALID_RARITIES
        icons.add(relic["icon"])

    assert len(icons) == len(relics)


def test_roll_boss_relics_preserves_icon_and_rarity_fields():
    choices = relic_engine.roll_boss_relics([])

    assert len(choices) == 3
    for relic in choices:
        assert isinstance(relic.get("icon"), str) and relic["icon"].strip()
        assert relic.get("rarity") in VALID_RARITIES

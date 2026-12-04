from types import SimpleNamespace

import pytest

from bot_logic import get_bot_action


@pytest.mark.parametrize(
	("hp", "max_hp", "potions", "expected"),
	[
		(29, 100, 1, "heal"),
		(30, 100, 1, None),
		(31, 100, 1, None),
		(29, 100, 0, None),
		(0, 100, 1, "heal"),
		(0, 0, 1, None),
	],
)
def test_bot_heal_action_boundary_cases(hp, max_hp, potions, expected):
	fighter = SimpleNamespace(hp=hp, max_hp=max_hp, potions=potions)

	action = get_bot_action(fighter)

	assert ("heal" if action == "heal" else None) == expected

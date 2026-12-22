import random

import pytest

from models.battle_models import StartBattleRequest
from services import battle_engine
from services import stage_generator
from services.battle_engine import (
    BATTLE_SESSIONS,
    BOSS_HEAL_PERCENT,
    calculate_player_heal_amount,
)
from services.relic_engine import roll_boss_relics
from services.stage_generator import (
    _get_base_enemy_stats,
    calculate_stage_reward,
    generate_enemy,
)


def _allocate_upgrade(battle):
    reward = battle["reward"]
    available = reward["potential_points"]
    if reward["is_boss"]:
        hp_points = 2
        atk_points = 2
        def_points = max(0, available - 4)
        mp_points = 0
    else:
        hp_points = 1
        atk_points = 1
        def_points = 1
        mp_points = max(0, available - 3)
    selected_relic_id = None
    if reward["is_boss"]:
        choices = reward.get("relic_choices", [])
        priority = [
            "eternal_potion",
            "recovering_heart",
            "skill_mp_gem",
            "armor_breaking_sword",
            "vampiric_ring",
            "critical_charm",
            "thorn_armor",
            "mp_pendant",
        ]
        for relic_id in priority:
            if any(choice["id"] == relic_id for choice in choices):
                selected_relic_id = relic_id
                break
        if selected_relic_id is None and choices:
            selected_relic_id = choices[0]["id"]

    battle_engine.upgrade_battle_and_advance(
        battle["battle_id"],
        hp_points=hp_points,
        atk_points=atk_points,
        def_points=def_points,
        mp_points=mp_points,
        upgrade_skill=bool(reward["skill_points"]),
        selected_relic_id=selected_relic_id,
    )
    return BATTLE_SESSIONS[battle["battle_id"]]


def _simulate_tower(seed, difficulty):
    random.seed(seed)
    battle_engine.random.seed(seed)
    BATTLE_SESSIONS.clear()
    battle = battle_engine.start_new_battle(
        StartBattleRequest(
            player_name="Kiểm thử",
            character_type="warrior",
            difficulty=difficulty,
        )
    )

    stage_rows = []
    for stage in range(1, 22):
        battle["status"] = "ongoing"
        battle["stage"] = stage
        battle["turn_count"] = 0
        battle["player"]["hp"] = battle["player"]["max_hp"]
        battle["player"]["mp"] = battle["player"]["max_mp"]
        battle["bot"] = battle_engine.create_enemy_for_stage(
            stage,
            difficulty,
            battle["bot"].get("enemy_id"),
        )
        turns = 0
        strongest_hit = 0

        while battle["status"] == "ongoing" and turns < 200:
            turns += 1
            player = battle["player"]
            bot = battle["bot"]

            if player["hp"] / player["max_hp"] <= 0.55 and player["potions"] > 0:
                action = "heal"
            elif bot["is_boss"] and turns % 2 == 0:
                action = "defend"
            elif player["mp"] >= player["skill_mp_cost"]:
                action = "skill"
            elif player["potions"] > 0 and player["hp"] < player["max_hp"]:
                action = "heal"
            else:
                action = "attack"

            result = battle_engine.process_player_action(battle["battle_id"], action)
            battle = BATTLE_SESSIONS[battle["battle_id"]]

            if bot["is_boss"]:
                for event in result["events"]:
                    if (
                        event["phase"] == "bot"
                        and event["target"] == "player"
                        and event["type"] == "damage"
                    ):
                        strongest_hit = max(strongest_hit, event["amount"])

        won = battle["status"] == "player_win"
        stage_rows.append(
            {
                "stage": stage,
                "won": won,
                "turns": turns,
                "hp": battle["player"]["hp"],
                "max_hp": battle["player"]["max_hp"],
                "strongest_hit": strongest_hit,
            }
        )

        battle["status"] = "player_win"
        battle["reward"] = calculate_stage_reward(
            stage=stage,
            player_hp=battle["player"]["max_hp"],
            player_max_hp=battle["player"]["max_hp"],
            difficulty=difficulty,
        )
        if battle["reward"]["is_boss"]:
            battle["reward"]["relic_choices"] = roll_boss_relics(
                battle["player"].get("relics", [])
            )
        battle = _allocate_upgrade(battle)

    return stage_rows


def test_player_heal_formula_low_and_high_max_hp():
    assert calculate_player_heal_amount(50) == 30
    assert calculate_player_heal_amount(100) == 35
    assert calculate_player_heal_amount(300) == 105
    assert calculate_player_heal_amount(20) == 20


def test_segmented_enemy_scaling_at_stage_9_10_18_21():
    stage_9_hp, stage_9_atk, stage_9_def = _get_base_enemy_stats(9)
    stage_9 = {"hp": stage_9_hp, "atk": stage_9_atk, "def_": stage_9_def}
    stage_10 = generate_enemy(10)

    assert stage_9["hp"] == stage_9_hp
    assert stage_9["atk"] == stage_9_atk
    assert stage_9["def_"] == stage_9_def
    assert stage_10["hp"] == round(stage_9_hp * 1.10)
    assert stage_10["atk"] == round(stage_9_atk * 1.08)
    assert stage_10["def_"] == round(stage_9_def * 1.08)

    stage_18 = generate_enemy(18)
    stage_21 = generate_enemy(21)
    assert stage_18["is_boss"] is True
    assert stage_18["sin_id"] == "lust"
    assert stage_18["potions"] == 1
    assert stage_21["is_boss"] is True
    assert stage_21["sin_id"] == "sloth"
    assert stage_21["potions"] == 2

    hp_18 = round(stage_9_hp * (1.10 ** 9))
    atk_18 = round(stage_9_atk * (1.08 ** 9))
    def_18 = round(stage_9_def * (1.08 ** 9))
    assert stage_18["hp"] == round(hp_18 * 1.30)
    assert stage_18["atk"] == round(atk_18 * 1.35)
    assert stage_18["def_"] == round(def_18 * 1.20)


def test_boss_heal_constants_and_potions():
    assert BOSS_HEAL_PERCENT == 0.15
    assert round(generate_enemy(3)["max_hp"] * BOSS_HEAL_PERCENT) > 0
    assert generate_enemy(3)["potions"] == 1
    assert generate_enemy(21)["potions"] == 2


@pytest.mark.parametrize("difficulty", ["easy", "normal", "nightmare"])
def test_fixed_seed_tower_simulation(difficulty):
    rows = _simulate_tower(153, difficulty)
    print(
        "\nSeed 153 - Mode | Stage | Result | Turns | HP left | "
        "Strongest hit | Hit/Max HP"
    )
    for row in rows:
        ratio = (
            row["strongest_hit"] / row["max_hp"]
            if row["max_hp"] > 0 else 0
        )
        print(
            f"{difficulty} | {row['stage']} | "
            f"{'win' if row['won'] else 'loss'} | {row['turns']} | "
            f"{row['hp']} | {row['strongest_hit']} | {ratio:.3f}"
        )
        if row["strongest_hit"] > 0:
            assert row["strongest_hit"] < row["max_hp"]

    if difficulty == "normal":
        assert rows[-1]["won"]


def test_hundred_seed_tower_statistics():
    summaries = {}
    all_rows = {}

    for difficulty in ("easy", "normal", "nightmare"):
        wins_by_stage = [0] * 21
        turns_by_stage = [[] for _ in range(21)]
        strongest_hits = []
        strongest_ratios = []

        for seed in range(100):
            rows = _simulate_tower(seed, difficulty)
            all_rows[(difficulty, seed)] = rows
            for row in rows:
                index = row["stage"] - 1
                wins_by_stage[index] += int(row["won"])
                turns_by_stage[index].append(row["turns"])
                if row["strongest_hit"] > 0:
                    strongest_hits.append(row["strongest_hit"])
                    strongest_ratios.append(
                        row["strongest_hit"] / row["max_hp"]
                    )

        summaries[difficulty] = (
            wins_by_stage,
            turns_by_stage,
            strongest_hits,
            strongest_ratios,
        )

    print(
        "\n100 seeds - Mode | Stage | Win rate | Average turns | "
        "Strongest enemy hit / Player Max HP"
    )
    for difficulty in ("easy", "normal", "nightmare"):
        wins_by_stage, turns_by_stage, strongest_hits, strongest_ratios = (
            summaries[difficulty]
        )
        for stage in range(1, 22):
            index = stage - 1
            avg_turns = (
                sum(turns_by_stage[index]) / len(turns_by_stage[index])
                if turns_by_stage[index] else 0
            )
            stage_rows = [
                row
                for (mode, _seed), rows in all_rows.items()
                if mode == difficulty
                for row in rows
                if row["stage"] == stage and row["strongest_hit"] > 0
            ]
            stage_hits = [row["strongest_hit"] for row in stage_rows]
            stage_ratios = [
                row["strongest_hit"] / row["max_hp"]
                for row in stage_rows
            ]
            hit_text = (
                f"{max(stage_hits)} / {max(stage_ratios):.3f}"
                if stage_hits else "0 / 0.000"
            )
            print(
                f"{difficulty} | {stage} | {wins_by_stage[index]}% | "
                f"{avg_turns:.1f} | {hit_text}"
            )

    normal_wins_stage_21 = summaries["normal"][0][20]
    assert normal_wins_stage_21 == 100

    for difficulty in ("easy", "normal", "nightmare"):
        strongest_ratios = summaries[difficulty][3]
        if strongest_ratios:
            assert max(strongest_ratios) < 1.0


@pytest.mark.parametrize(
    "hp_growth, atk_def_growth, boss_heal",
    [
        (1.10, 1.08, 0.15),
        (1.11, 1.085, 0.18),
        (1.12, 1.09, 0.20),
    ],
)
def test_balance_candidate_comparison(hp_growth, atk_def_growth, boss_heal):
    stage_generator.LATE_HARD_HP_GROWTH = hp_growth
    stage_generator.LATE_HARD_ATK_GROWTH = atk_def_growth
    stage_generator.LATE_HARD_DEF_GROWTH = atk_def_growth
    battle_engine.BOSS_HEAL_PERCENT = boss_heal

    try:
        target_stages = (9, 12, 15, 18, 21)
        print(
            f"\nCandidate {hp_growth}/{atk_def_growth}/{boss_heal:.2f}"
        )
        for difficulty in ("easy", "normal", "nightmare"):
            win_rates = {}
            for seed in range(100):
                rows = _simulate_tower(seed, difficulty)
                by_stage = {row["stage"]: row for row in rows}
                for stage in target_stages:
                    win_rates.setdefault(stage, 0)
                    win_rates[stage] += int(
                        by_stage[stage]["won"]
                    )
            print(
                difficulty,
                " ".join(
                    f"M{stage}={win_rates[stage]}%"
                    for stage in target_stages
                ),
            )
    finally:
        stage_generator.LATE_HARD_HP_GROWTH = 1.10
        stage_generator.LATE_HARD_ATK_GROWTH = 1.08
        stage_generator.LATE_HARD_DEF_GROWTH = 1.08
        battle_engine.BOSS_HEAL_PERCENT = 0.15

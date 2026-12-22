import threading

import pytest
from fastapi.testclient import TestClient

from main import app
from models.battle_models import ActionResponse, StartBattleRequest
from models.leaderboard_models import LeaderboardCreateRequest, RunStats
from services import battle_engine, leaderboard_service
from services.battle_engine import (
    BATTLE_SESSIONS,
    create_enemy_for_stage,
    process_player_action,
    start_new_battle,
    upgrade_battle_and_advance,
)
from services.leaderboard_service import MAX_STORED_ENTRIES, add_entry, load_entries

client = TestClient(app)


@pytest.fixture(autouse=True)
def isolated_state(tmp_path, monkeypatch):
    BATTLE_SESSIONS.clear()
    path = tmp_path / "leaderboard.json"
    monkeypatch.setattr(leaderboard_service, "LEADERBOARD_FILE", path)
    yield path
    BATTLE_SESSIONS.clear()


def _make_manual_request(name: str, stage: int, damage: int = 100, turns: int = 10):
    return LeaderboardCreateRequest(
        player_name=name,
        character_type="warrior",
        difficulty="normal",
        highest_stage_cleared=stage,
        stats=RunStats(
            total_damage_dealt=damage,
            total_damage_taken=50,
            total_hp_healed=0,
            bosses_defeated=0,
            total_turns=turns,
        ),
    )


def test_run_stats_counts_shield_absorbed_damage_and_ignores_bot_heal(monkeypatch):
    monkeypatch.setattr(battle_engine.random, "uniform", lambda a, b: 1.0)
    monkeypatch.setattr(battle_engine.random, "random", lambda: 0.99)

    battle = start_new_battle(StartBattleRequest(player_name="An", character_type="warrior"))
    battle["bot"] = create_enemy_for_stage(9)  # Boss Tham Lam (Greed)
    battle["bot"]["shield"] = 15
    battle["bot"]["hp"] = 50
    battle["bot"]["max_hp"] = 200
    battle["bot"]["potions"] = 1
    battle["bot"]["def_"] = 0
    battle["player"]["atk"] = 25

    # Người chơi đánh 25 dmg (15 vào khiên + 10 vào HP); Bot còn 40 HP (<30%) nên tự uống bình hồi +60 HP
    response = process_player_action(battle["battle_id"], "attack")
    validated = ActionResponse(**response)

    assert validated.run_stats is not None
    # Tổng sát thương gây ra vẫn đủ 25 dù khiên chặn 15 và Bot tự hồi máu cao hơn HP ban đầu
    assert validated.run_stats.total_damage_dealt == 25
    assert validated.run_stats.total_turns == 1
    assert response["bot"]["hp"] > 50


def test_run_stats_tracks_multi_stage_boss_and_healing(monkeypatch):
    monkeypatch.setattr(battle_engine.random, "uniform", lambda a, b: 1.0)
    monkeypatch.setattr(battle_engine.random, "random", lambda: 0.5)

    battle = start_new_battle(
        StartBattleRequest(player_name="Linh", character_type="warrior", difficulty="easy")
    )
    battle["stage"] = 3
    battle["bot"] = create_enemy_for_stage(3, "easy")
    battle["bot"]["potions"] = 0
    battle["bot"]["def_"] = 0
    battle["player"]["atk"] = 20
    battle["player"]["hp"] = 60

    # Lượt 1: hồi máu bằng bình, chịu 1 đòn đánh thường từ Boss
    battle["bot"]["atk"] = 15
    battle["player"]["def_"] = 5
    heal_res = process_player_action(battle["battle_id"], "heal")
    assert heal_res["run_stats"]["total_hp_healed"] > 0
    assert heal_res["run_stats"]["total_damage_taken"] > 0
    assert heal_res["run_stats"]["total_turns"] == 1

    # Lượt 2: hạ Boss Màn 3
    battle["bot"]["hp"] = 10
    win_res = process_player_action(battle["battle_id"], "attack")
    assert win_res["status"] == "player_win"
    assert win_res["highest_stage_cleared"] == 3
    assert win_res["run_stats"]["bosses_defeated"] == 1
    assert win_res["run_stats"]["total_turns"] == 2

    # Nâng cấp sang Màn 4 và thua trận
    upgrade_res = upgrade_battle_and_advance(battle["battle_id"])
    assert upgrade_res["highest_stage_cleared"] == 3
    assert upgrade_res["run_stats"]["bosses_defeated"] == 1

    battle["player"]["hp"] = 1
    battle["bot"]["hp"] = 500
    battle["bot"]["atk"] = 100
    battle["bot"]["potions"] = 0
    lose_res = process_player_action(battle["battle_id"], "defend")
    assert lose_res["status"] == "bot_win"
    assert lose_res["highest_stage_cleared"] == 3
    assert lose_res["run_stats"]["bosses_defeated"] == 1
    assert lose_res["run_stats"]["total_turns"] == 3


def test_post_leaderboard_with_battle_id_ignores_spoofed_client_stats():
    battle = start_new_battle(
        StartBattleRequest(player_name="Hero", character_type="archer", difficulty="easy")
    )
    battle["status"] = "bot_win"
    battle["stage"] = 4
    battle["highest_stage_cleared"] = 3
    battle["run_stats"] = {
        "total_damage_dealt": 321,
        "total_damage_taken": 140,
        "total_hp_healed": 42,
        "bosses_defeated": 1,
        "total_turns": 15,
    }

    # Client cố tình giả mạo màn 99999, 9999999 sát thương và độ khó nightmare
    response = client.post(
        "/api/leaderboard",
        json={
            "battle_id": battle["battle_id"],
            "player_name": "  Hero Real  ",
            "character_type": "mage",
            "difficulty": "nightmare",
            "highest_stage_cleared": 99999,
            "stats": {
                "total_damage_dealt": 9999999,
                "total_damage_taken": 0,
                "total_hp_healed": 0,
                "bosses_defeated": 999,
                "total_turns": 0,
            },
        },
    )

    assert response.status_code == 200
    entry = response.json()["entry"]
    assert entry["player_name"] == "Hero Real"
    assert entry["character_type"] == "archer"
    assert entry["difficulty"] == "easy"
    assert entry["highest_stage_cleared"] == 3
    assert entry["stats"] == battle["run_stats"]
    assert "battle_id" not in entry


def test_post_leaderboard_with_only_battle_id_and_player_name_succeeds():
    battle = start_new_battle(StartBattleRequest(character_type="mage", difficulty="nightmare"))
    battle["status"] = "bot_win"
    battle["highest_stage_cleared"] = 2
    battle["run_stats"]["total_damage_dealt"] = 180
    battle["run_stats"]["total_turns"] = 9

    response = client.post(
        "/api/leaderboard",
        json={"battle_id": battle["battle_id"], "player_name": "Minh"},
    )

    assert response.status_code == 200
    data = response.json()
    assert data["rank"] == 1
    assert data["entry"]["character_type"] == "mage"
    assert data["entry"]["difficulty"] == "nightmare"
    assert data["entry"]["highest_stage_cleared"] == 2
    assert data["entry"]["stats"]["total_damage_dealt"] == 180


def test_post_leaderboard_battle_id_rejects_missing_unfinished_and_duplicate():
    not_found = client.post(
        "/api/leaderboard",
        json={"battle_id": "khong-ton-tai", "player_name": "An"},
    )
    assert not_found.status_code == 404

    battle = start_new_battle(StartBattleRequest())
    ongoing = client.post(
        "/api/leaderboard",
        json={"battle_id": battle["battle_id"], "player_name": "An"},
    )
    assert ongoing.status_code == 400

    battle["status"] = "player_win"
    mid_run = client.post(
        "/api/leaderboard",
        json={"battle_id": battle["battle_id"], "player_name": "An"},
    )
    assert mid_run.status_code == 400

    battle["status"] = "bot_win"
    first = client.post(
        "/api/leaderboard",
        json={"battle_id": battle["battle_id"], "player_name": "An"},
    )
    second = client.post(
        "/api/leaderboard",
        json={"battle_id": battle["battle_id"], "player_name": "An"},
    )
    assert first.status_code == 200
    assert second.status_code == 409
    assert len(load_entries()) == 1


def test_concurrent_duplicate_battle_id_submissions_only_save_once():
    battle = start_new_battle(StartBattleRequest())
    battle["status"] = "bot_win"
    battle["highest_stage_cleared"] = 4
    battle["run_stats"]["total_damage_dealt"] = 250
    battle["run_stats"]["total_turns"] = 11

    statuses = []
    barrier = threading.Barrier(8)

    def submit():
        barrier.wait()
        res = client.post(
            "/api/leaderboard",
            json={"battle_id": battle["battle_id"], "player_name": "DongThoi"},
        )
        statuses.append(res.status_code)

    threads = [threading.Thread(target=submit) for _ in range(8)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()

    assert statuses.count(200) == 1
    assert statuses.count(409) == 7
    assert len(load_entries()) == 1


def test_concurrent_reads_and_writes_are_safe_with_rlock():
    # Xác nhận _WRITE_LOCK là RLock (acquire lồng nhau trong cùng thread không deadlock)
    with leaderboard_service._WRITE_LOCK:
        with leaderboard_service._WRITE_LOCK:
            pass

    errors = []

    def writer(index: int):
        try:
            for step in range(5):
                res = client.post(
                    "/api/leaderboard",
                    json=_make_manual_request(
                        name=f"w{index}_{step}",
                        stage=index + step,
                    ).model_dump(),
                )
                assert res.status_code == 200
        except Exception as error:
            errors.append(error)

    def reader():
        try:
            for _ in range(10):
                res = client.get("/api/leaderboard")
                assert res.status_code == 200
        except Exception as error:
            errors.append(error)

    threads = [threading.Thread(target=writer, args=(i,)) for i in range(6)] + [
        threading.Thread(target=reader) for _ in range(6)
    ]
    for t in threads:
        t.start()
    for t in threads:
        t.join()

    assert errors == []
    assert len(load_entries()) == 30


def test_leaderboard_prunes_storage_to_top_100_entries(monkeypatch):
    assert MAX_STORED_ENTRIES == 100
    monkeypatch.setattr(leaderboard_service, "MAX_STORED_ENTRIES", 10)

    for stage in range(1, 16):
        add_entry(_make_manual_request(name=f"p{stage}", stage=stage))

    stored = load_entries()
    assert len(stored) == 10
    assert min(entry.highest_stage_cleared for entry in stored) == 6
    assert max(entry.highest_stage_cleared for entry in stored) == 15

    # Bản ghi hạng thấp hơn giới hạn vẫn trả về đúng thứ hạng 11 và không làm vượt quá giới hạn lưu
    _, low_rank = add_entry(_make_manual_request(name="low", stage=0, damage=0, turns=99))
    assert low_rank == 11
    assert len(load_entries()) == 10

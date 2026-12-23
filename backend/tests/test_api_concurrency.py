"""SB-175: gửi request đồng thời vào API trận đấu và bảng xếp hạng.

Các đoạn đọc-rồi-ghi được làm chậm có chủ đích để nếu thiếu khóa thì race condition lộ ra
ở mọi lần chạy, thay vì phụ thuộc may rủi vào bộ lập lịch luồng.
"""

import json
import threading
import time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from main import app
from services import battle_engine, leaderboard_service
from services.battle_engine import BATTLE_SESSIONS

WORKERS = 8
TIMEOUT_SECONDS = 30
HUGE_HP = 1_000_000


class WindowsLikePath(type(Path())):
    """Giả lập Windows: đọc file chậm và ghi nhận lúc file đang được mở."""

    open_readers = 0
    _guard = threading.Lock()

    def read_text(self, *args, **kwargs):
        cls = type(self)
        with cls._guard:
            cls.open_readers += 1
        try:
            text = super().read_text(*args, **kwargs)
            time.sleep(0.002)
            return text
        finally:
            with cls._guard:
                cls.open_readers -= 1


@pytest.fixture(autouse=True)
def isolated_state(tmp_path, monkeypatch):
    """Không đụng tới leaderboard.json thật và dùng quy tắc khóa file của Windows."""
    leaderboard_file = WindowsLikePath(tmp_path / "leaderboard.json")
    real_replace = leaderboard_service.os.replace

    def windows_replace(source, target):
        # Windows từ chối os.replace() khi file đích đang được mở; Linux/macOS thì không.
        if WindowsLikePath.open_readers:
            raise PermissionError(13, "Access is denied", str(target))
        real_replace(source, target)

    monkeypatch.setattr(leaderboard_service, "LEADERBOARD_FILE", leaderboard_file)
    monkeypatch.setattr(leaderboard_service.os, "replace", windows_replace)
    BATTLE_SESSIONS.clear()
    yield leaderboard_file
    BATTLE_SESSIONS.clear()


def _slow_down(monkeypatch, function_name):
    original = getattr(battle_engine, function_name)

    def slow(*args, **kwargs):
        time.sleep(0.01)
        return original(*args, **kwargs)

    monkeypatch.setattr(battle_engine, function_name, slow)


def _send_together(requests):
    """Gửi mọi request (method, path, json) cùng một thời điểm, giữ nguyên thứ tự kết quả."""
    barrier = threading.Barrier(len(requests))

    def send(request):
        method, path, payload = request
        # Trả về HTTP 500 thay vì ném exception, giống những gì client thật nhận được
        client = TestClient(app, raise_server_exceptions=False)
        barrier.wait(timeout=TIMEOUT_SECONDS)
        return client.request(method, path, json=payload)

    with ThreadPoolExecutor(max_workers=len(requests)) as executor:
        futures = [executor.submit(send, request) for request in requests]
        return [future.result(timeout=TIMEOUT_SECONDS) for future in futures]


def _start_battle():
    response = TestClient(app).post("/api/battle/start", json={"player_name": "An"})
    assert response.status_code == 200
    return BATTLE_SESSIONS[response.json()["battle_id"]]


def _action(battle, action="attack"):
    return ("POST", "/api/battle/action", {"battle_id": battle["battle_id"], "action": action})


def _upgrade(battle, **choice):
    return ("POST", "/api/battle/upgrade", {"battle_id": battle["battle_id"], **choice})


def _win_boss_stage(battle):
    battle["stage"] = 3
    battle["bot"] = battle_engine.create_enemy_for_stage(3)
    battle["bot"]["hp"] = 1
    battle_engine.process_player_action(battle["battle_id"], "attack")
    assert battle["status"] == "player_win"
    return battle["reward"]


def _manual_record(name, stage):
    return (
        "POST",
        "/api/leaderboard",
        {
            "player_name": name,
            "character_type": "warrior",
            "highest_stage_cleared": stage,
            "stats": {
                "total_damage_dealt": 100,
                "total_damage_taken": 50,
                "total_hp_healed": 0,
                "bosses_defeated": 0,
                "total_turns": 10,
            },
        },
    )


GET_LEADERBOARD = ("GET", "/api/leaderboard", None)


def _status_counts(responses):
    return Counter(response.status_code for response in responses)


def test_simultaneous_actions_never_lose_a_turn(monkeypatch):
    _slow_down(monkeypatch, "_execute_bot_turn")
    battle = _start_battle()
    for side in ("player", "bot"):
        battle[side].update(hp=HUGE_HP, max_hp=HUGE_HP)

    responses = _send_together([_action(battle) for _ in range(WORKERS)])

    assert _status_counts(responses) == {200: WORKERS}
    # Mỗi request là một lượt riêng: không có hai request nào cùng xử lý một lượt
    assert sorted(r.json()["turn_count"] for r in responses) == list(range(1, WORKERS + 1))
    assert battle["turn_count"] == WORKERS
    assert battle["run_stats"]["total_turns"] == WORKERS
    # HP trong response phải là HP của chính lượt đó, không lẫn dữ liệu của lượt sau
    for response in responses:
        data = response.json()
        for side in ("player", "bot"):
            assert data[side]["hp"] == data["hud_phases"]["bot"][side]["hp"]


def test_simultaneous_finishing_blows_win_only_once(monkeypatch):
    _slow_down(monkeypatch, "_capture_combat_hud")
    battle = _start_battle()
    battle["bot"]["hp"] = 1

    responses = _send_together([_action(battle) for _ in range(WORKERS)])

    assert _status_counts(responses) == {200: 1, 400: WORKERS - 1}
    assert battle["status"] == "player_win"
    assert battle["run_stats"]["total_turns"] == 1
    assert battle["highest_stage_cleared"] == 1


def test_simultaneous_upgrades_grant_boss_reward_only_once(monkeypatch):
    battle = _start_battle()
    reward = _win_boss_stage(battle)
    relic_ids = [relic["id"] for relic in reward["relic_choices"]]
    max_hp, skill_level = battle["player"]["max_hp"], battle["player"]["skill_level"]
    _slow_down(monkeypatch, "create_enemy_for_stage")

    # Các request chọn Cổ vật khác nhau nên không thể dựa vào lỗi "đã sở hữu" để chặn trùng
    responses = _send_together([
        _upgrade(
            battle,
            hp_points=1,
            upgrade_skill=True,
            selected_relic_id=relic_ids[index % len(relic_ids)],
        )
        for index in range(WORKERS)
    ])

    assert _status_counts(responses) == {200: 1, 400: WORKERS - 1}
    assert battle["stage"] == 4
    assert battle["player"]["max_hp"] == max_hp + battle_engine.HP_PER_POTENTIAL_POINT
    assert battle["player"]["skill_level"] == skill_level + 1
    assert len(battle["player"]["relics"]) == 1


def test_action_and_upgrade_on_same_battle_do_not_interleave(monkeypatch):
    battle = _start_battle()
    _win_boss_stage(battle)
    turns_before = battle["turn_count"]
    _slow_down(monkeypatch, "create_enemy_for_stage")
    _slow_down(monkeypatch, "_execute_bot_turn")

    responses = _send_together(
        [_upgrade(battle, atk_points=1) for _ in range(WORKERS // 2)]
        + [_action(battle, "defend") for _ in range(WORKERS // 2)]
    )
    upgrades, actions = responses[: WORKERS // 2], responses[WORKERS // 2:]

    assert _status_counts(upgrades) == {200: 1, 400: WORKERS // 2 - 1}
    # Hành động tới trước khi nâng cấp bị từ chối, tới sau thì đánh ở màn mới
    assert set(_status_counts(actions)) <= {200, 400}
    assert battle["stage"] == 4
    assert battle["turn_count"] == turns_before + _status_counts(actions)[200]


def test_leaderboard_reads_and_writes_have_no_permission_error(isolated_state):
    names = [f"p{index}" for index in range(12)]
    requests = []
    for index, name in enumerate(names):
        requests += [_manual_record(name, index), GET_LEADERBOARD]

    responses = _send_together(requests)

    assert _status_counts(responses) == {200: len(requests)}, [
        response.text for response in responses if response.status_code != 200
    ]
    # Không mất bản ghi nào, file JSON còn nguyên vẹn và không sót file tạm
    stored = json.loads(isolated_state.read_text(encoding="utf-8"))
    assert sorted(entry["player_name"] for entry in stored) == sorted(names)
    assert [path.name for path in isolated_state.parent.iterdir()] == ["leaderboard.json"]
    for response in responses[1::2]:
        ranked = response.json()
        stages = [row["entry"]["highest_stage_cleared"] for row in ranked]
        assert stages == sorted(stages, reverse=True)


def test_all_endpoints_together_keep_every_battle_isolated(monkeypatch, isolated_state):
    _slow_down(monkeypatch, "create_enemy_for_stage")
    _slow_down(monkeypatch, "_execute_bot_turn")
    fighting = [_start_battle() for _ in range(3)]
    for battle in fighting:
        for side in ("player", "bot"):
            battle[side].update(hp=HUGE_HP, max_hp=HUGE_HP)
    won = [_start_battle() for _ in range(3)]
    for battle in won:
        _win_boss_stage(battle)
    lost = [_start_battle() for _ in range(3)]
    for battle in lost:
        battle["status"] = "bot_win"

    groups = {
        "action": [_action(battle) for battle in fighting for _ in range(3)],
        "upgrade": [_upgrade(battle, def_points=1) for battle in won for _ in range(2)],
        "submit": [
            ("POST", "/api/leaderboard", {
                "player_name": f"lost{index}", "battle_id": battle["battle_id"],
            })
            for index, battle in enumerate(lost)
            for _ in range(2)
        ],
        "read": [GET_LEADERBOARD] * 6,
    }
    responses = iter(_send_together([r for group in groups.values() for r in group]))
    counts = {
        name: _status_counts([next(responses) for _ in group])
        for name, group in groups.items()
    }

    assert counts == {
        "action": {200: 9},
        "upgrade": {200: 3, 400: 3},
        "submit": {200: 3, 409: 3},
        "read": {200: 6},
    }
    assert [battle["turn_count"] for battle in fighting] == [3, 3, 3]
    assert [battle["stage"] for battle in won] == [4, 4, 4]
    stored = json.loads(isolated_state.read_text(encoding="utf-8"))
    assert sorted(entry["player_name"] for entry in stored) == ["lost0", "lost1", "lost2"]


def test_action_response_is_not_changed_by_a_later_action():
    battle = _start_battle()
    for side in ("player", "bot"):
        battle[side].update(hp=HUGE_HP, max_hp=HUGE_HP)

    first = battle_engine.process_player_action(battle["battle_id"], "attack")
    bot_hp_after_first_turn = first["bot"]["hp"]
    battle_engine.process_player_action(battle["battle_id"], "attack")

    assert first["bot"]["hp"] == bot_hp_after_first_turn

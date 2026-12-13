import json
import threading

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pydantic import ValidationError

from models.leaderboard_models import LeaderboardCreateRequest
from routers.leaderboard import router as leaderboard_router
from services import leaderboard_service
from services.leaderboard_service import (
    TOP_LIMIT,
    LeaderboardStorageError,
    add_entry,
    get_top_entries,
    load_entries,
    sort_entries,
)

app = FastAPI()
app.include_router(leaderboard_router)
client = TestClient(app)

STAT_FIELDS = [
    "total_damage_dealt",
    "total_damage_taken",
    "total_hp_healed",
    "bosses_defeated",
    "total_turns",
]


@pytest.fixture(autouse=True)
def temp_leaderboard_file(tmp_path, monkeypatch):
    """Mỗi test dùng một file tạm, không bao giờ đụng tới backend/data/leaderboard.json thật."""
    path = tmp_path / "leaderboard.json"
    monkeypatch.setattr(leaderboard_service, "LEADERBOARD_FILE", path)
    return path


def make_payload(
    name="Player",
    character_type="warrior",
    difficulty="normal",
    stage=1,
    damage=100,
    turns=10,
):
    return {
        "player_name": name,
        "character_type": character_type,
        "difficulty": difficulty,
        "highest_stage_cleared": stage,
        "stats": {
            "total_damage_dealt": damage,
            "total_damage_taken": 50,
            "total_hp_healed": 5,
            "bosses_defeated": 0,
            "total_turns": turns,
        },
    }


def make_request(**kwargs):
    return LeaderboardCreateRequest(**make_payload(**kwargs))


def ranked_names():
    return [entry.player_name for entry in sort_entries(load_entries())]


# ---------------------------------------------------------------
# 1. Kiểm tra dữ liệu đầu vào (schema)
# ---------------------------------------------------------------


def test_request_accepts_valid_payload():
    request = LeaderboardCreateRequest(**make_payload(name="An", stage=7))

    assert request.player_name == "An"
    assert request.character_type == "warrior"
    assert request.highest_stage_cleared == 7
    assert request.stats.total_damage_dealt == 100


def test_difficulty_defaults_to_normal_when_missing():
    payload = make_payload()
    del payload["difficulty"]

    assert LeaderboardCreateRequest(**payload).difficulty == "normal"


def test_player_name_is_stripped():
    assert make_request(name="  An  ").player_name == "An"


@pytest.mark.parametrize("name", ["", "   "])
def test_player_name_cannot_be_blank(name):
    with pytest.raises(ValidationError):
        make_request(name=name)


def test_player_name_is_limited_to_20_characters():
    assert make_request(name="a" * 20).player_name == "a" * 20

    with pytest.raises(ValidationError):
        make_request(name="a" * 21)


@pytest.mark.parametrize(
    "field, value",
    [("character_type", "ninja"), ("difficulty", "hard")],
)
def test_unknown_choices_are_rejected(field, value):
    payload = make_payload()
    payload[field] = value

    with pytest.raises(ValidationError):
        LeaderboardCreateRequest(**payload)


@pytest.mark.parametrize("field", ["player_name", "character_type", "highest_stage_cleared", "stats"])
def test_missing_required_field_is_rejected(field):
    payload = make_payload()
    del payload[field]

    with pytest.raises(ValidationError):
        LeaderboardCreateRequest(**payload)


def test_stage_zero_is_allowed_but_negative_or_text_is_not():
    assert make_request(stage=0).highest_stage_cleared == 0

    with pytest.raises(ValidationError):
        make_request(stage=-1)
    with pytest.raises(ValidationError):
        make_request(stage="abc")


@pytest.mark.parametrize("field", STAT_FIELDS)
def test_negative_stat_is_rejected(field):
    payload = make_payload()
    payload["stats"][field] = -1

    with pytest.raises(ValidationError):
        LeaderboardCreateRequest(**payload)


@pytest.mark.parametrize("field", STAT_FIELDS)
def test_missing_stat_is_rejected(field):
    payload = make_payload()
    del payload["stats"][field]

    with pytest.raises(ValidationError):
        LeaderboardCreateRequest(**payload)


# ---------------------------------------------------------------
# 2. Thứ tự xếp hạng và đồng hạng
# ---------------------------------------------------------------


def test_higher_stage_ranks_first():
    add_entry(make_request(name="thap", stage=3))
    add_entry(make_request(name="cao", stage=9))
    add_entry(make_request(name="giua", stage=5))

    assert ranked_names() == ["cao", "giua", "thap"]


def test_same_stage_more_damage_ranks_first():
    add_entry(make_request(name="it_dame", stage=5, damage=100))
    add_entry(make_request(name="nhieu_dame", stage=5, damage=400))

    assert ranked_names() == ["nhieu_dame", "it_dame"]


def test_same_stage_and_damage_fewer_turns_ranks_first():
    add_entry(make_request(name="nhieu_luot", stage=5, damage=200, turns=60))
    add_entry(make_request(name="it_luot", stage=5, damage=200, turns=20))

    assert ranked_names() == ["it_luot", "nhieu_luot"]


def test_stage_counts_more_than_damage_and_damage_more_than_turns():
    add_entry(make_request(name="man_thap_dame_cao", stage=4, damage=9999, turns=1))
    add_entry(make_request(name="man_cao", stage=5, damage=10, turns=999))
    add_entry(make_request(name="dame_it_luot", stage=4, damage=100, turns=5))
    add_entry(make_request(name="dame_nhieu_luot", stage=4, damage=300, turns=500))

    assert ranked_names() == [
        "man_cao",
        "man_thap_dame_cao",
        "dame_nhieu_luot",
        "dame_it_luot",
    ]


def test_complete_tie_keeps_the_order_they_were_saved():
    for name in ["dau", "giua", "cuoi"]:
        add_entry(make_request(name=name))

    assert ranked_names() == ["dau", "giua", "cuoi"]


def test_add_entry_returns_rank_one_on_empty_board():
    _, rank = add_entry(make_request())

    assert rank == 1


def test_add_entry_rank_follows_position_on_the_whole_board():
    ranks = [
        add_entry(make_request(name="a", stage=5))[1],  # bảng: a
        add_entry(make_request(name="b", stage=9))[1],  # bảng: b, a
        add_entry(make_request(name="c", stage=1))[1],  # bảng: b, a, c
        add_entry(make_request(name="d", stage=5))[1],  # hòa hoàn toàn với a: lưu sau nên đứng dưới a
    ]

    assert ranks == [1, 1, 3, 3]


# ---------------------------------------------------------------
# 3. Đọc/ghi file leaderboard.json
# ---------------------------------------------------------------


def test_load_creates_empty_file_when_missing(temp_leaderboard_file):
    assert not temp_leaderboard_file.exists()

    assert load_entries() == []
    assert json.loads(temp_leaderboard_file.read_text(encoding="utf-8")) == []


def test_blank_file_is_treated_as_empty(temp_leaderboard_file):
    temp_leaderboard_file.write_text("  \n", encoding="utf-8")

    assert load_entries() == []


def test_file_with_bom_can_be_read(temp_leaderboard_file):
    temp_leaderboard_file.write_bytes("﻿[]".encode("utf-8"))

    assert load_entries() == []


def test_saved_data_is_intact_after_reading_the_file_again():
    saved = [
        add_entry(make_request(name=f"p{i}", stage=i, damage=i * 10, turns=i + 1))[0]
        for i in range(1, 4)
    ]

    assert load_entries() == saved


def test_new_record_does_not_change_older_records():
    first, _ = add_entry(make_request(name="cu"))
    before = load_entries()

    add_entry(make_request(name="moi"))
    after = load_entries()

    assert before == [first]
    assert after[0] == first
    assert [entry.player_name for entry in after] == ["cu", "moi"]


def test_file_is_a_json_list_and_keeps_vietnamese_text(temp_leaderboard_file):
    add_entry(make_request(name="Kiếm Sĩ"))

    text = temp_leaderboard_file.read_text(encoding="utf-8")
    data = json.loads(text)

    assert "Kiếm Sĩ" in text  # không bị đổi thành \uXXXX
    assert isinstance(data, list)
    assert data[0]["player_name"] == "Kiếm Sĩ"


def test_each_record_gets_unique_id_and_utc_time():
    first, _ = add_entry(make_request())
    second, _ = add_entry(make_request())

    assert first.id and second.id
    assert first.id != second.id
    assert first.created_at.utcoffset().total_seconds() == 0


def test_saving_leaves_no_temporary_files(tmp_path):
    add_entry(make_request())
    add_entry(make_request())

    assert [path.name for path in tmp_path.iterdir()] == ["leaderboard.json"]


@pytest.mark.parametrize(
    "content",
    ["{not json", '{"a": 1}', '[{"player_name": "x"}]', "123"],
)
def test_broken_file_raises_storage_error(temp_leaderboard_file, content):
    temp_leaderboard_file.write_text(content, encoding="utf-8")

    with pytest.raises(LeaderboardStorageError):
        load_entries()


def test_broken_file_is_not_overwritten_when_saving(temp_leaderboard_file):
    temp_leaderboard_file.write_text("{not json", encoding="utf-8")

    with pytest.raises(LeaderboardStorageError):
        add_entry(make_request())

    assert temp_leaderboard_file.read_text(encoding="utf-8") == "{not json"


def test_simultaneous_saves_do_not_lose_records():
    thread_count = 20
    errors = []

    def save_one(index):
        try:
            add_entry(make_request(name=f"p{index}", stage=index))
        except Exception as error:  # gom lỗi lại để báo ở cuối test
            errors.append(error)

    threads = [threading.Thread(target=save_one, args=(i,)) for i in range(thread_count)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()

    entries = load_entries()
    assert errors == []
    assert len(entries) == thread_count
    assert len({entry.id for entry in entries}) == thread_count


# ---------------------------------------------------------------
# 4. Lấy Top 10 và bộ lọc (service)
# ---------------------------------------------------------------


def test_top_limit_is_ten():
    assert TOP_LIMIT == 10


def test_top_entries_is_empty_on_empty_board():
    assert get_top_entries() == []


def test_top_entries_returns_only_the_ten_best():
    for stage in range(1, 16):
        add_entry(make_request(name=f"p{stage}", stage=stage))

    top = get_top_entries()

    assert [entry.highest_stage_cleared for entry in top] == list(range(15, 5, -1))


def test_top_entries_returns_all_when_fewer_than_ten():
    for stage in range(1, 4):
        add_entry(make_request(stage=stage))

    assert len(get_top_entries()) == 3


def test_top_entries_accepts_a_custom_limit():
    for stage in range(1, 6):
        add_entry(make_request(stage=stage))

    assert [entry.highest_stage_cleared for entry in get_top_entries(limit=2)] == [5, 4]


def add_mixed_records():
    add_entry(make_request(name="easy_warrior", character_type="warrior", difficulty="easy", stage=3))
    add_entry(make_request(name="normal_archer", character_type="archer", difficulty="normal", stage=5))
    add_entry(make_request(name="night_mage", character_type="mage", difficulty="nightmare", stage=4))
    add_entry(make_request(name="normal_warrior", character_type="warrior", difficulty="normal", stage=2))


def test_filter_by_difficulty():
    add_mixed_records()

    names = [entry.player_name for entry in get_top_entries(difficulty="normal")]

    assert names == ["normal_archer", "normal_warrior"]


def test_filter_by_character_type():
    add_mixed_records()

    names = [entry.player_name for entry in get_top_entries(character_type="warrior")]

    assert names == ["easy_warrior", "normal_warrior"]


def test_filter_by_difficulty_and_character_type_together():
    add_mixed_records()

    names = [
        entry.player_name
        for entry in get_top_entries(difficulty="normal", character_type="warrior")
    ]

    assert names == ["normal_warrior"]


def test_filter_without_match_returns_empty_list():
    add_mixed_records()

    assert get_top_entries(difficulty="easy", character_type="mage") == []


def test_filter_is_applied_before_the_top_ten_cut():
    for stage in range(20, 32):
        add_entry(make_request(name=f"normal{stage}", difficulty="normal", stage=stage))
    add_entry(make_request(name="easy_low", difficulty="easy", stage=1))

    names = [entry.player_name for entry in get_top_entries(difficulty="easy")]

    assert names == ["easy_low"]


# ---------------------------------------------------------------
# 5. POST /api/leaderboard
# ---------------------------------------------------------------


def test_post_saves_entry_and_returns_rank(temp_leaderboard_file):
    payload = make_payload(name="An", character_type="mage", difficulty="easy", stage=4)

    response = client.post("/api/leaderboard", json=payload)

    assert response.status_code == 200
    data = response.json()
    assert data["rank"] == 1
    entry = data["entry"]
    assert entry["player_name"] == "An"
    assert entry["character_type"] == "mage"
    assert entry["difficulty"] == "easy"
    assert entry["highest_stage_cleared"] == 4
    assert entry["stats"] == payload["stats"]
    assert entry["id"]
    assert entry["created_at"]
    assert [saved.id for saved in load_entries()] == [entry["id"]]


def test_post_rank_depends_on_existing_records():
    ranks = [
        client.post("/api/leaderboard", json=make_payload(stage=stage)).json()["rank"]
        for stage in (5, 9, 2)
    ]

    assert ranks == [1, 1, 3]


def test_post_uses_normal_difficulty_when_missing():
    payload = make_payload()
    del payload["difficulty"]

    response = client.post("/api/leaderboard", json=payload)

    assert response.status_code == 200
    assert response.json()["entry"]["difficulty"] == "normal"


def payload_with(**changes):
    payload = make_payload()
    payload.update(changes)
    return payload


INVALID_PAYLOADS = {
    "ten_rong": payload_with(player_name=""),
    "ten_toan_dau_cach": payload_with(player_name="   "),
    "ten_qua_dai": payload_with(player_name="a" * 21),
    "nhan_vat_la": payload_with(character_type="ninja"),
    "do_kho_la": payload_with(difficulty="hard"),
    "man_am": payload_with(highest_stage_cleared=-1),
    "thong_ke_am": payload_with(stats={**make_payload()["stats"], "total_turns": -1}),
    "thieu_thong_ke": {key: value for key, value in make_payload().items() if key != "stats"},
}


@pytest.mark.parametrize("payload", list(INVALID_PAYLOADS.values()), ids=list(INVALID_PAYLOADS.keys()))
def test_post_rejects_invalid_payload(payload, temp_leaderboard_file):
    response = client.post("/api/leaderboard", json=payload)

    assert response.status_code == 422
    assert not temp_leaderboard_file.exists()


def test_post_returns_500_and_keeps_file_when_file_is_broken(temp_leaderboard_file):
    temp_leaderboard_file.write_text("{not json", encoding="utf-8")

    response = client.post("/api/leaderboard", json=make_payload())

    assert response.status_code == 500
    assert isinstance(response.json()["detail"], str) and response.json()["detail"]
    assert temp_leaderboard_file.read_text(encoding="utf-8") == "{not json"


# ---------------------------------------------------------------
# 6. GET /api/leaderboard
# ---------------------------------------------------------------


def test_get_returns_empty_list_when_no_records():
    response = client.get("/api/leaderboard")

    assert response.status_code == 200
    assert response.json() == []


def test_get_returns_ranked_entries_best_first():
    for name, stage in [("thap", 2), ("cao", 8), ("giua", 5)]:
        client.post("/api/leaderboard", json=make_payload(name=name, stage=stage))

    response = client.get("/api/leaderboard")

    assert response.status_code == 200
    data = response.json()
    assert [item["rank"] for item in data] == [1, 2, 3]
    assert [item["entry"]["player_name"] for item in data] == ["cao", "giua", "thap"]
    assert set(data[0].keys()) == {"rank", "entry"}
    assert data[0]["entry"]["highest_stage_cleared"] == 8


def test_get_returns_at_most_ten_records():
    for stage in range(1, 13):
        client.post("/api/leaderboard", json=make_payload(stage=stage))

    data = client.get("/api/leaderboard").json()

    assert len(data) == 10
    assert [item["rank"] for item in data] == list(range(1, 11))
    assert data[0]["entry"]["highest_stage_cleared"] == 12


def test_get_rank_matches_rank_returned_by_post():
    for stage in (5, 9):
        client.post("/api/leaderboard", json=make_payload(stage=stage))
    posted = client.post("/api/leaderboard", json=make_payload(name="vua_luu", stage=7)).json()

    data = client.get("/api/leaderboard").json()

    assert posted["rank"] == 2
    assert data[posted["rank"] - 1]["rank"] == posted["rank"]
    assert data[posted["rank"] - 1]["entry"]["id"] == posted["entry"]["id"]


def test_get_filters_by_difficulty_and_character_type():
    add_mixed_records()

    by_difficulty = client.get("/api/leaderboard", params={"difficulty": "normal"}).json()
    by_character = client.get("/api/leaderboard", params={"character_type": "warrior"}).json()
    by_both = client.get(
        "/api/leaderboard",
        params={"difficulty": "normal", "character_type": "warrior"},
    ).json()

    assert [item["entry"]["player_name"] for item in by_difficulty] == ["normal_archer", "normal_warrior"]
    assert [item["entry"]["player_name"] for item in by_character] == ["easy_warrior", "normal_warrior"]
    assert [item["entry"]["player_name"] for item in by_both] == ["normal_warrior"]


def test_get_rank_restarts_from_one_inside_a_filtered_list():
    add_mixed_records()

    data = client.get("/api/leaderboard", params={"difficulty": "normal"}).json()

    assert [item["rank"] for item in data] == [1, 2]


def test_get_filter_without_match_returns_empty_list():
    add_mixed_records()

    response = client.get(
        "/api/leaderboard",
        params={"difficulty": "easy", "character_type": "mage"},
    )

    assert response.status_code == 200
    assert response.json() == []


@pytest.mark.parametrize(
    "params",
    [
        {"difficulty": "abc"},
        {"character_type": "ninja"},
        {"difficulty": "hard", "character_type": "warrior"},
    ],
)
def test_get_rejects_unknown_filter_value(params):
    response = client.get("/api/leaderboard", params=params)

    assert response.status_code == 422


def test_get_does_not_change_stored_data(temp_leaderboard_file):
    add_mixed_records()
    before = temp_leaderboard_file.read_text(encoding="utf-8")

    client.get("/api/leaderboard")
    client.get("/api/leaderboard", params={"difficulty": "easy"})

    assert temp_leaderboard_file.read_text(encoding="utf-8") == before


def test_get_returns_500_when_file_is_broken(temp_leaderboard_file):
    temp_leaderboard_file.write_text("{not json", encoding="utf-8")

    response = client.get("/api/leaderboard")

    assert response.status_code == 500
    assert isinstance(response.json()["detail"], str) and response.json()["detail"]


# ---------------------------------------------------------------
# 7. Router đã được đăng ký vào app chính (main.py)
# ---------------------------------------------------------------


def test_main_app_serves_leaderboard_routes():
    from main import app as main_app

    main_client = TestClient(main_app)

    saved = main_client.post("/api/leaderboard", json=make_payload(name="An", stage=2))
    board = main_client.get("/api/leaderboard")

    assert saved.status_code == 200
    assert board.status_code == 200
    assert board.json()[0]["entry"]["player_name"] == "An"

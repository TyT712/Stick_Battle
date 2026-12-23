import json
import os
import tempfile
import threading
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import List, Optional, Tuple

from models.leaderboard_models import (
    LeaderboardCreateRequest,
    LeaderboardEntry,
    RunStats,
)
from services.battle_engine import lock_battle_session

# File lưu bảng xếp hạng. Hỗ trợ cấu hình qua biến môi trường LEADERBOARD_FILE
# (VD: gắn Volume /data/leaderboard.json khi deploy Railway/Render).
_DEFAULT_LEADERBOARD_FILE = Path(__file__).resolve().parent.parent / "data" / "leaderboard.json"
_ENV_LEADERBOARD_FILE = os.getenv("LEADERBOARD_FILE", "").strip()
LEADERBOARD_FILE = (
    Path(_ENV_LEADERBOARD_FILE).expanduser()
    if _ENV_LEADERBOARD_FILE
    else _DEFAULT_LEADERBOARD_FILE
)

# RLock bọc cả đọc lẫn ghi để trên Windows không xảy ra PermissionError khi os.replace()
# trùng thời điểm với GET /api/leaderboard, đồng thời tránh deadlock khi add_entry gọi load/save.
_WRITE_LOCK = threading.RLock()

# Số người hiển thị trên bảng xếp hạng và giới hạn bản ghi lưu trữ trong file JSON
TOP_LIMIT = 10
MAX_STORED_ENTRIES = 100


class LeaderboardStorageError(Exception):
    """File leaderboard.json bị hỏng hoặc không đọc/ghi được."""


class LeaderboardBattleError(Exception):
    """Lỗi nghiệp vụ khi xác thực phiên đấu (battle_id) để lưu kỷ lục."""

    def __init__(self, message: str, status_code: int = 400):
        super().__init__(message)
        self.message = message
        self.status_code = status_code


def load_entries() -> List[LeaderboardEntry]:
    """Đọc toàn bộ bản ghi từ file, theo thứ tự đã lưu (chưa xếp hạng).

    - Chưa có file: tự tạo file mới chứa danh sách rỗng.
    - File trống: coi như danh sách rỗng.
    - File hỏng hoặc sai định dạng: báo LeaderboardStorageError, không âm thầm xóa dữ liệu.
    """
    with _WRITE_LOCK:
        if not LEADERBOARD_FILE.exists():
            save_entries([])
            return []

        try:
            text = LEADERBOARD_FILE.read_text(encoding="utf-8-sig").strip()
            if not text:
                return []
            return [LeaderboardEntry.model_validate(item) for item in json.loads(text)]
        except (OSError, ValueError, TypeError) as error:
            raise LeaderboardStorageError(f"Không đọc được leaderboard.json: {error}") from error


def save_entries(entries: List[LeaderboardEntry]) -> None:
    """Ghi toàn bộ bản ghi ra file.

    Ghi vào file tạm rồi mới đổi tên thành leaderboard.json, nên lỗi giữa chừng
    cũng không bao giờ để lại file ghi dở làm mất dữ liệu cũ.
    """
    data = [entry.model_dump(mode="json") for entry in entries]
    temp_path = None
    with _WRITE_LOCK:
        try:
            LEADERBOARD_FILE.parent.mkdir(parents=True, exist_ok=True)
            with tempfile.NamedTemporaryFile(
                mode="w",
                encoding="utf-8",
                dir=LEADERBOARD_FILE.parent,
                prefix="leaderboard_",
                suffix=".tmp",
                delete=False,
            ) as temp_file:
                temp_path = temp_file.name
                json.dump(data, temp_file, ensure_ascii=False, indent=2)
            os.replace(temp_path, LEADERBOARD_FILE)
        except OSError as error:
            if temp_path and os.path.exists(temp_path):
                os.remove(temp_path)
            raise LeaderboardStorageError(f"Không ghi được leaderboard.json: {error}") from error


def sort_entries(entries: List[LeaderboardEntry]) -> List[LeaderboardEntry]:
    """Xếp hạng: màn vượt qua cao nhất đứng trước.

    Hòa màn thì ai gây nhiều sát thương hơn đứng trước, hòa nữa thì ai ít lượt hơn đứng trước.
    Nếu vẫn hòa hoàn toàn, người lưu trước đứng trước (giữ nguyên thứ tự trong file).
    """
    return sorted(
        entries,
        key=lambda entry: (
            -entry.highest_stage_cleared,
            -entry.stats.total_damage_dealt,
            entry.stats.total_turns,
        ),
    )


def _prune_entries(entries: List[LeaderboardEntry]) -> List[LeaderboardEntry]:
    """Giữ tối đa MAX_STORED_ENTRIES bản ghi tốt nhất nhưng bảo toàn thứ tự lưu để phá hòa."""
    if len(entries) <= MAX_STORED_ENTRIES:
        return entries
    keep_ids = {item.id for item in sort_entries(entries)[:MAX_STORED_ENTRIES]}
    return [item for item in entries if item.id in keep_ids]


def add_entry(request: LeaderboardCreateRequest) -> Tuple[LeaderboardEntry, int]:
    """Lưu một kỷ lục mới vào file, trả về (bản ghi đã lưu, thứ hạng vừa đạt được).

    Thứ hạng tính trên toàn bảng theo sort_entries, người đứng đầu là hạng 1.
    Bản ghi mới được thêm vào cuối file (theo thứ tự lưu) và cắt gọn giữ Top 100 tốt nhất.
    """
    entry = LeaderboardEntry(
        player_name=request.player_name,
        character_type=request.character_type,
        difficulty=request.difficulty,
        highest_stage_cleared=request.highest_stage_cleared,
        stats=request.stats,
        id=uuid.uuid4().hex,
        created_at=datetime.now(timezone.utc),
    )

    with _WRITE_LOCK:
        entries = load_entries()
        entries.append(entry)
        rank = next(
            position
            for position, ranked in enumerate(sort_entries(entries), start=1)
            if ranked.id == entry.id
        )
        pruned_entries = _prune_entries(entries)
        save_entries(pruned_entries)

    return entry, rank


def add_entry_from_battle(battle_id: str, player_name: str) -> Tuple[LeaderboardEntry, int]:
    """Xác thực phiên đấu từ BATTLE_SESSIONS và lưu kỷ lục theo số liệu chuẩn phía server."""
    with lock_battle_session(battle_id) as battle:
        if battle is None:
            raise LeaderboardBattleError("Không tìm thấy trận đấu để lưu kỷ lục.", 404)
        if battle.get("status") != "bot_win":
            raise LeaderboardBattleError(
                "Chỉ có thể lưu kỷ lục sau khi lượt chơi đã kết thúc.", 400
            )
        if battle.get("leaderboard_submitted"):
            raise LeaderboardBattleError(
                "Kỷ lục của lượt chơi này đã được lưu trước đó.", 409
            )

        player = battle.get("player") or {}
        character_type = player.get("character_type") or "warrior"
        difficulty = battle.get("difficulty") or "normal"
        raw_stats = battle.get("run_stats") or {}
        stage = max(1, int(battle.get("stage", 1)))
        highest_stage_cleared = max(
            0,
            int(battle.get("highest_stage_cleared", max(0, stage - 1))),
        )

        verified_request = LeaderboardCreateRequest(
            player_name=player_name,
            character_type=character_type,
            difficulty=difficulty,
            highest_stage_cleared=highest_stage_cleared,
            stats=RunStats(
                total_damage_dealt=max(0, int(raw_stats.get("total_damage_dealt", 0))),
                total_damage_taken=max(0, int(raw_stats.get("total_damage_taken", 0))),
                total_hp_healed=max(0, int(raw_stats.get("total_hp_healed", 0))),
                bosses_defeated=max(0, int(raw_stats.get("bosses_defeated", 0))),
                total_turns=max(0, int(raw_stats.get("total_turns", battle.get("turn_count", 0)))),
            ),
        )

        entry, rank = add_entry(verified_request)
        battle["leaderboard_submitted"] = True
        return entry, rank


def get_top_entries(
    difficulty: Optional[str] = None,
    character_type: Optional[str] = None,
    limit: int = TOP_LIMIT,
) -> List[LeaderboardEntry]:
    """Lấy các bản ghi đứng đầu bảng xếp hạng (tối đa `limit`, mặc định Top 10).

    Có thể lọc theo độ khó và/hoặc nhân vật. Không truyền thì không lọc.
    Thứ hạng của mỗi người là vị trí trong danh sách trả về, bắt đầu từ 1.
    """
    entries = load_entries()
    if difficulty is not None:
        entries = [entry for entry in entries if entry.difficulty == difficulty]
    if character_type is not None:
        entries = [entry for entry in entries if entry.character_type == character_type]
    return sort_entries(entries)[:limit]
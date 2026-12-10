import json
import os
import tempfile
from pathlib import Path
from typing import List

from models.leaderboard_models import LeaderboardEntry

# File lưu bảng xếp hạng. Tính đường dẫn từ vị trí file này nên chạy server ở đâu cũng đúng.
LEADERBOARD_FILE = Path(__file__).resolve().parent.parent / "data" / "leaderboard.json"


class LeaderboardStorageError(Exception):
    """File leaderboard.json bị hỏng hoặc không đọc/ghi được."""


def load_entries() -> List[LeaderboardEntry]:
    """Đọc toàn bộ bản ghi từ file, theo thứ tự đã lưu (chưa xếp hạng).

    - Chưa có file: tự tạo file mới chứa danh sách rỗng.
    - File trống: coi như danh sách rỗng.
    - File hỏng hoặc sai định dạng: báo LeaderboardStorageError, không âm thầm xóa dữ liệu.
    """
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
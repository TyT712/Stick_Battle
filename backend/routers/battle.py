import json
from pathlib import Path

from fastapi import APIRouter, HTTPException

router = APIRouter()


@router.get("/api/characters")
def get_characters():
	characters_path = Path(__file__).resolve().parent.parent / "data" / "characters.json"
	if not characters_path.is_file():
		raise HTTPException(
			status_code=404,
			detail="Không tìm thấy dữ liệu nhân vật!",
		)

	with characters_path.open("r", encoding="utf-8") as file:
		return json.load(file)

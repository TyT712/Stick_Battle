import os
from typing import Optional

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
# Lưu ý: Import router theo đúng cấu trúc import của dự án
from routers import battle
from routers import leaderboard

app = FastAPI(title="Stick Battle API")


def get_cors_origins(raw_origins: Optional[str] = None) -> list[str]:
    """Đọc danh sách CORS origins từ biến môi trường CORS_ORIGINS (mặc định ['*'] cho dev)."""
    source = os.getenv("CORS_ORIGINS") if raw_origins is None else raw_origins
    if not source:
        return ["*"]

    origins = [origin.strip() for origin in source.split(",") if origin.strip()]
    return origins or ["*"]


# Không bật allow_credentials=True khi dùng wildcard '*' để tuân thủ chuẩn CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=get_cors_origins(),
    allow_credentials=False,
    allow_methods=["*"],        # Cho phép tất cả các method (GET, POST, OPTIONS...)
    allow_headers=["*"],        # Cho phép tất cả Headers
)

app.include_router(leaderboard.router)
app.include_router(battle.router)

@app.get("/")
def read_root():
    return {"message": "Stick Battle API is running"}

@app.get("/api/health", tags=["System"])
def health_check():
    return {"status": "ok", "service": "Stick Battle API"}

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
# Lưu ý: Import router theo đúng cấu trúc import của dự án
from routers import battle
from routers import leaderboard

app = FastAPI(title="Stick Battle API")

# ✅ Cấu hình CORS mở (Khuyên dùng cho Dev)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],        # Cho phép mọi Frontend/Live Server truy cập
    allow_credentials=True,     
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

# Stick-Battle (Turn-Based PvC)

> Dự án bài tập nhóm xây dựng trò chơi **Stick-Battle đánh theo lượt (PvC — Người đấu với Máy)** bằng **Python FastAPI** và **HTML/CSS/JavaScript (Vanilla ES Modules)**, vận hành theo quy trình **Scrum-Agile**, **Jira** và **GitHub**.

---

## 1. Mục tiêu dự án

- **Mục tiêu quy trình (Trọng tâm):**
  - Vận hành quy trình **Scrum-Agile** (Sprint Planning, Daily Standup, Sprint Review, Sprint Retrospective).
  - Quản lý backlog và tiến độ trên **Jira** (Epic, User Story, Task/Sub-task, Story Points, Scrum Board).
  - Làm việc nhóm chuẩn trên **GitHub** (GitFlow `feature/*` → `develop` → `main`, Commit Convention, Pull Request, Code Review nghiêm khắc, kiểm thử tự động & xử lý Merge Conflict).
- **Mục tiêu sản phẩm:**
  - Hoàn thiện web game **Stick-Battle Turn-Based PvC** tách biệt rõ **Backend (REST API)** và **Frontend (UI, Combat FX, Web Audio API & Event Handling)**, hỗ trợ đầy đủ cả Desktop (`1280×720`) lẫn Mobile (`390×844`).

---

## 2. Mô tả Gameplay (Turn-Based PvC)

### 2.1. Luật chơi cốt lõi
- Người chơi chọn 1 trong 3 lớp chiến binh Stickman và 1 trong 3 chế độ độ khó để leo tháp vô tận qua từng màn chơi (Quái thường có nội tại riêng xen kẽ với **7 Boss Thất Đại Tội**).
- Trò chơi diễn ra **theo lượt (Turn-Based)**:
  1. **Lượt người chơi:** Chọn 1 trong 4 hành động:
     - **Đánh thường (`attack`):** Gây sát thương cơ bản và hồi nhẹ Mana `+5 MP` (không vượt `Max MP`; nút hiển thị `⚔️ Đánh thường (+5 MP)`).
     - **Kỹ năng (`skill`):** Tiêu tốn Mana (`MP`) để tung chiêu đặc trưng theo lớp nhân vật & cấp độ kỹ năng `Lv.L`.
     - **Phòng thủ (`defend`):** Giảm `50%` sát thương nhận vào ở lượt kế tiếp (tối thiểu vẫn nhận `1` sát thương nếu đòn gốc `> 0`) và hồi thêm `+20 MP`.
     - **Hồi máu (`heal`):** Tiêu hao 1 bình máu để hồi `max(30, round(35% Max HP))` HP (không vượt quá `Max HP`, tự khóa nút khi HP đã đầy hoặc hết bình).
  2. **Lượt của Máy (`bot_logic.py` & `battle_engine.py`):**
     - **Quái thường (10 biến thể trong `normal_enemies.json`):** Có hành vi AI theo tính cách, nội tại riêng (chí mạng, hút máu, thiêu đốt nhẹ...) và hồi `30% Max HP` khi dùng bình máu.
     - **Boss Thất Đại Tội (mỗi 3 màn — Màn 3, 6, 9, ...):** Tung kỹ năng đặc trưng theo chu kỳ mỗi **3 lượt** (khi đủ MP) hoặc tự động bùng nổ khi **Phẫn Nộ** đạt `100 Nộ`, kèm **cảnh báo chiêu cuối trước 1 lượt** trên giao diện. Khi hồi máu, Boss hồi `15% Max HP` (tối đa 1 bình; riêng Boss Lười Biếng có 2 bình).
  3. **Kết thúc trận & Tiến trình Leo tháp vô tận:**
     - Bên nào về `HP <= 0` trước sẽ thua (trường hợp đồng quy vu tận do phản đòn ưu tiên `bot_win`).
     - Thắng màn thường nhận **Điểm Tiềm Năng**; thắng màn Boss nhận thêm **Điểm Kỹ Năng** và chọn **1 trong 3 Cổ vật Boss** ngẫu nhiên.
     - Khi thất bại, **tổng số màn đã vượt qua (`highest_stage_cleared`)** cùng thống kê chuẩn phía server được gửi lên **Bảng xếp hạng Top 10**.

### 2.2. Hệ thống nhân vật & Cấp độ kỹ năng (`characters.json`)
Mỗi nhân vật khởi đầu với **Skill Lv.1** và nâng cấp liên tục (`Lv.1 → Lv.2 → Lv.3 → ...`) mỗi khi hạ gục một **Boss**. Với cấp độ kỹ năng hiện tại là `L`:

| Nhân vật | HP | ATK | DEF | MP | Công thức Kỹ năng đặc biệt theo Level (`L`) |
| :--- | :---: | :---: | :---: | :---: | :--- |
| **Kiếm sĩ (`warrior`)** | 120 | 18 | 8 | 50 | *Chém Xoáy (25 MP):* Gây `(180 + 25×(L-1))% ATK`. Từ `Lv.2` trở lên hồi thêm `min(25%, 5%×L)` Max HP |
| **Cung thủ (`archer`)** | 100 | 22 | 4 | 60 | *Tên Xuyên Phá (25 MP):* Gây `(150 + 25×(L-1))% ATK`, bỏ qua 100% DEF. Từ `Lv.2` có tỉ lệ chí mạng `min(100%, 20%×(L-1))` |
| **Pháp sư (`mage`)** | 85 | 25 | 3 | 100 | *Cầu Lửa (30 MP):* Gây `(190 + 25×(L-1))% ATK` + Thiêu đốt `10×L` sát thương/lượt trong 2 lượt (đi qua Khiên Tham Lam & tích Nộ Phẫn Nộ) |

### 2.3. Độ khó, 7 Boss Thất Đại Tội & Cân bằng Leo tháp (`stage_generator.py`, `boss_sins.py`)
- **3 chế độ độ khó:**
  - **Dễ (`easy`):** Chỉ số địch `×0.85`.
  - **Thường (`normal`):** Chỉ số địch `×1.00`.
  - **Ác Mộng (`nightmare`):** Chỉ số địch `×1.25`, thưởng thêm **`+1 Điểm Tiềm Năng`** khi đánh bại mỗi Boss.
- **Đường cong tăng tiến theo màn (Piecewise Scaling):**
  - Màn `1–9`: Tăng nhanh `HP ×1.20`, `ATK ×1.16`, `DEF ×1.15` mỗi màn.
  - Từ Màn `10+`: Giảm độ dốc xuống `HP ×1.10`, `ATK ×1.08`, `DEF ×1.08` giúp game cân bằng, có thể leo xuyên suốt **Màn 1 → 21+** mà không gặp tường chỉ số bất khả thi.
- **7 Boss Thất Đại Tội (lặp lại theo Chu kỳ — `Chu kỳ 2+` từ Màn 24+ với danh hiệu & nhãn Chu kỳ riêng):**
  1. **Màn 3 — Valkov (Kiêu Ngạo / `pride`):** Miễn nhiễm debuff, kỹ năng *Thiên Phạt Độc Tôn* xuyên `30% DEF`.
  2. **Màn 6 — Malakor (Phẫn Nộ / `wrath`):** Tích Nộ khi mất HP; đạt `100 Nộ` tự bùng nổ *Bùng Nổ Cuồng Nộ* không tốn MP và xả toàn bộ Nộ.
  3. **Màn 9 — Avalon (Tham Lam / `greed`):** Tích Khiên đầu lượt khi người chơi còn bình máu hoặc đang phòng thủ; *Của Ngươi Là Của Ta* cướp MP chuyển thành Khiên.
  4. **Màn 12 — Nvidia (Đố Kỵ / `envy`):** Nội tại sao chép chỉ số cao hơn của người chơi (có cooldown 3 lượt) & kỹ năng *Nhân Bản Ganh Tỵ*.
  5. **Màn 15 — Gorgonath (Ham Ăn / `gluttony`):** Hút `30%` sát thương thành HP qua *Nuốt Chửng Sinh Lực* và tăng sức mạnh định kỳ mỗi 2 lượt qua nội tại.
  6. **Màn 18 — Lilithra (Sắc Dục / `lust`):** Gắn *Ấn Ký Phản Bội* trong 2 lượt khiến người chơi chịu sát thương dội ngược khi tấn công.
  7. **Màn 21 — Somnior (Lười Biếng / `sloth`):** *Áp Lực Trì Trệ* xóa buff phòng thủ xuyên giáp và làm suy yếu đòn đánh + vô hiệu hóa chí mạng trong 2 lượt.

### 2.4. Nâng cấp & 8 Cổ vật Boss (`relics.json`, `relic_engine.py`)
Sau mỗi màn thắng, nhân vật được hồi đầy HP, làm mới bình máu, hồi Mana theo từng tầng và mở **Popup Nâng Cấp**:
- **Hồi Mana sau khi vượt màn (tính trên `Max MP` mới, sau khi cộng điểm nâng cấp):**
  - **Màn thường:** giữ lại MP còn dư và hồi thêm `50% Max MP` (`round(Max MP × 0.50)`), không vượt quá `Max MP`.
  - **Màn Boss:** hồi đầy `100% Max MP`.
  - Vì vậy nên tiết kiệm MP ở màn thường để dành cho Boss, hoặc dùng *Đánh thường* (`+5 MP`) và *Phòng thủ* (`+20 MP`) để tích Mana.
- **Điểm Tiềm Năng:** `+3` (màn thường), `+5` (màn Boss), `+1` thưởng giữ `> 70% HP`, và `+1` thưởng Ác Mộng (Boss). Quy đổi: `+15 Max HP` | `+3 ATK` | `+3 DEF` | `+10 Max MP`.
- **Sát thương cơ bản** được tính theo `atk * (1 - def / (40 + def))`, sau đó biến thiên ngẫu nhiên ±10%, làm tròn và giữ mức tối thiểu 1.
- **Điểm Kỹ Năng:** `+1` sau mỗi Boss (`Lv.L → Lv.L+1`).
- **8 Cổ vật Boss** (chọn 1 trong 3 sau khi hạ Boss, mang theo xuyên suốt lượt chơi):
  - *Nhẫn Hút Máu* (`epic`): Hồi `10%` sát thương gây ra thành HP.
  - *Giáp Gai* (`rare`): Phản `15%` sát thương nhận vào lên địch.
  - *Ngọc Giảm MP Skill* (`rare`): Giảm `5 MP` tiêu hao kỹ năng.
  - *Mặt Dây Hồi MP* (`uncommon`): Hồi `+5 MP` cuối mỗi lượt.
  - *Bùa Chí Mạng* (`epic`): Tăng `+15%` tỉ lệ chí mạng (`×1.5` sát thương).
  - *Bình Vĩnh Cửu* (`legendary`): Tăng `+1` bình máu tối đa mỗi màn.
  - *Kiếm Phá Giáp* (`legendary`): Bỏ qua `25% DEF` của địch.
  - *Trái Tim Hồi Phục* (`uncommon`): Hồi `+5 HP` cuối mỗi lượt.

### 2.5. Kỷ lục & Bảng xếp hạng xác thực server (`leaderboard_service.py`)
- Backend theo dõi `run_stats` thực tế ngay trong `BATTLE_SESSIONS` (tổng sát thương gây ra kể cả phần bị khiên chặn, sát thương nhận, HP hồi, số Boss hạ, tổng lượt, màn cao nhất đã vượt).
- `POST /api/leaderboard` nhận `battle_id`, đối chiếu phiên đã kết thúc (`status == "bot_win"`), chống nộp trùng (`409 Conflict`), khóa đọc/ghi đồng thời bằng `threading.RLock()` (tránh `PermissionError` trên Windows) và tự cắt gọn giữ **Top 100** bản ghi tốt nhất.

---

## 3. Kiến trúc & Công nghệ

- **Backend:** Python 3.10+, **FastAPI**, Uvicorn, Pydantic v2, lưu trữ dữ liệu JSON (`backend/data/`), quản lý phiên an toàn đa luồng bằng per-`battle_id` `Lock` + tự dọn session quá hạn (TTL/LRU).
- **Frontend:** **HTML5**, **CSS3** (Flexbox/Grid, Keyframe Animation, Responsive Desktop/Mobile), **JavaScript (Vanilla ES Modules)** với `fetch()` có timeout (`12s`), hiệu ứng chiến đấu đồng bộ theo từng pha (`events`, `hud_phases`) và **Web Audio API** tổng hợp âm thanh không cần file ngoài.
- **Tài liệu API:** Tự động sinh qua Swagger UI của FastAPI tại `/docs`.

### Luồng giao tiếp Client – Server
```text
[Người chơi click nút trên HTML]
        │
        ▼ (JS Event Listener + fetch API, timeout 12s)
[FastAPI Backend: POST /api/battle/action]
        │  1. Khóa phiên theo battle_id & xử lý hành động Người chơi
        │  2. Xử lý Thiêu đốt -> Chạy AI Bot & Nội tại Boss -> Hồi phục cuối lượt
        │  3. Cập nhật run_stats, status_effects, events & hud_phases
        ▼ (Trả về JSON ActionResponse)
[JavaScript nhận JSON]
        │  - Cập nhật thanh HP/MP/Badge theo từng pha (player -> burn -> bot -> end_turn)
        │  - Chạy hiệu ứng chiến đấu (combat_fx.js), âm thanh (audio.js) & Battle Log (ui.js)
```

### Danh sách REST API thực tế
| Method | Endpoint | Mô tả |
| :--- | :--- | :--- |
| `GET` | `/` | Thông tin trạng thái cơ bản của dịch vụ API |
| `GET` | `/api/health` | Kiểm tra sức khỏe server (`{"status": "ok", ...}`) |
| `GET` | `/api/characters` | Lấy danh sách 3 lớp nhân vật Stickman (có `@lru_cache` + xử lý lỗi HTTP 500) |
| `POST` | `/api/battle/start` | Khởi tạo lượt chơi Leo tháp mới (`player_name`, `character_type`, `difficulty`) |
| `POST` | `/api/battle/action` | Gửi hành động người chơi (`attack`, `skill`, `defend`, `heal`), trả về `logs`, `events`, `hud_phases`, `run_stats` |
| `POST` | `/api/battle/upgrade` | Cộng Điểm Tiềm Năng, nâng Level Skill, chọn Cổ vật Boss và chuyển sang màn kế tiếp |
| `GET` | `/api/leaderboard` | Lấy Top 10 kỷ lục (hỗ trợ lọc theo `difficulty` và `character_type`) |
| `POST` | `/api/leaderboard` | Xác thực `battle_id` từ session đã kết thúc để lưu kỷ lục (chống giả mạo & nộp trùng) |

---

## 4. Cài đặt, Khởi chạy & Kiểm thử

### 4.1. Cài đặt môi trường Backend
```bash
python -m venv .venv
# Windows (PowerShell):
.\.venv\Scripts\Activate.ps1
# macOS / Linux:
source .venv/bin/activate

pip install -r backend/requirements.txt
```

### 4.2. Chạy Backend (FastAPI)
```bash
cd backend
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```
- API chạy tại `http://localhost:8000`, Swagger UI tại `http://localhost:8000/docs`.
- Có thể cấu hình danh sách CORS origins qua biến môi trường `CORS_ORIGINS` (phân tách bằng dấu phẩy; mặc định `*` với `allow_credentials=False`).

### 4.3. Chạy Frontend
Mở thư mục `frontend/` qua một static HTTP server (khuyến nghị để ES Modules hoạt động ổn định):
```bash
python -m http.server 5500 --directory frontend
```
Sau đó truy cập `http://localhost:5500`.
- Khi chơi qua mạng LAN từ máy khác/điện thoại, `frontend/js/api.js` tự động trỏ tới `http://<location.hostname>:8000/api` (hoặc tùy chỉnh thủ công bằng `window.STICK_BATTLE_API_BASE`).

### 4.4. Chạy bộ kiểm thử tự động (`pytest`)
Nhờ có `pytest.ini` ở thư mục gốc repo, có thể chạy toàn bộ bộ test từ **thư mục gốc** hoặc từ `backend/`:
```bash
pytest -q
```
- Hiện có **607 automated tests** bao phủ: hành động chiến đấu, kỹ năng & nâng cấp, 7 Boss Thất Đại Tội, 8 Cổ vật, cân bằng leo tháp liên tục Màn `1 → 21`, bảo mật & xác thực `battle_id` Leaderboard, và kiểm thử đa luồng (`test_api_concurrency.py`).

---

## 5. Cấu trúc thư mục dự án

```text
Stick_Battle/
├── README.md                              # Tài liệu tổng quan & hướng dẫn chạy dự án
├── pytest.ini                             # Cấu hình chạy pytest từ thư mục gốc repo
├── backend/                               # Mã nguồn Python FastAPI
│   ├── main.py                            # Điểm khởi chạy FastAPI, CORS & /api/health
│   ├── pytest.ini                         # Cấu hình chạy pytest từ thư mục backend/
│   ├── requirements.txt                   # Danh sách thư viện Python
│   ├── models/                            # Pydantic schemas (Request/Response)
│   │   ├── battle_models.py               # Fighter, CombatEvent, CombatPhaseHUD, Battle/Action/Upgrade models
│   │   └── leaderboard_models.py          # RunStats, LeaderboardCreateRequest, LeaderboardEntry
│   ├── routers/                           # Định nghĩa các API endpoints
│   │   ├── battle.py
│   │   └── leaderboard.py
│   ├── services/                          # Logic chiến đấu, Boss, Cổ vật & Leaderboard
│   │   ├── battle_engine.py               # Xử lý lượt, lock phiên, run_stats, hud_phases
│   │   ├── boss_sins.py                   # Cơ chế 7 Boss Thất Đại Tội & chu kỳ
│   │   ├── bot_logic.py                   # AI quyết định hành động của Bot/Boss
│   │   ├── leaderboard_service.py         # Đọc/ghi RLock, xác thực battle_id, Top 100
│   │   ├── normal_enemies.py              # 10 biến thể Quái thường & nội tại
│   │   ├── relic_engine.py                # 8 Cổ vật Boss & hook chiến đấu
│   │   └── stage_generator.py             # Sinh màn vô tận & piecewise scaling
│   ├── data/                              # Dữ liệu JSON
│   │   ├── boss_sins.json
│   │   ├── characters.json
│   │   ├── leaderboard.json
│   │   ├── normal_enemies.json
│   │   └── relics.json
│   └── tests/                             # Bộ kiểm thử tự động (607 tests)
└── frontend/                              # Giao diện HTML + CSS + Vanilla JS
    ├── index.html                         # Trang chính (Chọn tướng, Sân đấu, Nâng cấp, Leaderboard)
    ├── css/
    │   ├── style.css                      # Layout tổng thể, topbar, sân đấu, modal
    │   ├── animations.css                 # Keyframes đòn đánh, rung, số sát thương bay
    │   ├── boss_banner.css                # Banner & cảnh báo chiêu cuối Boss + Chu kỳ
    │   ├── enemy_themes.css               # Theme 10 Quái thường
    │   ├── leaderboard.css                # Modal Top 10 & form lưu kỷ lục
    │   ├── relics.css                     # Thẻ chọn Cổ vật & thanh Cổ vật sở hữu
    │   └── status_badges.css              # Huy hiệu trạng thái (Khiên, Nộ, Thiêu đốt, Ấn Ký...)
    └── js/
        ├── api.js                         # Gọi REST API với timeout 12s & cấu hình base URL
        ├── audio.js                       # Web Audio API engine & lưu cài đặt âm lượng
        ├── audio_presets.js               # Bộ nốt âm thanh tổng hợp
        ├── boss_avatars.js                # SVG 7 Boss Thất Đại Tội
        ├── combat_fx.js                   # Hiệu ứng chiến đấu & dọn floating text
        ├── enemy_avatars.js               # SVG 10 Quái thường
        ├── leaderboard_ui.js              # Giao diện & bộ lọc Modal Top 10
        ├── main.js                        # Điều phối trạng thái trận đấu & sự kiện người dùng
        ├── player_avatars.js              # SVG 3 lớp nhân vật người chơi
        ├── relic_ui.js                    # Render Cổ vật & tooltip cảm ứng
        ├── status_ui.js                   # Render huy hiệu trạng thái
        └── ui.js                          # Cập nhật HUD, Battle Log & giới thiệu Boss
```

---

## 6. Quy ước đặt tên biến chung

> Mục tiêu: mọi thành viên (Backend, Frontend, Test, Data) dùng **cùng một tên** cho cùng một khái niệm để tránh lệch contract API hoặc lỗi `422 Unprocessable Entity`.

### 6.1. Quy tắc theo ngôn ngữ

| Ngữ cảnh | Quy ước | Ví dụ |
| :--- | :--- | :--- |
| Biến, hàm, module Python | `snake_case` | `start_new_battle`, `process_player_action`, `battle_engine.py` |
| Class / Pydantic model Python | `PascalCase`, danh từ số ít | `Fighter`, `ActionRequest`, `BattleStateResponse` |
| Hằng số Python / JS | `UPPER_SNAKE_CASE` | `BASE_ENEMY_HP`, `DEFAULT_SKILL_MP_COST` |
| Biến, hàm JS | `camelCase` | `currentBattleState`, `renderBattleState`, `handleAction` |
| Key JSON / API | `snake_case` | `battle_id`, `max_hp`, `skill_mp_cost` |
| `id` / `class` HTML-CSS | `kebab-case` | `player-hp-fill`, `log-entry`, `bot-box` |
| Key object `elements` trong JS | `camelCase` | `playerHpFill`, `btnAttack` |

- Không camelCase key JSON khi gửi/nhận API: `playerName` ❌, `player_name` ✅.
- Không viết tắt khó hiểu trong public API: `char_type` ❌, `character_type` ✅.
- Tên biến/hàm dùng tiếng Anh; comment, message và mô tả dùng tiếng Việt.

### 6.2. Hợp đồng dữ liệu API

Nguồn chuẩn duy nhất: `backend/models/battle_models.py` (và `backend/models/leaderboard_models.py` cho Bảng xếp hạng).

| Khái niệm | Tên chuẩn | Kiểu | Ghi chú |
| :--- | :--- | :--- | :--- |
| Mã trận | `battle_id` | `str` | Không dùng `id` / `battleId` trong JSON |
| Tên người chơi | `player_name` | `str` | Giới hạn `1–20` ký tự, tự strip khoảng trắng |
| Lớp nhân vật | `character_type` | `"warrior" \| "archer" \| "mage"` | Không dùng `char_type`, `class` |
| Độ khó | `difficulty` | `"easy" \| "normal" \| "nightmare"` | Mặc định `"normal"` |
| Hành động | `action` | `"attack" \| "defend" \| "skill" \| "heal"` | Hỗ trợ đầy đủ cả 4 hành động |
| Trạng thái trận | `status` | `"ongoing" \| "player_win" \| "bot_win"` | |
| Lượt hiện tại | `turn` | `"player" \| "bot"` | |
| Màn chơi & Số lượt | `stage` / `turn_count` | `int` | Thuộc battle state |
| Người chơi / Máy | `player` / `bot` | `Fighter` | API và UI dùng `bot`; `enemy` chỉ là tên nội bộ của `stage_generator` |
| Máu / Mana | `hp`, `max_hp` / `mp`, `max_mp` | `int` | Luôn đi cặp |
| Tấn công / Phòng thủ | `atk` / `def_` | `int` | Bắt buộc có `_` vì `def` là từ khóa Python; JSON cũng dùng `def_` |
| Bình máu & Lượng hồi | `potions` / `heal_amount` | `int` | `potions` trong `Fighter`, `heal_amount` ở response |
| Chi phí & Cấp kỹ năng | `skill_mp_cost` / `skill_level` | `int` | Đã tính giảm MP từ Cổ vật `skill_mp_gem` |
| Danh hiệu & Chu kỳ Boss | `title` / `cycle` | `Optional[str]` / `int` | Hiển thị `CHU KỲ N` từ Màn 24+ |
| Trạng thái & Cổ vật | `status_effects` / `relics` | `list` | Gồm `burn`, `defend`, `weaken`, `rage`, `shield`, `betrayal_mark`, `envy_mirror` |
| Nhật ký & Sự kiện lượt | `logs` / `events` / `hud_phases` | `list` / `dict` | Điều phối hiệu ứng & cập nhật HUD theo từng pha |
| Thống kê lượt chơi | `run_stats` / `highest_stage_cleared` | `RunStats` / `int` | Tính chuẩn phía Backend cho Bảng xếp hạng |

### 6.3. Quy ước đặt tên BOSS
Các BOSS được đặt tên theo thứ tự chu kỳ 7 màn Boss (`Màn 3, 6, 9, 12, 15, 18, 21`, sau đó lặp lại từ Chu kỳ 2):
**Valkov → Malakor → Avalon → Nvidia → Gorgonath → Lilithra → Somnior**.

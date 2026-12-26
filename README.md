# Stick-Battle (Turn-Based PvC)

## Giới thiệu

- Nhóm: Nhóm 21
- Đề tài: Stick-Battle — Trò chơi chiến đấu đánh theo lượt (Turn-Based PvC)
- Mô tả: Stick-Battle là trò chơi web chiến đấu đánh theo lượt (Người đấu với Máy) theo mô hình leo tháp vô tận, được xây dựng để giải trí trực tiếp trên trình duyệt Desktop và Mobile mà không cần cài đặt. Người chơi nhập tên, chọn 1 trong 3 lớp chiến binh Stickman (Kiếm sĩ, Cung thủ, Pháp sư) và 1 trong 3 mức độ khó (Dễ, Thường, Ác Mộng) để vượt qua 10 biến thể quái thường cùng 7 Boss Thất Đại Tội có nội tại và chiêu cuối riêng. Sau mỗi màn thắng, hệ thống mở bảng nâng cấp chỉ số Tiềm Năng, tự động nâng cấp Kỹ năng và cho chọn 1 trong 3 Cổ vật Boss để xây dựng lối chơi. Khi kết thúc lượt chơi, hệ thống tự động lưu kỷ lục có xác thực phía máy chủ lên Bảng xếp hạng Top 10 hỗ trợ lọc theo độ khó và lớp nhân vật, đi kèm hiệu ứng chiến đấu đồng bộ từng pha và bộ âm thanh tổng hợp bằng Web Audio API.
- Công nghệ: Python 3.10+, FastAPI, Uvicorn, Pydantic v2, Pytest, HTML5, CSS3, JavaScript (Vanilla ES Modules), Web Audio API, lưu trữ JSON (`backend/data/`), Docker & Railway.
- Link Jira: https://dtht0712.atlassian.net/jira/software/projects/SB/boards/34
- Demo trực tuyến: https://stickbattle-production.up.railway.app

## Cài đặt và chạy

1. Yêu cầu: Python 3.10 trở lên, trình duyệt web hiện đại (Chrome, Edge, Firefox, Safari). Không yêu cầu cài đặt hệ quản trị cơ sở dữ liệu ngoài.
2. Cài thư viện:
   ```bash
   git clone https://github.com/TyT712/Stick_Battle.git
   cd Stick_Battle

   python -m venv .venv
   # Windows (PowerShell):
   .\.venv\Scripts\Activate.ps1
   # macOS / Linux:
   source .venv/bin/activate

   pip install -r backend/requirements.txt
   ```
3. Tạo cơ sở dữ liệu: Không cần. Toàn bộ dữ liệu cấu hình (nhân vật, quái thường, Boss, Cổ vật) và dữ liệu bảng xếp hạng được lưu trực tiếp bằng tệp JSON trong thư mục `backend/data/`.
4. Chạy chương trình:
   ```bash
   cd backend
   uvicorn main:app --reload --host 0.0.0.0 --port 8000
   ```
   Sau đó mở trình duyệt truy cập **`http://localhost:8000`** để chơi trực tiếp (Backend FastAPI đã phục vụ sẵn cả giao diện `frontend/` lẫn REST API `/api/*`; tài liệu Swagger UI nằm tại `http://localhost:8000/docs`).
   - *(Tùy chọn cho phát triển tách rời)* Có thể chạy riêng Frontend bằng `python -m http.server 5500 --directory frontend` rồi truy cập `http://localhost:5500`.
   - *(Chạy kiểm thử tự động)* Từ thư mục gốc repository, chạy `pytest -q` (hiện có **622 automated tests** trên 35 tệp kiểm thử).
5. Tài khoản dùng thử: Không cần đăng ký hay đăng nhập. Tại màn hình chính, chỉ cần nhập tên người chơi bất kỳ (1–20 ký tự), chọn lớp nhân vật và độ khó rồi bấm **VÀO TRẬN ĐẤU**.

## Thành viên

| Mã SV | Họ và tên | GitHub | Email commit | Vai trò |
|---|---|---|---|---|
| 25S1020127 | Nguyễn Văn Thắng | TyT712 | dtht0712@gmail.com, 94727694+TyT712@users.noreply.github.com | Nhóm trưởng |
| 25S1020120 | Lê Khánh Linh | Huns3107 | linhdakha2007@gmail.com | Thành viên |
| 25S1020056 | Nguyễn Ngọc Thiên Lam | nguyenngocthienlam2018-art | nguyenngocthienlam2018@gmail.com | Thành viên |
| 25S1020125 | Nguyễn Viết Khánh Ngọc | nvkhanhngocqt-prog | nvkhanhngocqt@gmail.com | Thành viên |
| 25S1080032 | Võ Thị Thu Phương | Phuongthu867 | pvo50603@gmail.com | Thành viên |
| 25S1020057 | Nguyễn Thiên Lam | nguyenthienlam | lamthien2307@gmail.com | Thành viên |

## Phân công và đóng góp

| Mã SV | Họ và tên | Nhiệm vụ chính | PR tiêu biểu | Đóng góp (%) |
|---|---|---|---|---|
| 25S1020127 | Nguyễn Văn Thắng | Quản lý Scrum/Jira, review & release; hệ thống nâng cấp & tính sát thương (`K=40`, `+3 DEF`), 10 Quái thường (BE+FE/SVG), xác thực `battle_id` & `RLock` Bảng xếp hạng, căn chỉnh sàn đấu & hiệu ứng kỹ năng, tối ưu Popup Vượt Màn và cấu hình deploy Railway | #41, #56, #121, #156, #173, #180 | 100 |
| 25S1020120 | Lê Khánh Linh | Hệ thống leo tháp vô tận & luật Boss, 7 Boss Thất Đại Tội (BE+FE, tạo hình SVG & banner xuất hiện Boss), sửa lỗi soft-lock/đồng bộ HUD/tràn popup và nâng cấp Web Audio Synth Engine (`audio.js`) | #25, #68, #85, #120, #125, #182 | 100 |
| 25S1020056 | Nguyễn Ngọc Thiên Lam | API chiến đấu `battle/action`, hệ thống Battle Log, API & service lưu/lọc Bảng xếp hạng Top 10 (6 cột + bắt buộc nhập tên), hiệu ứng chiến đấu 8 Cổ vật Boss, sửa các edge case Boss/trạng thái và thiết kế bộ âm trừ máu theo ngữ cảnh | #20, #67, #130, #137, #176, #184 | 100 |
| 25S1020125 | Nguyễn Viết Khánh Ngọc | Giao diện sân đấu 1v1, hệ thống 3 lớp nhân vật (BE+FE), 3 mức độ khó (BE+FE+test), chuỗi animation chiến đấu & floating text tuần tự, cơ chế hồi Mana chiến thuật (`+5 MP` đánh thường, `50%/100%` qua màn) và tự động lưu kỷ lục khi Game Over | #14, #48, #71, #122, #177, #179 | 100 |
| 25S1080032 | Võ Thị Thu Phương | Khởi tạo FastAPI & CORS, AI chính sách hành động Bot, Modal Top 10 & tổng kết lượt chơi, chuẩn hóa `status_effects` & cảnh báo chiêu cuối Boss, cơ chế `events`/`hud_phases`, khóa phiên đa luồng `battle_id` + test leo tháp/concurrency và đồng bộ âm thanh chiến đấu | #42, #87, #117, #141, #149, #185 | 100 |
| 25S1020057 | Nguyễn Thiên Lam | Khởi tạo cấu trúc Backend & hợp đồng API hành động (`defend`, `skill`, `heal`), hệ thống 8 Cổ vật Boss (dữ liệu, `roll_boss_relics`, giao diện thẻ chọn & thanh Cổ vật sở hữu kèm tooltip), cải thiện khả năng truy cập bàn phím và bộ âm đánh thường/kỹ năng theo hệ | #13, #50, #65, #118, #151, #183 | 100 |

Ghi chú: Không có.

---

## Mô tả Gameplay (Turn-Based PvC)

### 1. Luật chơi cốt lõi
- Người chơi nhập tên (1–20 ký tự, tự động lưu vào `localStorage`), chọn 1 trong 3 lớp chiến binh Stickman và 1 trong 3 chế độ độ khó để leo tháp vô tận qua từng màn chơi (Quái thường có nội tại riêng xen kẽ với **7 Boss Thất Đại Tội**).
- Trò chơi diễn ra **theo lượt (Turn-Based)**:
  1. **Lượt người chơi:** Chọn 1 trong 4 hành động:
     - **Đánh thường (`attack`):** Gây sát thương cơ bản và hồi nhẹ Mana `+5 MP` (không vượt `Max MP`; nút hiển thị `⚔️ Đánh thường (+5 MP)`).
     - **Kỹ năng (`skill`):** Tiêu tốn Mana (`MP`) để tung chiêu đặc trưng theo lớp nhân vật & cấp độ kỹ năng `Lv.L` kèm hiệu ứng xuyên sàn đấu riêng cho từng lớp.
     - **Phòng thủ (`defend`):** Giảm `50%` sát thương nhận vào ở lượt kế tiếp (tối thiểu vẫn nhận `1` sát thương nếu đòn gốc `> 0`) và hồi thêm `+20 MP`.
     - **Hồi máu (`heal`):** Tiêu hao 1 bình máu để hồi `max(30, round(35% Max HP))` HP (không vượt quá `Max HP`, tự khóa nút khi HP đã đầy hoặc hết bình).
  2. **Lượt của Máy (`bot_logic.py` & `battle_engine.py`):**
     - **Quái thường (10 biến thể trong `normal_enemies.json`):** Có hành vi AI theo tính cách, nội tại riêng (chí mạng, hút máu, thiêu đốt nhẹ…) và hồi `30% Max HP` khi dùng bình máu.
     - **Boss Thất Đại Tội (mỗi 3 màn — Màn 3, 6, 9, …):** Tung kỹ năng đặc trưng theo chu kỳ mỗi **3 lượt** (khi đủ MP) hoặc tự động bùng nổ khi **Phẫn Nộ** đạt `100 Nộ`, kèm **cảnh báo chiêu cuối trước 1 lượt** trên giao diện. Khi hồi máu, Boss hồi `15% Max HP` (tối đa 1 bình; riêng Boss Lười Biếng có 2 bình).
  3. **Kết thúc trận & Tiến trình Leo tháp vô tận:**
     - Bên nào về `HP <= 0` trước sẽ thua (trường hợp đồng quy vu tận do phản đòn ưu tiên `bot_win`).
     - Thắng màn thường nhận **Điểm Tiềm Năng**; thắng màn Boss được **tự động nâng cấp Kỹ năng (`Lv.L → Lv.L+1`)**, nhận thêm Điểm Tiềm Năng và chọn **1 trong 3 Cổ vật Boss** ngẫu nhiên.
     - Khi thất bại (`bot_win`), **tổng số màn đã vượt qua (`highest_stage_cleared`)** cùng thống kê chuẩn phía server được **tự động lưu** lên **Bảng xếp hạng Top 10** (chỉ hiện nút *Thử lưu lại* nếu gặp sự cố mạng).

### 2. Hệ thống nhân vật & Cấp độ kỹ năng (`characters.json`)
Mỗi nhân vật khởi đầu với **Skill Lv.1** và tự động tăng cấp (`Lv.1 → Lv.2 → Lv.3 → ...`) mỗi khi hạ gục một **Boss**. Với cấp độ kỹ năng hiện tại là `L`:

| Nhân vật | HP | ATK | DEF | MP | Công thức Kỹ năng đặc biệt theo Level (`L`) |
| :--- | :---: | :---: | :---: | :---: | :--- |
| **Kiếm sĩ (`warrior`)** | 120 | 18 | 8 | 50 | *Chém Xoáy (25 MP):* Gây `(180 + 25×(L-1))% ATK`. Từ `Lv.2` trở lên hồi thêm `min(25%, 5%×L)` Max HP |
| **Cung thủ (`archer`)** | 100 | 22 | 4 | 60 | *Tên Xuyên Phá (25 MP):* Gây `(150 + 25×(L-1))% ATK`, bỏ qua 100% DEF. Từ `Lv.2` có tỉ lệ chí mạng `min(100%, 20%×(L-1))` |
| **Pháp sư (`mage`)** | 85 | 25 | 3 | 100 | *Cầu Lửa (30 MP):* Gây `(190 + 25×(L-1))% ATK` + Thiêu đốt `10×L` sát thương/lượt trong 2 lượt (đi qua Khiên Tham Lam & tích Nộ Phẫn Nộ) |

### 3. Độ khó, 7 Boss Thất Đại Tội & Cân bằng Leo tháp (`stage_generator.py`, `boss_sins.py`)
- **3 chế độ độ khó:**
  - **Dễ (`easy`):** Chỉ số địch `×0.85`.
  - **Thường (`normal`):** Chỉ số địch `×1.00`.
  - **Ác Mộng (`nightmare`):** Chỉ số địch `×1.25`, thưởng thêm **`+1 Điểm Tiềm Năng`** khi đánh bại mỗi Boss.
- **Đường cong tăng tiến theo màn (Piecewise Scaling):**
  - Màn `1–9`: Tăng nhanh `HP ×1.20`, `ATK ×1.16`, `DEF ×1.15` mỗi màn.
  - Từ Màn `10+`: Giảm độ dốc xuống `HP ×1.10`, `ATK ×1.08`, `DEF ×1.08` giúp game cân bằng xuyên suốt **Màn 1 → 21+**.
- **7 Boss Thất Đại Tội (lặp lại theo Chu kỳ — hiển thị `CHU KỲ N` từ Màn 24+):**
  1. **Màn 3 — Valkov (Kiêu Ngạo / `pride`):** Miễn nhiễm debuff, kỹ năng *Thiên Phạt Độc Tôn* xuyên `30% DEF`.
  2. **Màn 6 — Malakor (Phẫn Nộ / `wrath`):** Tích Nộ khi mất HP; đạt `100 Nộ` tự bùng nổ *Bùng Nổ Cuồng Nộ* không tốn MP và xả toàn bộ Nộ.
  3. **Màn 9 — Avalon (Tham Lam / `greed`):** Tích Khiên đầu lượt khi người chơi còn bình máu hoặc đang phòng thủ; *Của Ngươi Là Của Ta* cướp MP chuyển thành Khiên.
  4. **Màn 12 — Nvidia (Đố Kỵ / `envy`):** Nội tại sao chép chỉ số cao hơn của người chơi (cooldown 3 lượt) & kỹ năng *Nhân Bản Ganh Tỵ*.
  5. **Màn 15 — Gorgonath (Ham Ăn / `gluttony`):** Hút `30%` sát thương thành HP qua *Nuốt Chửng Sinh Lực* và tăng sức mạnh định kỳ mỗi 2 lượt.
  6. **Màn 18 — Lilithra (Sắc Dục / `lust`):** Gắn *Ấn Ký Phản Bội* trong 2 lượt khiến người chơi chịu sát thương dội ngược khi tấn công.
  7. **Màn 21 — Somnior (Lười Biếng / `sloth`):** *Áp Lực Trì Trệ* xóa buff phòng thủ xuyên giáp và làm suy yếu đòn đánh + vô hiệu hóa chí mạng trong 2 lượt.

### 4. Nâng cấp & 8 Cổ vật Boss (`relics.json`, `relic_engine.py`)
Sau mỗi màn thắng, nhân vật được hồi đầy HP, làm mới bình máu, hồi Mana phân tầng và mở **Popup Vượt Màn** (hiển thị nguồn thưởng dạng chip gọn, đưa khung chọn Cổ vật lên trước 4 chỉ số ở màn Boss và tự động nâng cấp Kỹ năng):
- **Hồi Mana sau khi vượt màn (tính trên `Max MP` mới, sau khi cộng điểm nâng cấp):**
  - **Màn thường:** Giữ lại MP còn dư và hồi thêm `50% Max MP` (`round(Max MP × 0.50)`), không vượt quá `Max MP`.
  - **Màn Boss:** Hồi đầy `100% Max MP`.
- **Điểm Tiềm Năng:** `+3` (màn thường), `+5` (màn Boss), `+1` thưởng giữ `> 70% HP`, và `+1` thưởng Ác Mộng (Boss). Quy đổi: `+15 Max HP` | `+3 ATK` | `+3 DEF` | `+10 Max MP`.
- **Công thức sát thương cơ bản:** `atk * 40 / (40 + def)`, biến thiên ngẫu nhiên ±10%, làm tròn và giữ mức tối thiểu `1`.
- **8 Cổ vật Boss** (chọn 1 trong 3 sau khi hạ Boss, mang theo xuyên suốt lượt chơi):
  - *Nhẫn Hút Máu* (`epic`): Hồi `10%` sát thương gây ra thành HP.
  - *Giáp Gai* (`rare`): Phản `15%` sát thương nhận vào lên địch.
  - *Ngọc Giảm MP Skill* (`rare`): Giảm `5 MP` tiêu hao kỹ năng.
  - *Mặt Dây Hồi MP* (`uncommon`): Hồi `+5 MP` cuối mỗi lượt.
  - *Bùa Chí Mạng* (`epic`): Tăng `+15%` tỉ lệ chí mạng (`×1.5` sát thương).
  - *Bình Vĩnh Cửu* (`legendary`): Tăng `+1` bình máu tối đa mỗi màn.
  - *Kiếm Phá Giáp* (`legendary`): Bỏ qua `25% DEF` của địch.
  - *Trái Tim Hồi Phục* (`uncommon`): Hồi `+5 HP` cuối mỗi lượt.

### 5. Kỷ lục & Bảng xếp hạng xác thực server (`leaderboard_service.py`)
- Backend theo dõi `run_stats` thực tế ngay trong `BATTLE_SESSIONS` (tổng sát thương gây ra kể cả phần bị khiên chặn, sát thương nhận, HP hồi, số Boss hạ, tổng lượt, màn cao nhất đã vượt).
- `POST /api/leaderboard` nhận `battle_id`, đối chiếu phiên đã kết thúc (`status == "bot_win"`), chống nộp trùng (`409 Conflict`), khóa đọc/ghi đồng thời bằng `threading.RLock()` và tự cắt gọn giữ **Top 100** bản ghi tốt nhất.
- Bảng Top 10 trên giao diện hiển thị đầy đủ 6 cột (`Hạng | Người chơi + Độ khó | Nhân vật | Màn | Sát thương | Lượt`), hỗ trợ lọc theo Độ khó và Nhân vật, đồng thời hỗ trợ lưu trữ bền vững qua biến môi trường `LEADERBOARD_FILE` khi deploy trên Railway Volume.

---

## Kiến trúc & REST API

### Luồng giao tiếp Client – Server
```text
[Người chơi thao tác trên HTML/CSS/JS]
        │
        ▼ (fetch API, timeout 12s, cùng origin trên FastAPI)
[FastAPI Backend: /api/battle/* & /api/leaderboard]
        │  1. Khóa phiên theo battle_id & xử lý hành động Người chơi
        │  2. Xử lý Thiêu đốt -> Chạy AI Bot & Nội tại Boss -> Hồi phục cuối lượt
        │  3. Cập nhật run_stats, status_effects, events & hud_phases
        ▼ (Trả về JSON chuẩn Pydantic v2)
[Frontend ES Modules]
        │  - Cập nhật HUD HP/MP/Badge theo từng pha (player -> burn -> bot -> end_turn)
        │  - Chạy hiệu ứng chiến đấu (combat_fx.js), Web Audio Synth (audio.js) & Battle Log (ui.js)
```

### Danh sách REST API
| Method | Endpoint | Mô tả |
| :--- | :--- | :--- |
| `GET` | `/` | Phục vụ trực tiếp giao diện web `frontend/index.html` (khi có thư mục `frontend/`) |
| `GET` | `/api/health` | Kiểm tra sức khỏe server (`{"status": "ok", ...}`) |
| `GET` | `/api/characters` | Lấy danh sách 3 lớp nhân vật Stickman (có `@lru_cache` + xử lý lỗi HTTP 500) |
| `POST` | `/api/battle/start` | Khởi tạo lượt chơi Leo tháp mới (`player_name`, `character_type`, `difficulty`) |
| `POST` | `/api/battle/action` | Gửi hành động người chơi (`attack`, `skill`, `defend`, `heal`), trả về `logs`, `events`, `hud_phases`, `run_stats` |
| `POST` | `/api/battle/upgrade` | Cộng Điểm Tiềm Năng, nâng Level Skill, chọn Cổ vật Boss và chuyển sang màn kế tiếp |
| `GET` | `/api/leaderboard` | Lấy Top 10 kỷ lục (hỗ trợ lọc theo `difficulty` và `character_type`) |
| `POST` | `/api/leaderboard` | Xác thực `battle_id` từ session đã kết thúc để tự động lưu kỷ lục (chống giả mạo & nộp trùng) |

---

## Cấu trúc thư mục dự án

```text
Stick_Battle/
├── README.md                              # Tài liệu tổng quan, phân công nhóm & hướng dẫn chạy
├── Dockerfile                             # Đóng gói 1 service chạy FastAPI + StaticFiles cho production
├── railway.json                           # Cấu hình deploy & healthcheck (/api/health) trên Railway
├── pytest.ini                             # Cấu hình chạy pytest từ thư mục gốc repo
├── backend/                               # Mã nguồn Python FastAPI
│   ├── main.py                            # Điểm khởi chạy FastAPI, CORS, /api/health & mount frontend/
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
│   │   ├── leaderboard_service.py         # Đọc/ghi RLock, xác thực battle_id, Top 100, LEADERBOARD_FILE
│   │   ├── normal_enemies.py              # 10 biến thể Quái thường & nội tại
│   │   ├── relic_engine.py                # 8 Cổ vật Boss & hook chiến đấu
│   │   └── stage_generator.py             # Sinh màn vô tận & piecewise scaling
│   ├── data/                              # Dữ liệu JSON
│   │   ├── boss_sins.json
│   │   ├── characters.json
│   │   ├── leaderboard.json
│   │   ├── normal_enemies.json
│   │   └── relics.json
│   └── tests/                             # Bộ kiểm thử tự động (622 tests / 35 files)
└── frontend/                              # Giao diện HTML + CSS + Vanilla JS (ES Modules)
    ├── index.html                         # Trang chính (Chọn tướng, Sân đấu, Vượt màn, Kết quả, Top 10)
    ├── css/
    │   ├── style.css                      # Layout tổng thể, topbar, sân đấu, modal, thanh cuộn tối
    │   ├── animations.css                 # Keyframes đòn đánh, hiệu ứng kỹ năng, số sát thương bay
    │   ├── boss_banner.css                # Banner & cảnh báo chiêu cuối Boss + Chu kỳ
    │   ├── enemy_themes.css               # Theme 10 Quái thường
    │   ├── leaderboard.css                # Modal Top 10 (6 cột responsive)
    │   ├── relics.css                     # Thẻ chọn Cổ vật & thanh Cổ vật sở hữu
    │   └── status_badges.css              # Huy hiệu trạng thái (Khiên, Nộ, Thiêu đốt, Ấn Ký...)
    └── js/
        ├── api.js                         # Gọi REST API với timeout 12s & auto base URL
        ├── audio.js                       # Web Audio Synth Engine (noise, biquad filter, limiter, cooldown)
        ├── audio_presets.js               # Bộ âm thanh theo lớp nhân vật & ngữ cảnh sát thương
        ├── boss_avatars.js                # SVG 7 Boss Thất Đại Tội
        ├── combat_fx.js                   # Hiệu ứng chiến đấu, kỹ năng xuyên sàn đấu & floating text
        ├── enemy_avatars.js               # SVG 10 Quái thường
        ├── leaderboard_ui.js              # Giao diện & bộ lọc Modal Top 10
        ├── main.js                        # Điều phối trạng thái trận đấu, auto-save & popup vượt màn
        ├── player_avatars.js              # SVG 3 lớp nhân vật người chơi
        ├── relic_ui.js                    # Render Cổ vật & tooltip cảm ứng
        ├── status_ui.js                   # Render huy hiệu trạng thái
        └── ui.js                          # Cập nhật HUD, Battle Log & giới thiệu Boss
```

---

## Quy ước đặt tên biến chung

> Mục tiêu: mọi thành viên (Backend, Frontend, Test, Data) dùng **cùng một tên** cho cùng một khái niệm để tránh lệch contract API hoặc lỗi `422 Unprocessable Entity`.

### 1. Quy tắc theo ngôn ngữ

| Ngữ cảnh | Quy ước | Ví dụ |
| :--- | :--- | :--- |
| Biến, hàm, module Python | `snake_case` | `start_new_battle`, `process_player_action`, `battle_engine.py` |
| Class / Pydantic model Python | `PascalCase`, danh từ số ít | `Fighter`, `ActionRequest`, `BattleStateResponse` |
| Hằng số Python / JS | `UPPER_SNAKE_CASE` | `BASE_ENEMY_HP`, `DEFAULT_SKILL_MP_COST` |
| Biến, hàm JS | `camelCase` | `currentBattleState`, `renderBattleState`, `handleAction` |
| Key JSON / API | `snake_case` | `battle_id`, `max_hp`, `skill_mp_cost` |
| `id` / `class` HTML-CSS | `kebab-case` | `player-hp-fill`, `log-entry`, `bot-box` |
| Key object `elements` trong JS | `camelCase` | `playerHpFill`, `btnAttack` |

### 2. Hợp đồng dữ liệu API chính (`backend/models/battle_models.py` & `leaderboard_models.py`)

| Khái niệm | Tên chuẩn | Kiểu | Ghi chú |
| :--- | :--- | :--- | :--- |
| Mã trận | `battle_id` | `str` | Không dùng `id` / `battleId` trong JSON |
| Tên người chơi | `player_name` | `str` | Giới hạn `1–20` ký tự, bắt buộc nhập, tự strip khoảng trắng |
| Lớp nhân vật | `character_type` | `"warrior" \| "archer" \| "mage"` | Không dùng `char_type`, `class` |
| Độ khó | `difficulty` | `"easy" \| "normal" \| "nightmare"` | Mặc định `"normal"` |
| Hành động | `action` | `"attack" \| "defend" \| "skill" \| "heal"` | Hỗ trợ đầy đủ cả 4 hành động |
| Trạng thái trận | `status` | `"ongoing" \| "player_win" \| "bot_win"` | |
| Màn chơi & Số lượt | `stage` / `turn_count` | `int` | Thuộc battle state |
| Người chơi / Máy | `player` / `bot` | `Fighter` | API và UI dùng `bot` |
| Máu / Mana | `hp`, `max_hp` / `mp`, `max_mp` | `int` | Luôn đi cặp |
| Tấn công / Phòng thủ | `atk` / `def_` | `int` | Bắt buộc có `_` vì `def` là từ khóa Python; JSON cũng dùng `def_` |
| Bình máu & Lượng hồi | `potions` / `heal_amount` | `int` | `potions` trong `Fighter`, `heal_amount` ở response |
| Chi phí & Cấp kỹ năng | `skill_mp_cost` / `skill_level` | `int` | Đã tính giảm MP từ Cổ vật `skill_mp_gem` |
| Danh hiệu & Chu kỳ Boss | `title` / `cycle` | `Optional[str]` / `int` | Hiển thị `CHU KỲ N` từ Màn 24+ |
| Trạng thái & Cổ vật | `status_effects` / `relics` | `list` | Gồm `burn`, `defend`, `weaken`, `rage`, `shield`, `betrayal_mark`, `envy_mirror` |
| Nhật ký & Sự kiện lượt | `logs` / `events` / `hud_phases` | `list` / `dict` | Điều phối hiệu ứng & cập nhật HUD theo từng pha |
| Thống kê lượt chơi | `run_stats` / `highest_stage_cleared` | `RunStats` / `int` | Tính chuẩn phía Backend cho Bảng xếp hạng |

### 3. Quy ước đặt tên BOSS
Các BOSS xuất hiện theo thứ tự chu kỳ 7 màn Boss (`Màn 3, 6, 9, 12, 15, 18, 21`, sau đó lặp lại từ Chu kỳ 2):
**Valkov → Malakor → Avalon → Nvidia → Gorgonath → Lilithra → Somnior**.

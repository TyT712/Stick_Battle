#### `SB-14`: Hiệu ứng Chuyển động Stickman (CSS Animations) & Số Sát thương Bay
- **Loại:** User Story | **Ưu tiên:** High | **Story Points:** `3`
- **Phạm vi file:** `frontend/css/animations.css`, `frontend/js/combat_fx.js`, `frontend/js/main.js` | **Song song:** Độc lập hoàn toàn với các SB khác.
- **Mô tả:** *Là người chơi, tôi muốn thấy nhân vật lao lên tấn công, rung lắc khi trúng đòn và hiện con số sát thương/hồi máu bay lên theo đúng nhịp lượt đánh.*
- **Sub-tasks (5 — 5 commits):**
  1. `[FE-1]` Viết bộ `@keyframes` tấn công & tung chiêu trong `frontend/css/animations.css` (`attack-lunge-player`, `attack-lunge-bot`, `skill-cast-burst`).
  2. `[FE-2]` Viết bộ `@keyframes` trúng đòn, phòng thủ, hồi máu & rung sân đấu (`hit-shake`, `damage-flash`, `shield-glow`, `heal-aura`, `arena-shake`).
  3. `[FE-3]` Xây dựng module `frontend/js/combat_fx.js` quản lý kích hoạt/dọn dẹp class animation an toàn và tôn trọng `prefers-reduced-motion`.
  4. `[FE-4]` Bổ sung hiệu ứng số sát thương/hồi máu bay lên (`floating-text`: `-24`, `CRIT!`, `+30 HP`, `+20 MP`) tại vị trí nhân vật trong `combat_fx.js` & `animations.css`.
  5. `[FE-5]` Tích hợp nhịp hoạt ảnh tuần tự `600ms` (Người chơi ra đòn → Máy trúng đòn → chờ `0.6s` → Máy phản công → Người chơi trúng đòn) vào `frontend/js/main.js`.
- **Tiêu chí nghiệm thu (AC):**
  - Quan sát rõ thứ tự trên Chrome/Edge: Người chơi ra đòn → Máy trúng đòn → (chờ `0.6s`) → Máy ra đòn → Người chơi trúng đòn kèm số sát thương bay lên.
  - Bấm liên tục nhiều lượt không bị kẹt class animation và không làm xô lệch layout sân đấu.

#### `SB-15`: Backend API Bảng xếp hạng Kỷ lục Leo tháp & Thống kê Lượt chơi
- **Loại:** User Story | **Ưu tiên:** High | **Story Points:** `3`
- **Phạm vi file:** `backend/routers/leaderboard.py`, `backend/services/leaderboard_service.py`, `backend/data/leaderboard.json`, `backend/tests/test_leaderboard.py` | **Song song:** Chạy song song trực tiếp với `SB-21` (FE) sau khi chốt schema `LeaderboardEntry` & `RunStats`.
- **Mô tả:** *Là hệ thống Backend, tôi cần lưu trữ bền vững kỷ lục leo tháp và thống kê trận đấu để phục vụ Bảng xếp hạng Top 10.*
- **Sub-tasks (5 — 5 commits):**
  1. `[BE-1]` Định nghĩa Pydantic schema cho `RunStats` (`total_damage_dealt`, `total_damage_taken`, `total_hp_healed`, `bosses_defeated`, `total_turns`) và `LeaderboardEntry` / `LeaderboardCreateRequest`.
  2. `[BE-2]` Xây dựng `leaderboard_service.py` đọc/ghi an toàn file `backend/data/leaderboard.json` (tự tạo nếu chưa có, xếp hạng giảm dần theo `highest_stage_cleared`, hòa xét `total_damage_dealt` giảm dần rồi `total_turns` tăng dần).
  3. `[BE-3]` Xây dựng endpoint `POST /api/leaderboard` validate tên người chơi và chỉ số `>= 0`, lưu bản ghi và trả về thứ hạng vừa đạt được.
  4. `[BE-4]` Xây dựng endpoint `GET /api/leaderboard` trả Top 10 (hỗ trợ lọc tùy chọn theo `difficulty`, `character_type`) và đăng ký router vào `backend/main.py`.
  5. `[BE-TEST]` Viết Pytest trong `backend/tests/test_leaderboard.py` kiểm tra validate đầu vào, thứ tự xếp hạng khi hòa điểm và dữ liệu còn nguyên sau khi đọc lại từ file.
- **Tiêu chí nghiệm thu (AC):**
  - `POST` và `GET /api/leaderboard` hoạt động chuẩn trên Swagger UI, sắp xếp đúng Top 10 và giữ nguyên dữ liệu sau khi khởi động lại server FastAPI.
  - `pytest tests/test_leaderboard.py` pass 100%.

#### `SB-16`: Hệ thống Âm thanh Chiến đấu (Audio FX) & Điều khiển Âm lượng
- **Loại:** User Story | **Ưu tiên:** Medium | **Story Points:** `2`
- **Phạm vi file:** `frontend/assets/sounds/`, `frontend/js/audio.js`, `frontend/index.html`, `frontend/css/style.css` | **Song song:** Độc lập hoàn toàn với `SB-14` và các SB khác.
- **Mô tả:** *Là người chơi, tôi muốn nghe âm thanh khi chém, dùng kỹ năng, phòng thủ, hồi máu, thắng/thua và có nút bật/tắt âm thanh tiện lợi.*
- **Sub-tasks (5 — 5 commits):**
  1. `[FE-1]` Tạo bộ tài nguyên âm thanh nhẹ trong `frontend/assets/sounds/` (hoặc preset Web Audio API) cho đánh thường, kỹ năng, phòng thủ, hồi máu, trúng đòn, thắng và thua.
  2. `[FE-2]` Viết module `frontend/js/audio.js` bọc hàm `playSound(type)` xử lý an toàn chặn autoplay và hỗ trợ phát nhiều hiệu ứng nối tiếp không bị ngắt ngang.
  3. `[FE-3]` Bổ sung logic Mute/Unmute, điều chỉnh mức âm lượng (`0%–100%`) và lưu/khôi phục tùy chọn qua `localStorage` trong `audio.js`.
  4. `[FE-4]` Thiết kế nút Mute/Unmute + thanh chỉnh âm lượng nhỏ gọn ở góc màn hình trong `frontend/index.html` & `frontend/css/style.css`.
  5. `[FE-5]` Gắn gọi `playSound(...)` vào sự kiện bấm nút hành động, nâng cấp và mở popup thắng/thua trong `frontend/js/main.js`.
- **Tiêu chí nghiệm thu (AC):**
  - Nút bật/tắt âm thanh và thanh âm lượng hoạt động chính xác trên Chrome/Edge, tải lại trang vẫn giữ trạng thái Mute/âm lượng đã chọn.
  - Không phát sinh lỗi trên Console nếu trình duyệt chặn autoplay trước khi người dùng tương tác.

#### `SB-17`: Kiểm thử tổng thể (Testing), Sửa lỗi & Chuẩn bị Demo
- **Loại:** Task | **Ưu tiên:** High | **Story Points:** `3`
- **Mô tả:** Toàn nhóm kiểm thử tích hợp sau khi ghép đủ 12 SB Sprint 3, kiểm tra công thức tăng tiến độ khó bằng Pytest, hoàn thiện hướng dẫn chạy dự án trong `README.md` và chuẩn bị kịch bản demo.
- **Sub-tasks:**
  - `[BE]` Chạy toàn bộ bộ test tự động Pytest (`battle_engine`, `bot_logic`, `stage_generator`, `boss_sins`, `relics`, `leaderboard`, `/api/battle/upgrade`) và xử lý sạch các test fail.
  - `[FE/QA]` Kiểm thử luồng đầy đủ trên Chrome/Edge (chọn độ khó → đánh Quái đa dạng → hạ ít nhất 2 Boss Thất Đại Tội → chọn Cổ vật & nâng Skill → xem Run Summary → lưu Top 10 Leaderboard), log và fix sạch bug `High/Highest`.
- **Tiêu chí nghiệm thu (AC):**
  - `pytest` chạy pass 100%.
  - Demo trọn vẹn toàn bộ luồng game không phát sinh lỗi giao diện hay lỗi API.

#### `SB-18`: Backend 7 Boss Thất Đại Tội & Cơ chế Đặc trưng
- **Loại:** User Story | **Ưu tiên:** High | **Story Points:** `3`
- **Phạm vi file:** `backend/data/boss_sins.json`, `backend/services/boss_sins.py`, `backend/tests/test_boss_sins.py` | **Song song:** Độc lập với `SB-22` (Quái thường) và chạy song song với `SB-24` (FE Boss) theo schema `sin_key`/`avatar_variant`.
- **Mô tả:** *Là người chơi, ở mỗi màn Boss (Màn 3, 6, 9, 12, 15, 18, 21...), tôi muốn đối đầu lần lượt với 7 Boss đại diện cho Thất Đại Tội có chỉ số và cơ chế chiến đấu riêng biệt.*
- **Sub-tasks (5 — 5 commits):**
  1. `[BE-1]` Tạo `backend/data/boss_sins.json` khai báo đủ 7 Đại Tội (`pride`, `wrath`, `greed`, `envy`, `gluttony`, `lust`, `sloth`) gồm tên, danh hiệu, hệ số chỉ số, chiêu đặc trưng, nội tại, `theme_color` và `avatar_variant`.
  2. `[BE-2]` Viết hàm xoay vòng 7 Đại Tội trong `boss_sins.py` theo chu kỳ màn Boss (Màn 3 → 21, qua vòng 2 giữ tăng tiến cấp số nhân) và tích hợp vào sinh Boss trong `stage_generator.py`.
  3. `[BE-3]` Implement nhóm cơ chế tấn công/hút trong `boss_sins.py`: **Kiêu Ngạo** (Skill tăng 10% ATK), **Phẫn Nộ** (+25% sát thương khi HP `< 50%`), **Tham Lam** (Skill cướp 10 MP), **Ham Ăn** (Skill hút 30% sát thương thành HP).
  4. `[BE-4]` Implement nhóm cơ chế phòng thủ/suy yếu: **Đố Kỵ** (phản 15% sát thương nhận vào), **Sắc Dục** (gây *Suy yếu* giảm 20% ATK người chơi 2 lượt), **Lười Biếng** (`DEF ×1.30`, tăng tỉ lệ Phòng thủ & +1 bình máu) và ghi rõ tên chiêu vào Battle Log.
  5. `[BE-TEST]` Viết Pytest trong `backend/tests/test_boss_sins.py` kiểm tra chu kỳ xuất hiện Màn 3 → Màn 24 và kiểm chứng từng cơ chế trong 7 Đại Tội.
- **Tiêu chí nghiệm thu (AC):**
  - Màn 3, 6, 9, 12, 15, 18, 21 lần lượt sinh đúng 7 Boss Thất Đại Tội (lặp vòng từ Màn 24) và toàn bộ 7 cơ chế hoạt động đúng theo mô tả.
  - `pytest tests/test_boss_sins.py` pass 100%.

#### `SB-19`: Backend Hệ thống Cổ vật Roguelike (Boss Relics) & Hiệu ứng Nội tại
- **Loại:** User Story | **Ưu tiên:** High | **Story Points:** `3`
- **Phạm vi file:** `backend/data/relics.json`, `backend/services/relic_engine.py`, `backend/tests/test_relics.py` | **Song song:** Tách module `relic_engine.py` riêng, chạy song song với `SB-25` (FE Cổ vật) theo contract `relic_choices` & `selected_relic_id`.
- **Mô tả:** *Là người chơi, sau khi đánh bại Boss tôi muốn hệ thống rút ngẫu nhiên 3 Cổ vật chưa sở hữu để tôi chọn 1 và áp dụng hiệu ứng nội tại lâu dài cho các màn sau.*
- **Sub-tasks (5 — 5 commits):**
  1. `[BE-1]` Tạo `backend/data/relics.json` gồm 8–10 Cổ vật (*Nhẫn Hút Máu 10%*, *Giáp Gai Phản 15%*, *Ngọc Giảm 5 MP Skill*, *Mặt Dây Hồi +5 MP/lượt*, *Bùa Chí Mạng +15%*, *Bình Vĩnh Cửu +1 bình máu*, *Kiếm Phá Giáp*, *Trái Tim Hồi Phục*).
  2. `[BE-2]` Viết hàm `roll_boss_relics(owned_ids)` trong `relic_engine.py` rút ngẫu nhiên 3 Cổ vật chưa sở hữu và gắn `relic_choices` vào `StageReward` khi thắng màn Boss.
  3. `[BE-3]` Mở rộng `UpgradeRequest` nhận `selected_relic_id: Optional[str] = None`, validate chỉ cho chọn relic nằm trong `relic_choices` của màn Boss và lưu vào `player.relics`.
  4. `[BE-4]` Implement các hook nội tại trong `relic_engine.py` (hút máu, phản đòn, giảm MP skill, hồi MP mỗi lượt, tăng chí mạng, thêm bình máu đầu màn) để `battle_engine.py` gọi gọn qua 1 giao diện thống nhất.
  5. `[BE-TEST]` Viết Pytest trong `backend/tests/test_relics.py` kiểm tra validate chọn relic (chặn màn thường, chặn ID sai/trùng) và xác nhận từng hiệu ứng nội tại kích hoạt đúng.
- **Tiêu chí nghiệm thu (AC):**
  - Chỉ màn Boss mới trả `relic_choices` (3 Cổ vật không trùng với đã sở hữu); chọn Cổ vật không hợp lệ trả lỗi HTTP `400`.
  - Cổ vật đã chọn được lưu xuyên suốt lượt chơi, kích hoạt đúng hiệu ứng trong chiến đấu và `pytest tests/test_relics.py` pass 100%.

#### `SB-20`: Chế độ Độ khó (`Dễ` / `Thường` / `Ác Mộng`)
- **Loại:** User Story | **Ưu tiên:** Medium | **Story Points:** `2`
- **Phạm vi file:** `StartBattleRequest` (`difficulty`), hệ số nhân trong `stage_generator.py`, bộ chọn độ khó trên `#character-select-screen`, `backend/tests/test_difficulty.py` | **Song song:** Độc lập với tất cả các SB khác.
- **Mô tả:** *Là người chơi, tôi muốn chọn mức độ khó (`Dễ`, `Thường`, `Ác Mộng`) trước khi vào trận để tùy chỉnh thử thách và nhận thưởng xứng đáng ở chế độ Ác Mộng.*
- **Sub-tasks (5 — 5 commits):**
  1. `[BE-1]` Cập nhật `StartBattleRequest` và `BattleStateResponse` hỗ trợ `difficulty: Literal["easy", "normal", "nightmare"] = "normal"` và lưu vào session trận đấu.
  2. `[BE-2]` Cập nhật `stage_generator.py` áp hệ số chỉ số địch theo độ khó (`easy ×0.85`, `normal ×1.0`, `nightmare ×1.25`) và cộng thêm `+1` Điểm Tiềm Năng màn Boss khi chơi `nightmare`.
  3. `[BE-TEST]` Viết Pytest trong `backend/tests/test_difficulty.py` xác nhận hệ số chỉ số 3 mức độ khó, thưởng Boss `nightmare` và giá trị mặc định `normal`.
  4. `[FE-1]` Dựng bộ chọn 3 nút Độ khó (`Dễ`, `Thường`, `Ác Mộng`) kèm chú thích hệ số ngay trên màn hình Chọn nhân vật (`#character-select-screen`).
  5. `[FE-2]` Gửi `difficulty` khi gọi `POST /api/battle/start` và hiển thị huy hiệu Độ khó trên HUD sân đấu (`#battle-screen`).
- **Tiêu chí nghiệm thu (AC):**
  - Chọn `Dễ` / `Thường` / `Ác Mộng` trên trình duyệt làm chỉ số Quái/Boss thay đổi đúng hệ số từ Màn 1 đến mọi màn sau; mặc định là `normal` nếu không truyền.
  - Huy hiệu Độ khó hiển thị rõ trên HUD sân đấu và `pytest tests/test_difficulty.py` pass 100%.

#### `SB-21`: Frontend Bảng xếp hạng Top 10 & Bảng Tổng kết Lượt chơi (Run Summary)
- **Loại:** User Story | **Ưu tiên:** High | **Story Points:** `3`
- **Phạm vi file:** `frontend/js/leaderboard_ui.js`, `frontend/css/leaderboard.css`, `frontend/js/api.js`, `frontend/index.html` | **Song song:** Chạy song song trực tiếp với `SB-15` (BE Leaderboard) bằng mock JSON trước khi nối API thật.
- **Mô tả:** *Là người chơi, khi kết thúc trận tôi muốn xem bảng thống kê chi tiết lượt chơi, nhập tên lưu kỷ lục và xem bảng xếp hạng Top 10 ngay trong giao diện game.*
- **Sub-tasks (5 — 5 commits):**
  1. `[FE-1]` Bổ sung 2 hàm `submitLeaderboard(payload)` và `fetchLeaderboard(filters)` vào `frontend/js/api.js`.
  2. `[FE-2]` Dựng **Bảng Tổng kết lượt chơi (Run Summary)** trong Popup Game Over (`#result-dialog`) hiển thị: Số màn vượt qua, Boss đã hạ, Tổng sát thương gây ra, Tổng HP đã hồi và Tổng số lượt.
  3. `[FE-3]` Thêm form nhập tên & nút **Lưu Kỷ Lục** trong Popup Game Over (validate tên không rỗng, khóa nút khi đang gửi, hiển thị thứ hạng vừa đạt).
  4. `[FE-4]` Dựng giao diện Modal `<dialog>` **Top 10 Bảng xếp hạng** (`frontend/css/leaderboard.css` & markup trong `index.html`) kèm nút mở từ màn hình Chọn nhân vật và Game Over.
  5. `[FE-5]` Viết logic tải, lọc theo độ khó/nhân vật, render bảng Top 10 và xử lý trạng thái rỗng/lỗi mạng trong `frontend/js/leaderboard_ui.js`.
- **Tiêu chí nghiệm thu (AC):**
  - Kiểm tra trên trình duyệt luồng thua trận → xem Run Summary khớp diễn biến → nhập tên lưu kỷ lục → mở Modal Top 10 thấy tên mình đúng thứ hạng mà không cần tải lại trang.
  - Xử lý gọn trạng thái bảng xếp hạng chưa có dữ liệu hoặc khi lỗi mạng (không vỡ UI).

#### `SB-22`: Backend Hệ sinh thái 10 Kiểu Quái thường Ngẫu nhiên
- **Loại:** User Story | **Ưu tiên:** High | **Story Points:** `3`
- **Phạm vi file:** `backend/data/normal_enemies.json`, `backend/services/normal_enemies.py`, `backend/tests/test_normal_enemies.py` | **Song song:** Độc lập với `SB-18` (Boss Thất Đại Tội) và chạy song song với `SB-23` (FE 10 Quái thường).
- **Mô tả:** *Là người chơi, ở mỗi màn thường tôi muốn gặp ngẫu nhiên 1 trong 10 loại quái có chỉ số thiên hướng, lối đánh Bot và nội tại đặc trưng khác nhau.*
- **Sub-tasks (5 — 5 commits):**
  1. `[BE-1]` Tạo `backend/data/normal_enemies.json` khai báo đủ **10 Quái thường** (*Slime Bóng Tối*, *Goblin Đạo Tặc*, *Bộ Xương Kiếm Sĩ*, *Kỵ Sĩ Giáp Sắt*, *Golem Đá Cổ*, *Ma Sói Hoang*, *Pháp Sư Hắc Ám*, *Dơi Hút Máu*, *Sát Thủ Bóng Đêm*, *Quỷ Lửa Nhỏ*) với `stat_multipliers`, `ai_profile`, `passive`, `theme_color`, `avatar_variant`.
  2. `[BE-2]` Viết hàm chọn ngẫu nhiên quái trong `normal_enemies.py` (không lặp cùng 1 loại ở 2 màn thường liên tiếp) và áp `stat_multipliers` lên chỉ số gốc màn `n` từ `stage_generator.py`.
  3. `[BE-3]` Tích hợp `ai_profile` vào `bot_logic.py` để mỗi nhóm quái có xu hướng hành động riêng (Kỵ Sĩ/Golem hay Phòng thủ, Pháp Sư/Goblin hay dùng Skill).
  4. `[BE-4]` Implement nội tại đặc trưng nhẹ cho nhóm quái đặc biệt (*Dơi Hút Máu* hồi 15% sát thương, *Sát Thủ* 15% chí mạng, *Quỷ Lửa Nhỏ* gây Thiêu đốt nhẹ 1 lượt) và gắn metadata quái vào `Fighter`.
  5. `[BE-TEST]` Viết Pytest trong `backend/tests/test_normal_enemies.py` xác nhận đủ 10 loại quái, không trùng liên tiếp, giữ đúng tăng tiến cấp số nhân và nội tại kích hoạt chính xác.
- **Tiêu chí nghiệm thu (AC):**
  - Màn thường sinh ngẫu nhiên trong đủ 10 loại quái, không trùng liên tiếp 2 màn liền nhau và vẫn đảm bảo độ khó tăng theo màn `n`.
  - `pytest tests/test_normal_enemies.py` pass 100%.

#### `SB-23`: Frontend 10 Tạo hình SVG Quái thường & Thông tin Quái trên HUD
- **Loại:** User Story | **Ưu tiên:** High | **Story Points:** `3`
- **Phạm vi file:** `frontend/js/enemy_avatars.js`, `frontend/css/enemy_themes.css`, `frontend/index.html`, `frontend/js/ui.js` | **Song song:** Chạy song song trực tiếp với `SB-22` (BE 10 Quái thường) nhờ contract `avatar_variant`, `theme_color`, `archetype`, `passive_desc`.
- **Mô tả:** *Là người chơi, tôi muốn nhìn thấy tạo hình SVG, tông màu, nhóm quái và mô tả nội tại riêng cho từng loại trong 10 Quái thường trên sân đấu.*
- **Sub-tasks (5 — 5 commits):**
  1. `[FE-1]` Khởi tạo `frontend/js/enemy_avatars.js` kèm helper dựng SVG và tạo **5 biến thể Quái nhóm Cận chiến/Phòng thủ** (*Slime*, *Goblin*, *Bộ Xương*, *Kỵ Sĩ Giáp Sắt*, *Golem Đá*).
  2. `[FE-2]` Bổ sung **5 biến thể Quái nhóm Tốc độ/Phép/Hiệu ứng** (*Ma Sói*, *Pháp Sư Hắc Ám*, *Dơi Hút Máu*, *Sát Thủ*, *Quỷ Lửa Nhỏ*) vào `enemy_avatars.js`.
  3. `[FE-3]` Viết `frontend/css/enemy_themes.css` định nghĩa bảng màu phát sáng, viền sân đấu phe địch và nhãn `archetype` theo `theme_color` của từng loại quái.
  4. `[FE-4]` Thêm phần tử hiển thị nhãn nhóm (`archetype`) và mô tả nội tại ngắn vào `#enemy-hud` và khu vực Bot trên Sân đấu 1v1 trong `frontend/index.html`.
  5. `[FE-5]` Tích hợp `renderNormalEnemyAvatar(bot)` và cập nhật thông tin Quái (kèm fallback về SVG mặc định nếu thiếu `avatar_variant`) trong `frontend/js/ui.js` & `main.js`.
- **Tiêu chí nghiệm thu (AC):**
  - Cả 10 Quái thường hiển thị đúng tạo hình SVG, tông màu, nhãn nhóm và mô tả nội tại trên sân đấu và `#enemy-hud` ở độ phân giải 1280×720+ mà không vỡ khung hay trùng ID SVG.

#### `SB-24`: Frontend 7 Tạo hình SVG Boss Thất Đại Tội & Banner Xuất hiện Boss
- **Loại:** User Story | **Ưu tiên:** High | **Story Points:** `3`
- **Phạm vi file:** `frontend/js/boss_avatars.js`, `frontend/css/boss_banner.css`, `frontend/index.html`, `frontend/js/ui.js` | **Song song:** Chạy song song trực tiếp với `SB-18` (BE 7 Boss) và `SB-23` (FE Quái thường) nhờ tách file riêng.
- **Mô tả:** *Là người chơi, khi bước vào màn Boss tôi muốn thấy banner xuất hiện hoành tráng và tạo hình SVG đặc trưng riêng cho từng Boss trong Thất Đại Tội.*
- **Sub-tasks (5 — 5 commits):**
  1. `[FE-1]` Khởi tạo `frontend/js/boss_avatars.js` và dựng **4 tạo hình SVG Đại Tội**: **Kiêu Ngạo** (Vương miện vàng), **Phẫn Nộ** (Song đao đỏ rực), **Tham Lam** (Trượng vàng đồng), **Đố Kỵ** (Mắt quỷ xanh lục).
  2. `[FE-2]` Dựng **3 tạo hình SVG Đại Tội còn lại** trong `boss_avatars.js`: **Ham Ăn** (Hàm quái tím đậm), **Sắc Dục** (Hào quang hồng cánh sen), **Lười Biếng** (Khiên nặng xanh chàm).
  3. `[FE-3]` Thiết kế **Banner xuất hiện Boss** (`frontend/css/boss_banner.css` & markup trong `index.html` — VD: `⚔️ ĐẠI TỘI PHẪN NỘ — SATAN`) hiển thị khi vào màn Boss và tự ẩn mượt sau 2 giây.
  4. `[FE-4]` Bổ sung thẻ hiển thị tên Chiêu thức đặc trưng + Nội tại Đại Tội và hiệu ứng hào quang nền sân đấu theo `theme_color` trên `#enemy-hud`.
  5. `[FE-5]` Nối logic nhận diện `bot.is_boss` & `bot.sin_key` trong `frontend/js/ui.js` & `main.js` để kích hoạt đúng SVG Boss, banner giới thiệu và màu hào quang khi sang màn Boss.
- **Tiêu chí nghiệm thu (AC):**
  - Cả 7 Boss Thất Đại Tội hiển thị sắc nét trên màn hình 1280×720+ với tạo hình SVG riêng, màu chủ đạo riêng, banner giới thiệu mượt và mô tả cơ chế không đè HUD.

#### `SB-25`: Frontend Chọn 1/3 Thẻ Cổ vật sau Boss & Thanh Icon Cổ vật
- **Loại:** User Story | **Ưu tiên:** High | **Story Points:** `3`
- **Phạm vi file:** `frontend/js/relic_ui.js`, `frontend/css/relics.css`, `frontend/index.html`, `frontend/js/main.js` | **Song song:** Chạy song song trực tiếp với `SB-19` (BE Cổ vật) bằng mock `relic_choices` trước khi nối API thật.
- **Mô tả:** *Là người chơi, sau khi thắng Boss tôi muốn thấy 3 thẻ Cổ vật đẹp mắt trong Popup Nâng cấp để chọn 1 và theo dõi các Cổ vật đang sở hữu ngay trên sân đấu.*
- **Sub-tasks (5 — 5 commits):**
  1. `[FE-1]` Thêm khung chứa 3 thẻ Cổ vật bên trong Popup Nâng cấp `#upgrade-dialog` và vùng **Thanh Icon Cổ vật đang sở hữu** dưới bảng Người chơi trong `frontend/index.html`.
  2. `[FE-2]` Viết `frontend/css/relics.css` style 3 thẻ Cổ vật (hiệu ứng hover, viền sáng khi chọn, màu độ hiếm) và style thanh icon + tooltip.
  3. `[FE-3]` Viết hàm render 3 thẻ Cổ vật và quản lý chọn/đổi 1 trong 3 Cổ vật trong `frontend/js/relic_ui.js` (tự động ẩn hoàn toàn khu vực Cổ vật ở màn thường).
  4. `[FE-4]` Viết hàm render **Thanh Icon Cổ vật đang sở hữu** kèm tooltip mô tả chi tiết (hỗ trợ cả hover chuột và focus bàn phím) trong `relic_ui.js`.
  5. `[FE-5]` Tích hợp `relic_ui.js` vào `frontend/js/main.js`: nạp `reward.relic_choices` khi mở Popup sau Boss, gửi kèm `selected_relic_id` qua `upgradeBattle(...)` và cập nhật thanh icon khi sang màn mới.
- **Tiêu chí nghiệm thu (AC):**
  - Màn thường không hiện khung Cổ vật; màn Boss hiện đủ 3 thẻ, chọn 1 thẻ và xác nhận sẽ hiển thị icon + tooltip tương ứng trên thanh sở hữu và duy trì qua các màn tiếp theo.

#### `SB-26`: Hiển thị Trạng thái (Buff/Debuff) & Cảnh báo Chiêu cuối Boss
- **Loại:** User Story | **Ưu tiên:** Medium | **Story Points:** `3`
- **Phạm vi file:** `status_effects` & `boss_turns_until_skill` trong `battle_engine.py`, `backend/tests/test_status_and_telegraph.py`, `frontend/js/status_ui.js`, `frontend/css/status_badges.css` | **Song song:** Độc lập với tất cả các SB còn lại.
- **Mô tả:** *Là người chơi, tôi muốn nhìn thấy rõ các hiệu ứng Buff/Debuff đang tác động trên cả 2 phe và nhận cảnh báo trước lượt thứ 3 của Boss để chủ động bấm Phòng thủ.*
- **Sub-tasks (5 — 5 commits):**
  1. `[BE-1]` Chuẩn hóa danh sách `status_effects` (`id`, `label`, `kind`: `buff`/`debuff`, `remaining_turns`) cho cả `player` và `bot` (Thiêu đốt, Phòng thủ, Suy yếu, Cuồng nộ) trong `battle_models.py` & `battle_engine.py`.
  2. `[BE-2]` Tính và trả trường `boss_turns_until_skill` (số lượt còn lại đến lượt chia hết cho 3 khi Boss đủ MP) trong `BattleStateResponse` / `ActionResponse`.
  3. `[BE-TEST]` Viết Pytest trong `backend/tests/test_status_and_telegraph.py` kiểm tra vòng đời `status_effects` (kích hoạt, giảm lượt, hết hạn) và đếm ngược `boss_turns_until_skill`.
  4. `[FE-1]` Dựng `frontend/js/status_ui.js` và `frontend/css/status_badges.css` hiển thị hàng badge trạng thái (🔥 Thiêu đốt, 🛡️ Phòng thủ, 💔 Suy yếu, 💢 Cuồng nộ) kèm số lượt còn lại dưới thanh HP/MP 2 bên.
  5. `[FE-2]` Dựng thanh cảnh báo nổi bật `⚠️ BOSS SẮP TUNG CHIÊU CUỐI Ở LƯỢT TỚI!` trên sân đấu khi `boss_turns_until_skill === 1` và nối cập nhật vào `main.js`.
- **Tiêu chí nghiệm thu (AC):**
  - Kiểm tra trên trình duyệt: badge trạng thái xuất hiện đúng khi kích hoạt, giảm số lượt theo từng lượt và tự biến mất khi hết hạn; cảnh báo Boss xuất hiện đúng trước lượt thứ 3, 6, 9... khi Boss đủ MP và ẩn sau khi Boss tung chiêu.
  - `pytest tests/test_status_and_telegraph.py` pass 100%.

---

## 3. Lộ trình chia Sprint đề xuất (3 Sprints)

> Tổng khối lượng toàn dự án: **81 Story Points** (phân bổ qua 3 Sprints).
> - **Tiến độ hiện tại:** Đã hoàn thành `SB-1` → `SB-13` (**44 Points**).
> - **Còn lại (không tính test `SB-17`):** **12 SB tính năng** (mỗi SB đúng **5 Sub-tasks**, tổng **34 Points**, thiết kế để làm **song song**) + `SB-17` Kiểm thử & Demo (**3 Points**).

### Sprint 1: MVP — Khởi tạo & Đánh 1v1 cơ bản (`21 Points` — Đã hoàn thành)
- **Mục tiêu Sprint:** Cả nhóm làm quen mượt mà với quy trình tạo nhánh GitHub, tạo PR, review code và kéo thả Jira; ra được bản game chơi 1v1 đánh thường đến khi có Thắng/Thua ngay trên trình duyệt.
- **Danh sách Ticket:** `SB-1` (2), `SB-2` (1), `SB-3` (2), `SB-4` (3), `SB-5` (5), `SB-8` (3), `SB-9` (5).

### Sprint 2: Chiến thuật, Nhân vật, Leo tháp Vô tận & Nâng cấp (`23 Points` — Đã hoàn thành)
- **Mục tiêu Sprint:** Hoàn thiện đầy đủ luật chơi Turn-Based (Skill, Defend, Heal), Bot PvC theo quy tắc, Battle Log, chọn 3 nhân vật, cơ chế sinh màn vô tận có Boss mỗi 3 màn và hệ thống cộng Điểm Tiềm Năng / nâng Level Skill sau Boss.
- **Danh sách Ticket:** `SB-6` (5), `SB-7` (3), `SB-10` (2), `SB-11` (3), `SB-12` (5), `SB-13` (5).

### Sprint 3: Hoàn thiện, Đa dạng Quái/Boss & Mở rộng Gameplay (`37 Points` — 12 SB tính năng × 5 sub-tasks + 1 Task kiểm thử)
- **Mục tiêu Sprint:** Nâng cấp toàn diện trải nghiệm hình–tiếng, đa dạng hóa 10 Quái thường & 7 Boss Thất Đại Tội, bổ sung Cổ vật Boss, Độ khó, Trạng thái/Cảnh báo, Bảng xếp hạng & Tổng kết lượt chơi theo mô hình chia nhánh song song, sau đó kiểm thử và phát hành lên `main`.
- **Ma trận 12 SB tính năng có thể chạy song song (`34 Points` — 60 Sub-tasks):**

| Nhóm tính năng | Nhánh Song song A (5 sub-tasks) | Nhánh Song song B (5 sub-tasks) |
| :--- | :--- | :--- |
| **Nghe – Nhìn** | `SB-14` (3) — CSS Animations & Số sát thương bay `[FE]` | `SB-16` (2) — Âm thanh Chiến đấu & Mute/Âm lượng `[FE]` |
| **Xếp hạng & Tổng kết** | `SB-15` (3) — API Bảng xếp hạng & Lưu JSON `[BE]` | `SB-21` (3) — UI Top 10 & Run Summary `[FE]` |
| **10 Quái thường** | `SB-22` (3) — Dữ liệu, AI & Nội tại 10 Quái `[BE]` | `SB-23` (3) — 10 Tạo hình SVG Quái & HUD `[FE]` |
| **7 Boss Thất Đại Tội** | `SB-18` (3) — Xoay vòng & Cơ chế 7 Đại Tội `[BE]` | `SB-24` (3) — 7 Tạo hình SVG Boss & Banner `[FE]` |
| **Cổ vật Boss (Relics)** | `SB-19` (3) — Dữ liệu, Roll 3 Cổ vật & Hook nội tại `[BE]` | `SB-25` (3) — Thẻ chọn 1/3 Cổ vật & Thanh Icon `[FE]` |
| **Độ khó & Trạng thái** | `SB-20` (2) — Chế độ Độ khó (`Dễ`/`Thường`/`Ác Mộng`) `[BE+FE]` | `SB-26` (3) — Badge Trạng thái & Cảnh báo Chiêu cuối Boss `[BE+FE]` |

- **Cách vận hành song song không xung đột (Merge Conflict):**
  1. **Bước 0 (Đầu Sprint):** Nhóm thống nhất 1 lần bộ hợp đồng JSON (tên trường `difficulty`, `avatar_variant`, `theme_color`, `sin_key`, `relic_choices`, `selected_relic_id`, `status_effects`, `boss_turns_until_skill`, `stats`, `LeaderboardEntry`).
  2. **Triển khai đồng thời:** Mỗi SB làm trên nhánh `feature/SB-xx` và module/file riêng đã phân công ở mục *Phạm vi file*; các SB Frontend (`SB-21`, `SB-23`, `SB-24`, `SB-25`) dùng dữ liệu mẫu theo hợp đồng để dựng & test giao diện độc lập ngay mà không phải chờ BE xong.
  3. **Ghép nối & Kiểm thử (`SB-17` — 3 Points):** Merge lần lượt các PR đã pass review vào `develop`, nối các điểm tích hợp mỏng ở `main.js` / `battle_engine.py`, chạy `pytest` 100% pass và chạy demo trọn vẹn.

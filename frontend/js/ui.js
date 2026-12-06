// SB-10 [FE-2][FE-3]: Hiển thị Nhật ký trận đấu (Battle Log)
const battleLogList = document.getElementById("battle-log");

// Chọn class màu cho 1 dòng log (xem CSS mục "6. NHẬT KÝ TRẬN ĐẤU")
function getLogClass(message, state, isLastLog) {
    const isBattleOver =
        state?.status === "player_win" || state?.status === "bot_win";

    // Dòng cuối của trận đã kết thúc là thông báo thắng / thua
    if (isBattleOver && isLastLog) return "log-system";

    // Backend viết mỗi dòng log bắt đầu bằng tên bên hành động
    if (state?.player?.name && message.startsWith(state.player.name)) {
        return "log-player";
    }
    if (state?.bot?.name && message.startsWith(state.bot.name)) {
        return "log-bot";
    }
    return "log-system";
}

// Tạo 1 dòng <li> rồi thêm vào cuối khung log
function appendLogEntry(message, logClass) {
    const entry = document.createElement("li");
    entry.className = `log-entry ${logClass}`;
    // Dùng textContent (không dùng innerHTML) để tên người chơi không chèn được HTML
    entry.textContent = message;
    battleLogList.append(entry);
}

// Nhận mảng logs từ response, thêm từng dòng vào #battle-log rồi tự cuộn tới dòng mới nhất
export function renderBattleLogs(logs, state) {
    if (!battleLogList || !Array.isArray(logs) || logs.length === 0) return;

    logs.forEach((message, index) => {
        const isLastLog = index === logs.length - 1;
        appendLogEntry(message, getLogClass(message, state, isLastLog));
    });

    battleLogList.scrollTop = battleLogList.scrollHeight;
}

// Thêm 1 thông báo chung (ví dụ lỗi từ backend) và cuộn tới dòng đó
export function addSystemLog(message) {
    if (!battleLogList || !message) return;

    appendLogEntry(message, "log-system");
    battleLogList.scrollTop = battleLogList.scrollHeight;
}

// Xóa hết log khi bắt đầu trận mới / chơi lại
export function clearBattleLogs() {
    if (!battleLogList) return;
    battleLogList.replaceChildren();
}
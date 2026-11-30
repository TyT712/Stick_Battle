// SB-28 (FE2): gọi API khi mở trang và hiển thị phản hồi
async function showApiStatus() {
    // Tạo dòng trạng thái ngay dưới tiêu đề game
    const statusText = document.createElement("div");
    statusText.id = "api-status";
    statusText.textContent = "Đang kết nối API...";
    document.querySelector(".game-header").appendChild(statusText);

    try {
        const data = await checkHealth();
        statusText.textContent = `API: ${data.status} (${data.service})`;
        statusText.style.color = "#2ed573";
        console.log("Phản hồi từ /api/health:", data);
    } catch (error) {
        statusText.textContent = "Không kết nối được API. Kiểm tra server và CORS.";
        statusText.style.color = "#ff4757";
        console.error("Lỗi gọi API:", error);
    }
}

document.addEventListener("DOMContentLoaded", showApiStatus);
// SB-28 (FE2): các hàm gọi API backend
const API_BASE_URL = "http://localhost:8000";

// Gọi GET /api/health để kiểm tra backend còn hoạt động
async function checkHealth() {
    const response = await fetch(`${API_BASE_URL}/api/health`);

    if (!response.ok) {
        throw new Error(`Server trả về lỗi HTTP ${response.status}`);
    }

    return response.json();
}
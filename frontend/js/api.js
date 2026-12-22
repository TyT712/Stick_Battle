// Module gọi API Backend (FastAPI)
const FALLBACK_API_BASE_URL = "http://localhost:8000/api";
export const DEFAULT_REQUEST_TIMEOUT_MS = 12000;

function normalizeBaseUrl(rawUrl) {
    if (typeof rawUrl !== "string") return "";
    return rawUrl.trim().replace(/\/+$/, "");
}

function readConfiguredApiBaseUrl(doc = globalThis.document, env = globalThis) {
    const globalOverride =
        normalizeBaseUrl(env?.STICK_BATTLE_API_BASE) ||
        normalizeBaseUrl(env?.STICK_BATTLE_API_BASE_URL);
    if (globalOverride) return globalOverride;

    const metaContent =
        doc
            ?.querySelector?.('meta[name="stick-battle-api-base"]')
            ?.getAttribute?.("content") ||
        doc
            ?.querySelector?.('meta[name="stick-battle-api-base-url"]')
            ?.getAttribute?.("content");
    const metaOverride = normalizeBaseUrl(metaContent);
    if (metaOverride) return metaOverride;

    return "";
}

/**
 * Xác định API base URL linh hoạt theo cấu hình hoặc origin hiện tại:
 * 1. window.STICK_BATTLE_API_BASE (hoặc fallback STICK_BATTLE_API_BASE_URL / thẻ <meta>)
 * 2. Production / reverse proxy / cùng port 8000 -> `${origin}/api`
 * 3. Dev server khác port (Live Server, http.server, LAN IP) -> `${protocol}//${hostname}:8000/api`
 * 4. Mở trực tiếp qua file:// hoặc môi trường không có location -> fallback localhost:8000/api
 */
export function resolveApiBaseUrl(
    loc = globalThis.location,
    doc = globalThis.document,
    env = globalThis
) {
    const configured = readConfiguredApiBaseUrl(doc, env);
    if (configured) return configured;

    const protocol = loc?.protocol;
    const hostname = loc?.hostname;
    if ((protocol === "http:" || protocol === "https:") && hostname) {
        const port = String(loc.port || "");
        if (!port || port === "8000") {
            const origin = normalizeBaseUrl(loc.origin || `${protocol}//${hostname}${port ? `:${port}` : ""}`);
            return `${origin}/api`;
        }
        return `${protocol}//${hostname}:8000/api`;
    }

    return FALLBACK_API_BASE_URL;
}

export const API_BASE_URL = resolveApiBaseUrl();

function getActiveApiBaseUrl() {
    return readConfiguredApiBaseUrl() || API_BASE_URL;
}

function createTimeoutError(timeoutMs) {
    const seconds = Math.max(1, Math.round(timeoutMs / 1000));
    const error = new Error(
        `Kết nối tới máy chủ quá thời gian chờ (${seconds}s). Vui lòng kiểm tra backend và thử lại.`
    );
    error.name = "TimeoutError";
    error.code = "REQUEST_TIMEOUT";
    return error;
}

export async function fetchWithTimeout(
    url,
    { signal: externalSignal, timeoutMs = DEFAULT_REQUEST_TIMEOUT_MS, ...fetchOptions } = {}
) {
    const controller = new AbortController();
    let timedOut = false;
    let timeoutId = null;

    const onExternalAbort = () => {
        controller.abort(externalSignal?.reason);
    };

    if (externalSignal) {
        if (externalSignal.aborted) {
            controller.abort(externalSignal.reason);
        } else {
            externalSignal.addEventListener("abort", onExternalAbort, { once: true });
        }
    }

    if (!controller.signal.aborted && Number.isFinite(timeoutMs) && timeoutMs > 0) {
        timeoutId = setTimeout(() => {
            timedOut = true;
            controller.abort();
        }, timeoutMs);
    }

    try {
        return await fetch(url, {
            ...fetchOptions,
            signal: controller.signal,
        });
    } catch (error) {
        if (timedOut && !externalSignal?.aborted) {
            throw createTimeoutError(timeoutMs);
        }
        throw error;
    } finally {
        if (timeoutId !== null) {
            clearTimeout(timeoutId);
        }
        if (externalSignal) {
            externalSignal.removeEventListener("abort", onExternalAbort);
        }
    }
}

async function parseErrorMessage(response) {
    try {
        const errorData = await response.json();
        if (typeof errorData.detail === "string") {
            return errorData.detail;
        }
        if (Array.isArray(errorData.detail) && errorData.detail.length > 0) {
            return errorData.detail[0].msg || `HTTP ${response.status}`;
        }
    } catch {
        // Bỏ qua nếu response không phải JSON
    }
    return `Server trả về lỗi HTTP ${response.status}`;
}

async function requestJson(path, options = {}) {
    const response = await fetchWithTimeout(`${getActiveApiBaseUrl()}${path}`, options);

    if (!response.ok) {
        throw new Error(await parseErrorMessage(response));
    }

    return response.json();
}

// GET /api/health - Kiểm tra backend đang hoạt động
export async function checkHealth(signal) {
    return requestJson("/health", { signal });
}

// GET /api/characters - Nạp danh sách 3 lớp nhân vật từ Backend
export async function fetchCharacters(signal) {
    return requestJson("/characters", { signal });
}

// POST /api/battle/start - Khởi tạo trận đấu mới
export async function startBattle(
    playerName = "Stickman",
    characterType = "warrior",
    difficulty = "normal",
    signal
) {
    return requestJson("/battle/start", {
        method: "POST",
        signal,
        headers: {
            "Content-Type": "application/json",
        },
        body: JSON.stringify({
            player_name: playerName || "Stickman",
            character_type: characterType || "warrior",
            difficulty,
        }),
    });
}

export { startBattle as startBattleApi };

// POST /api/battle/action - Gửi hành động chiến đấu của người chơi
export async function sendAction(battleId, action, signal) {
    return requestJson("/battle/action", {
        method: "POST",
        signal,
        headers: {
            "Content-Type": "application/json",
        },
        body: JSON.stringify({
            battle_id: battleId,
            action,
        }),
    });
}

// POST /api/battle/upgrade - Nâng cấp chỉ số/kỹ năng và sang màn tiếp theo
export async function upgradeBattle(payload, signal) {
    return requestJson("/battle/upgrade", {
        method: "POST",
        signal,
        headers: {
            "Content-Type": "application/json",
        },
        body: JSON.stringify(payload),
    });
}

// POST /api/leaderboard - Lưu kỷ lục lượt chơi
export async function submitLeaderboard(payload, signal) {
    return requestJson("/leaderboard", {
        method: "POST",
        signal,
        headers: {
            "Content-Type": "application/json",
        },
        body: JSON.stringify(payload),
    });
}

// GET /api/leaderboard - Lấy bảng xếp hạng, có thể lọc theo độ khó/nhân vật
export async function fetchLeaderboard(filters = {}, signal) {
    const query = new URLSearchParams();
    for (const key of ["difficulty", "character_type"]) {
        const value = filters?.[key];
        if (value !== undefined && value !== null && String(value).trim()) {
            query.set(key, String(value).trim());
        }
    }

    const queryString = query.toString();
    return requestJson(`/leaderboard${queryString ? `?${queryString}` : ""}`, { signal });
}

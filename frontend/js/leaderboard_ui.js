import { fetchLeaderboard } from "./api.js";

function normalizeCount(value) {
    const number = typeof value === "number" ? value : Number(value);
    if (!Number.isFinite(number) || number < 0) return 0;
    return Math.floor(number);
}

function formatCount(value) {
    return new Intl.NumberFormat("vi-VN").format(normalizeCount(value));
}

let leaderboardRequestToken = 0;

function setLeaderboardState(state, message = "", { showClearFilters = false } = {}) {
    const empty = document.getElementById("leaderboard-empty");
    const error = document.getElementById("leaderboard-error");
    const panels = {
        loading: document.getElementById("leaderboard-loading"),
        empty: document.getElementById("leaderboard-empty-state") ?? empty,
        error: document.getElementById("leaderboard-error-state") ?? error,
        table: document.getElementById("leaderboard-table-wrap"),
    };
    for (const [name, panel] of Object.entries(panels)) {
        if (panel) panel.hidden = name !== state;
    }

    if (empty) {
        empty.textContent = state === "empty" ? message || "Chưa có dữ liệu bảng xếp hạng." : "";
    }
    if (error) {
        error.textContent = state === "error" ? message || "Không thể tải bảng xếp hạng. Vui lòng thử lại." : "";
    }

    const clearFiltersButton = document.getElementById("btn-clear-leaderboard-filters");
    if (clearFiltersButton) {
        clearFiltersButton.hidden = !(state === "empty" && showClearFilters);
    }
}

function resetLeaderboardFilterControls() {
    const difficultySelect = document.getElementById("leaderboard-filter-difficulty");
    const characterSelect = document.getElementById("leaderboard-filter-character");
    if (difficultySelect) difficultySelect.value = "";
    if (characterSelect) characterSelect.value = "";
}

function clearLeaderboardFilters() {
    resetLeaderboardFilterControls();
    loadLeaderboard();
}

function getLeaderboardFilters() {
    const difficultySelect = document.getElementById("leaderboard-filter-difficulty");
    const characterSelect = document.getElementById("leaderboard-filter-character");
    const difficulty = difficultySelect?.value || "";
    const characterType = characterSelect?.value || "";

    return {
        difficulty,
        character_type: characterType,
    };
}

// Nhãn và class màu của badge Độ khó (màu khớp nút chọn độ khó ở màn chọn tướng)
const DIFFICULTY_BADGES = new Map([
    ["easy", { label: "Dễ", className: "difficulty-easy" }],
    ["normal", { label: "Thường", className: "difficulty-normal" }],
    ["nightmare", { label: "Ác Mộng", className: "difficulty-nightmare" }],
]);
const UNKNOWN_DIFFICULTY_BADGE = { label: "Không rõ", className: "difficulty-unknown" };

// Nhãn tiếng Việt, icon và class màu của badge Nhân vật
const CHARACTER_BADGES = new Map([
    ["warrior", { icon: "⚔️", label: "Kiếm sĩ", className: "character-warrior" }],
    ["archer", { icon: "🏹", label: "Cung thủ", className: "character-archer" }],
    ["mage", { icon: "🔥", label: "Pháp sư", className: "character-mage" }],
]);
const UNKNOWN_CHARACTER_BADGE = { icon: "❔", label: "Không rõ", className: "character-unknown" };

function createLeaderboardBadge(className, label, icon = "") {
    const badge = document.createElement("span");
    badge.className = `leaderboard-badge ${className}`;
    if (icon) {
        const iconElement = document.createElement("span");
        iconElement.className = "leaderboard-badge-icon";
        iconElement.setAttribute("aria-hidden", "true");
        iconElement.textContent = icon;
        badge.appendChild(iconElement);
    }
    const labelElement = document.createElement("span");
    labelElement.textContent = label;
    badge.appendChild(labelElement);
    return badge;
}

function appendLeaderboardCell(row, value, className = "") {
    const cell = document.createElement("td");
    if (className) cell.className = className;
    cell.textContent = String(value);
    row.appendChild(cell);
}

// Ô Người chơi: tên + badge Độ khó nhỏ gọn bên cạnh (xuống dòng dưới nếu hẹp)
function appendLeaderboardPlayerCell(row, entry) {
    const cell = document.createElement("td");
    cell.className = "leaderboard-cell-player";

    const wrapper = document.createElement("div");
    wrapper.className = "leaderboard-player";

    const name = document.createElement("span");
    name.className = "leaderboard-player-name";
    name.textContent = String(entry.player_name ?? "").trim() || "Không rõ";

    const difficulty = DIFFICULTY_BADGES.get(entry.difficulty) ?? UNKNOWN_DIFFICULTY_BADGE;
    wrapper.append(
        name,
        createLeaderboardBadge(`leaderboard-difficulty ${difficulty.className}`, difficulty.label),
    );
    cell.appendChild(wrapper);
    row.appendChild(cell);
}

// Ô Nhân vật: icon + nhãn tiếng Việt, thiếu hoặc lạ dữ liệu thì hiện "Không rõ"
function appendLeaderboardCharacterCell(row, entry) {
    const cell = document.createElement("td");
    cell.className = "leaderboard-cell-character";

    const character = CHARACTER_BADGES.get(entry.character_type) ?? UNKNOWN_CHARACTER_BADGE;
    cell.appendChild(
        createLeaderboardBadge(
            `leaderboard-character ${character.className}`,
            character.label,
            character.icon,
        ),
    );
    row.appendChild(cell);
}

export function renderLeaderboard(entries = []) {
    const tableBody = document.getElementById("leaderboard-table-body");
    if (!tableBody) return;

    tableBody.replaceChildren();

    entries.slice(0, 10).forEach((rankedEntry, index) => {
        const entry = rankedEntry?.entry ?? rankedEntry ?? {};
        const stats = entry.stats ?? {};
        const rank = normalizeCount(rankedEntry?.rank ?? index + 1) || index + 1;
        const row = document.createElement("tr");

        appendLeaderboardCell(row, rank, "leaderboard-cell-rank");
        appendLeaderboardPlayerCell(row, entry);
        appendLeaderboardCharacterCell(row, entry);
        appendLeaderboardCell(row, formatCount(entry.highest_stage_cleared), "leaderboard-cell-number");
        appendLeaderboardCell(row, formatCount(stats.total_damage_dealt), "leaderboard-cell-number");
        appendLeaderboardCell(row, formatCount(stats.total_turns), "leaderboard-cell-number");

        tableBody.appendChild(row);
    });
}

export async function loadLeaderboard() {
    const requestToken = ++leaderboardRequestToken;
    const filters = getLeaderboardFilters();
    setLeaderboardState("loading");

    try {
        const response = await fetchLeaderboard(filters);
        if (requestToken !== leaderboardRequestToken) return;

        if (!Array.isArray(response)) {
            throw new Error("Dữ liệu bảng xếp hạng không đúng định dạng.");
        }

        if (response.length === 0) {
            const hasFilter = Boolean(filters.difficulty || filters.character_type);
            setLeaderboardState(
                "empty",
                hasFilter
                    ? "Không có bản ghi nào phù hợp với bộ lọc."
                    : "Chưa có dữ liệu bảng xếp hạng.",
                { showClearFilters: hasFilter },
            );
            return;
        }

        renderLeaderboard(response);
        setLeaderboardState("table");
    } catch (error) {
        if (requestToken !== leaderboardRequestToken) return;

        const detail = error instanceof Error && error.message
            ? error.message
            : "Không thể kết nối tới máy chủ.";
        const isNetworkError =
            error instanceof TypeError ||
            /failed to fetch|network|fetch/i.test(detail);
        setLeaderboardState(
            "error",
            isNetworkError
                ? "Không thể kết nối tới máy chủ. Vui lòng kiểm tra Backend hoặc thử lại."
                : `Không thể tải bảng xếp hạng: ${detail}`,
        );
    }
}

export function bindLeaderboardModalEvents() {
    const dialog = document.getElementById("leaderboard-dialog");
    const closeButton = document.getElementById("btn-close-leaderboard");
    const difficultyFilter = document.getElementById("leaderboard-filter-difficulty");
    const characterFilter = document.getElementById("leaderboard-filter-character");
    const retryButton = document.getElementById("btn-retry-leaderboard");
    const clearFiltersButton = document.getElementById("btn-clear-leaderboard-filters");
    const openButtons = [
        document.getElementById("btn-open-leaderboard-select"),
        document.getElementById("btn-open-leaderboard-result"),
    ].filter(Boolean);

    if (!dialog) return;

    for (const button of openButtons) {
        button.addEventListener("click", () => {
            // Mở từ popup Game Over: luôn hiện bảng đầy đủ, không giữ bộ lọc cũ của lần xem trước
            if (button.id === "btn-open-leaderboard-result") {
                resetLeaderboardFilterControls();
            }
            if (!dialog.open) {
                dialog.showModal();
            }
            loadLeaderboard();
        });
    }

    difficultyFilter?.addEventListener("change", loadLeaderboard);
    characterFilter?.addEventListener("change", loadLeaderboard);
    retryButton?.addEventListener("click", loadLeaderboard);
    clearFiltersButton?.addEventListener("click", clearLeaderboardFilters);

    closeButton?.addEventListener("click", () => {
        if (dialog.open) {
            dialog.close();
        }
    });

    dialog.addEventListener("click", (event) => {
        if (event.target === dialog) {
            dialog.close();
        }
    });

    dialog.addEventListener("cancel", (event) => {
        event.preventDefault();
        dialog.close();
    });

    document.addEventListener("keydown", (event) => {
        if (event.key === "Escape" && dialog.open) {
            event.preventDefault();
            dialog.close();
        }
    });
}

export function renderRunSummary(stats = {}) {
    const values = {
        "summary-stages-cleared":
            stats.stagesCleared ??
            stats.highest_stage_cleared ??
            stats.stage ??
            stats.clearedStages,
        "summary-bosses-defeated":
            stats.bossesDefeated ??
            stats.bosses_defeated,
        "summary-total-damage":
            stats.totalDamageDealt ??
            stats.total_damage_dealt,
        "summary-total-healing":
            stats.totalHpHealed ??
            stats.total_hp_healed,
        "summary-total-turns":
            stats.totalTurns ??
            stats.total_turns ??
            stats.turn_count,
    };

    for (const [id, value] of Object.entries(values)) {
        const element = document.getElementById(id);
        if (element) {
            element.textContent = formatCount(value);
        }
    }
}

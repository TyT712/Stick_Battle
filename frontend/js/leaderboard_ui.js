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
    const loading = document.getElementById("leaderboard-loading");
    const emptyState = document.getElementById("leaderboard-empty-state");
    const empty = document.getElementById("leaderboard-empty");
    const clearFiltersButton = document.getElementById("btn-clear-leaderboard-filters");
    const errorState = document.getElementById("leaderboard-error-state");
    const error = document.getElementById("leaderboard-error");
    const tableWrap = document.getElementById("leaderboard-table-wrap");

    if (loading) loading.hidden = state !== "loading";

    const isEmpty = state === "empty";
    if (emptyState) {
        emptyState.hidden = !isEmpty;
    } else if (empty) {
        empty.hidden = !isEmpty;
    }
    if (isEmpty && empty && message) {
        empty.textContent = message;
    }
    if (clearFiltersButton) {
        clearFiltersButton.hidden = !(isEmpty && showClearFilters);
    }

    const isError = state === "error";
    if (errorState) {
        errorState.hidden = !isError;
    } else if (error) {
        error.hidden = !isError;
    }
    if (isError && error && message) {
        error.textContent = message;
    }

    if (tableWrap) tableWrap.hidden = state !== "table";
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

function appendLeaderboardCell(row, value) {
    const cell = document.createElement("td");
    cell.textContent = String(value);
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

        appendLeaderboardCell(row, rank);
        appendLeaderboardCell(row, entry.player_name ?? "Không rõ");
        appendLeaderboardCell(row, formatCount(entry.highest_stage_cleared));
        appendLeaderboardCell(row, formatCount(stats.total_damage_dealt));
        appendLeaderboardCell(row, formatCount(stats.bosses_defeated));
        appendLeaderboardCell(row, formatCount(stats.total_turns));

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

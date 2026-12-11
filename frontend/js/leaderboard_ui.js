function normalizeCount(value) {
    const number = typeof value === "number" ? value : Number(value);
    if (!Number.isFinite(number) || number < 0) return 0;
    return Math.floor(number);
}

function formatCount(value) {
    return new Intl.NumberFormat("vi-VN").format(normalizeCount(value));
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

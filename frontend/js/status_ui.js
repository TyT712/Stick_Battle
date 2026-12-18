const STATUS_LABELS = {
    burn: "Thiêu đốt",
    defend: "Phòng thủ",
    weaken: "Suy yếu",
    rage: "Cuồng nộ",
};

const STATUS_KINDS = {
    burn: "debuff",
    defend: "buff",
    weaken: "debuff",
    rage: "buff",
};

function toContainer(containerOrId) {
    if (typeof containerOrId === "string") {
        return document.getElementById(containerOrId);
    }
    return containerOrId ?? null;
}

function positiveTurns(value) {
    const turns = Number(value);
    return Number.isFinite(turns) ? Math.max(0, Math.floor(turns)) : 0;
}

function normalizeStatusEffects(fighter) {
    if (!fighter || typeof fighter !== "object") return [];

    const effects = new Map();
    if (Array.isArray(fighter.status_effects)) {
        for (const rawEffect of fighter.status_effects) {
            if (!rawEffect || typeof rawEffect !== "object") continue;
            const id = String(rawEffect.id ?? "").trim().toLowerCase();
            if (!id) continue;

            const remainingTurns = positiveTurns(rawEffect.remaining_turns);
            if (remainingTurns <= 0) continue;

            const kind = rawEffect.kind === "buff" || rawEffect.kind === "debuff"
                ? rawEffect.kind
                : (STATUS_KINDS[id] ?? "debuff");
            const label = String(rawEffect.label ?? "").trim()
                || STATUS_LABELS[id]
                || id;

            effects.set(id, { id, label, kind, remaining_turns: remainingTurns });
        }
    }

    const legacyEffects = [
        ["burn", positiveTurns(fighter.burn_turns), "Thiêu đốt", "debuff"],
        ["defend", fighter.is_defending ? 1 : 0, "Phòng thủ", "buff"],
        ["weaken", positiveTurns(fighter.sloth_slow_turns), "Suy yếu", "debuff"],
        ["rage", positiveTurns(fighter.rage) > 0 ? 1 : 0, "Cuồng nộ", "buff"],
    ];

    for (const [id, remainingTurns, label, kind] of legacyEffects) {
        if (remainingTurns <= 0 || effects.has(id)) continue;
        effects.set(id, { id, label, kind, remaining_turns: remainingTurns });
    }

    return [...effects.values()];
}

export function renderStatusBadges(containerOrId, statusEffects, legacyFighter) {
    const container = toContainer(containerOrId);
    if (!container) return;

    let effects;
    if (Array.isArray(statusEffects)) {
        effects = normalizeStatusEffects({
            ...(legacyFighter && typeof legacyFighter === "object" ? legacyFighter : {}),
            status_effects: statusEffects,
        });
    } else if (statusEffects && typeof statusEffects === "object" && !Array.isArray(statusEffects)) {
        effects = normalizeStatusEffects(statusEffects);
    } else {
        effects = normalizeStatusEffects(legacyFighter);
    }

    container.replaceChildren();
    if (effects.length === 0) {
        container.hidden = true;
        return;
    }

    container.hidden = false;
    for (const effect of effects) {
        const badge = document.createElement("span");
        badge.className = [
            "status-badge",
            `status-badge--${effect.kind}`,
            `status-badge--${effect.id}`,
        ].filter(Boolean).join(" ");
        badge.dataset.statusId = effect.id;
        badge.title = `${effect.label} · còn ${effect.remaining_turns} lượt`;

        const label = document.createElement("span");
        label.className = "status-badge__label";
        label.textContent = effect.label;
        badge.appendChild(label);

        if (effect.remaining_turns > 0) {
            const turns = document.createElement("span");
            turns.className = "status-badge__turns";
            turns.textContent = `${effect.remaining_turns} lượt`;
            badge.appendChild(turns);
        }

        container.appendChild(badge);
    }
}

export function renderBattleStatusEffects(state) {
    if (!state || typeof state !== "object") {
        renderStatusBadges("player-status-badges", []);
        renderStatusBadges("arena-bot-status-badges", []);
        renderStatusBadges("bot-status-badges", []);
        return;
    }

    renderStatusBadges(
        "player-status-badges",
        state.player?.status_effects ?? state.status_effects ?? state.player,
        state.player
    );
    renderStatusBadges(
        "arena-bot-status-badges",
        state.bot?.status_effects ?? state.bot,
        state.bot
    );
    renderStatusBadges(
        "bot-status-badges",
        state.bot?.status_effects ?? state.bot,
        state.bot
    );
}

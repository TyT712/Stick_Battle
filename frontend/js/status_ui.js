const STATUS_LABELS = {
    burn: "Thiêu đốt",
    defend: "Phòng thủ",
    weaken: "Suy yếu",
    rage: "Cuồng nộ",
    shield: "Khiên",
    betrayal_mark: "Ấn Ký",
    envy_mirror: "Phản Chiếu",
};

const STATUS_KINDS = {
    burn: "debuff",
    defend: "buff",
    weaken: "debuff",
    rage: "buff",
    shield: "buff",
    betrayal_mark: "debuff",
    envy_mirror: "buff",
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
            const value = rawEffect.value == null ? null : positiveTurns(rawEffect.value);
            const maxValue = rawEffect.max_value == null
                ? null
                : positiveTurns(rawEffect.max_value);
            if (remainingTurns <= 0 && (value === null || value <= 0)) continue;

            const kind = rawEffect.kind === "buff" || rawEffect.kind === "debuff"
                ? rawEffect.kind
                : (STATUS_KINDS[id] ?? "debuff");
            const label = String(rawEffect.label ?? "").trim()
                || STATUS_LABELS[id]
                || id;

            effects.set(id, {
                id,
                label,
                kind,
                remaining_turns: remainingTurns,
                ...(value !== null ? { value, max_value: maxValue } : {}),
            });
        }
    }

    const legacyEffects = [
        ["burn", positiveTurns(fighter.burn_turns), "Thiêu đốt", "debuff"],
        ["defend", fighter.is_defending ? 1 : 0, "Phòng thủ", "buff"],
        ["weaken", positiveTurns(fighter.sloth_slow_turns), "Suy yếu", "debuff"],
    ];

    for (const [id, remainingTurns, label, kind] of legacyEffects) {
        if (remainingTurns <= 0 || effects.has(id)) continue;
        effects.set(id, { id, label, kind, remaining_turns: remainingTurns });
    }

    const rage = positiveTurns(fighter.rage);
    if (rage > 0) {
        effects.set("rage", {
            id: "rage",
            label: STATUS_LABELS.rage,
            kind: "buff",
            remaining_turns: 0,
            value: rage,
            max_value: positiveTurns(fighter.max_rage) || 100,
        });
    }

    const shield = positiveTurns(fighter.shield);
    if (shield > 0) {
        effects.set("shield", {
            id: "shield",
            label: STATUS_LABELS.shield,
            kind: "buff",
            remaining_turns: 0,
            value: shield,
        });
    }

    for (const [id, remainingTurns, label, kind] of [
        ["betrayal_mark", positiveTurns(fighter.betrayal_mark_turns), STATUS_LABELS.betrayal_mark, "debuff"],
        ["envy_mirror", positiveTurns(fighter.envy_mirror_turns), STATUS_LABELS.envy_mirror, "buff"],
    ]) {
        if (remainingTurns > 0) {
            effects.set(id, { id, label, kind, remaining_turns: remainingTurns });
        }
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
        const indicator = effect.value !== undefined
            ? effect.id === "rage"
                ? `${effect.value}/${effect.max_value || 100}`
                : `${effect.value} HP`
            : `${effect.remaining_turns} lượt`;
        badge.title = `${effect.label} · ${indicator}`;

        const label = document.createElement("span");
        label.className = "status-badge__label";
        label.textContent = effect.label;
        badge.appendChild(label);

        if (effect.value !== undefined || effect.remaining_turns > 0) {
            const turns = document.createElement("span");
            turns.className = "status-badge__value";
            turns.textContent = indicator;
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

const COMBAT_EFFECTS = Object.freeze({
    "attack-lunge-player": 550,
    "attack-lunge-bot": 550,
    "hit-shake": 480,
    "damage-flash": 720,
    "shield-glow": 1050,
    "heal-aura": 1100,
    "arena-shake": 460,
});

const activeEffects = new Map();
const activeSkillEffects = new Map();
const activeFloatingText = new WeakMap();
const motionPreference =
    typeof window !== "undefined" && typeof window.matchMedia === "function"
        ? window.matchMedia("(prefers-reduced-motion: reduce)")
        : null;

function getEffectNames(effects) {
    const names = [...new Set(effects)];
    if (names.length === 0) {
        throw new TypeError("At least one combat effect is required.");
    }

    for (const name of names) {
        if (!Object.hasOwn(COMBAT_EFFECTS, name)) {
            throw new RangeError(`Unsupported combat effect: ${name}`);
        }
    }

    return names;
}

function clearEffect(element, name, token) {
    const elementEffects = activeEffects.get(element);
    const effect = elementEffects?.get(name);
    if (token && effect?.token !== token) return;

    if (effect) {
        clearTimeout(effect.timeout);
        elementEffects.delete(name);
    }
    element.classList.remove(name);

    if (elementEffects?.size === 0) activeEffects.delete(element);
}

function getAnimationDuration(element, effects) {
    const fallbackDuration = Math.max(...effects.map((name) => COMBAT_EFFECTS[name]));

    if (typeof getComputedStyle !== "function") return fallbackDuration;

    const style = getComputedStyle(element);
    const durations = style.animationDuration.split(",").map(parseCssTime);
    const delays = style.animationDelay.split(",").map(parseCssTime);
    const animationCount = Math.max(durations.length, delays.length);
    const computedDuration = Math.max(
        0,
        ...Array.from(
            { length: animationCount },
            (_, index) =>
                durations[index % durations.length] +
                delays[index % delays.length]
        )
    );

    return computedDuration || fallbackDuration;
}

function parseCssTime(value) {
    const time = Number.parseFloat(value);
    if (!Number.isFinite(time)) return 0;
    return value.trim().endsWith("ms") ? time : time * 1000;
}

function clearAllActiveEffects() {
    for (const [element, effects] of activeEffects) {
        for (const name of effects.keys()) clearEffect(element, name);
    }
}

if (motionPreference) {
    const handleMotionPreferenceChange = (event) => {
        if (event.matches) {
            clearAllActiveEffects();
            for (const remove of activeSkillEffects.values()) remove();
        }
    };

    if (typeof motionPreference.addEventListener === "function") {
        motionPreference.addEventListener("change", handleMotionPreferenceChange);
    } else {
        motionPreference.addListener(handleMotionPreferenceChange);
    }
}

/**
 * Apply one or more allow-listed CSS effects and remove their classes when done.
 * The returned cleanup only affects this invocation, not a later replay.
 */
export function playCombatEffect(element, ...effects) {
    if (!element?.classList) {
        throw new TypeError("A DOM element is required to play a combat effect.");
    }

    const names = getEffectNames(effects);
    for (const name of names) clearEffect(element, name);

    if (motionPreference?.matches) return () => {};

    element.classList.remove(...names);
    void element.offsetWidth;
    element.classList.add(...names);

    const token = {};
    let elementEffects = activeEffects.get(element);
    if (!elementEffects) {
        elementEffects = new Map();
        activeEffects.set(element, elementEffects);
    }

    const cleanupDelay = getAnimationDuration(element, names) + 80;
    for (const name of names) {
        const timeout = setTimeout(
            () => clearEffect(element, name, token),
            cleanupDelay
        );
        elementEffects.set(name, { timeout, token });
    }

    return () => names.forEach((name) => clearEffect(element, name, token));
}

/**
 * Clear all managed effects and floating text, or only the specified effects.
 */
export function clearCombatEffects(element, ...effects) {
    if (!element?.classList) {
        throw new TypeError("A DOM element is required to clear combat effects.");
    }

    const names = effects.length > 0 ? getEffectNames(effects) : Object.keys(COMBAT_EFFECTS);
    for (const name of names) clearEffect(element, name);
    if (effects.length === 0) {
        activeSkillEffects.get(element)?.();
        activeFloatingText.get(element)?.forEach((remove) => remove());
    }
}

/**
 * Spawn an on-character floating combat number or status label.
 * The text is created with textContent and removed after its CSS animation.
 */
export function showFloatingText(element, text, variant = "damage", options = {}) {
    if (!element?.appendChild) {
        throw new TypeError("A DOM element is required to show floating text.");
    }
    if (typeof text !== "string" && typeof text !== "number") {
        throw new TypeError("Floating text must be a string or number.");
    }

    const allowedVariants = new Set(["damage", "crit", "heal", "mana"]);
    const kind = allowedVariants.has(variant) ? variant : "damage";
    if (typeof document === "undefined") return () => {};

    const label = document.createElement("span");
    label.className = `floating-text floating-text-${kind}`;
    label.textContent = String(text);
    label.setAttribute("aria-hidden", "true");
    label.style.setProperty("--float-x", `${options.offsetX ?? 0}px`);
    label.style.setProperty("--float-y", `${options.offsetY ?? 0}px`);

    let cleanups = activeFloatingText.get(element);
    if (!cleanups) {
        cleanups = new Set();
        activeFloatingText.set(element, cleanups);
    }
    const remove = () => {
        if (!cleanups.delete(remove)) return;
        clearTimeout(timeout);
        label.removeEventListener("animationend", remove);
        label.remove();
        if (cleanups.size === 0) activeFloatingText.delete(element);
    };
    cleanups.add(remove);

    label.addEventListener("animationend", remove, { once: true });
    const timeout = setTimeout(remove, motionPreference?.matches ? 500 : 1400);
    element.appendChild(label);
    return remove;
}

const SKILL_CAST_POSES = {
    warrior: [
        { translate: "-8px 0", rotate: "-16deg", offset: 0.2 },
        { translate: "36px 0", rotate: "22deg", offset: 0.46 },
        { translate: "20px 0", rotate: "-8deg", offset: 0.68 },
    ],
    archer: [
        { translate: "-7px 0", rotate: "-7deg", offset: 0.34 },
        { translate: "7px 0", rotate: "4deg", offset: 0.48 },
    ],
    mage: [
        { translate: "0 -9px", scale: "1.06", offset: 0.36 },
        { translate: "7px -3px", scale: "1.02", offset: 0.52 },
    ],
    boss: [
        { scale: "1.12", offset: 0.4 },
        { translate: "-13px 0", scale: "1.06", offset: 0.57 },
    ],
};

export async function playSkillEffect(arena, caster, target, kind, duration) {
    if (!arena || !caster || !target || !SKILL_CAST_POSES[kind]) return;
    if (motionPreference?.matches) return;
    activeSkillEffects.get(arena)?.();

    const from = caster.getBoundingClientRect();
    const to = target.getBoundingClientRect();
    const bounds = arena.getBoundingClientRect();
    const x = from.left + from.width / 2 - bounds.left - arena.clientLeft;
    const y = from.top + from.height * 0.48 - bounds.top - arena.clientTop;
    const dx = to.left + to.width / 2 - from.left - from.width / 2;
    const dy = to.top + to.height * 0.48 - from.top - from.height * 0.48;
    const pose = SKILL_CAST_POSES[kind];

    const layer = document.createElement("div");
    layer.className = "skill-fx skill-fx--" + kind;
    layer.setAttribute("aria-hidden", "true");
    layer.style.setProperty("--skill-duration", duration + "ms");
    layer.style.setProperty("--skill-x", x + "px");
    layer.style.setProperty("--skill-y", y + "px");
    layer.style.setProperty("--skill-dx", dx + "px");
    layer.style.setProperty("--skill-dy", dy + "px");

    const [charge, projectile, impact] = ["charge", "projectile", "impact"].map((part) => {
        const element = document.createElement("span");
        element.className = "skill-fx__" + part;
        return element;
    });
    layer.append(charge, projectile, impact);
    arena.append(layer);

    const idle = { translate: "0 0", rotate: "0deg", scale: "1" };
    const cast = caster.querySelector(":scope > svg")?.animate([idle, ...pose, idle], {
        duration,
        easing: "ease-in-out",
    });
    const remove = () => {
        if (activeSkillEffects.get(arena) !== remove) return;
        activeSkillEffects.delete(arena);
        cast?.cancel();
        layer.remove();
    };
    activeSkillEffects.set(arena, remove);

    try {
        await projectile.getAnimations()[0]?.finished;
    } catch {
        remove();
        return;
    }
    if (!layer.isConnected) return;

    layer.classList.add("skill-fx--impact");
    const burst = impact.getAnimations()[0];
    if (burst) void burst.finished.then(remove, remove);
    else remove();
}

const COMBAT_EFFECTS = Object.freeze({
    "attack-lunge-player": 550,
    "attack-lunge-bot": 550,
    "skill-cast-burst": 550,
    "hit-shake": 480,
    "damage-flash": 720,
    "shield-glow": 1050,
    "heal-aura": 1100,
    "arena-shake": 460,
});

const activeEffects = new Map();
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
        if (event.matches) clearAllActiveEffects();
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

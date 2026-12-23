const relicChoiceSection = document.getElementById("relic-choice-section");
const relicChoiceList = document.getElementById("relic-choice-list");
const ownedRelicList = document.getElementById("owned-relic-list");

const rarityLabels = {
    common: "THƯỜNG",
    uncommon: "ÍT GẶP",
    rare: "HIẾM",
    epic: "SỬ THI",
    legendary: "HUYỀN THOẠI",
};

let selectedRelicId = null;
let relicChoicesById = new Map();
let hasBoundChoiceEvents = false;

// BUG-M12: .battle-arena có overflow: hidden nên tooltip ở mép bị cắt.
// Tính vị trí gốc (chưa dịch) của tooltip từ icon và độ rộng tooltip, KHÔNG đo trực tiếp tooltip,
// vì tooltip có transition: transform nên getBoundingClientRect() có thể trả về vị trí đang trượt dở
// (sai ở lần hover thứ 2 trở đi).
const TOOLTIP_EDGE_GAP = 6;

function closeOwnedRelicTooltips() {
    for (const relic of ownedRelicList.querySelectorAll(".owned-relic-item")) {
        relic.classList.remove("is-tooltip-open");
        relic.setAttribute("aria-expanded", "false");
    }
}

function fitOwnedRelicTooltip(event) {
    const item = event.target instanceof Element
        ? event.target.closest(".owned-relic-item")
        : null;
    const tooltip = item?.querySelector(".owned-relic-tooltip");
    if (!tooltip) return;

    const container = item.closest(".battle-arena") ?? document.documentElement;
    const itemRect = item.getBoundingClientRect();
    const bounds = container.getBoundingClientRect();
    const tooltipWidth = tooltip.offsetWidth;

    // Tooltip căn giữa icon (left: 50%, translateX(-50%)) khi chưa dịch
    const centerX = itemRect.left + itemRect.width / 2;
    const unshiftedLeft = centerX - tooltipWidth / 2;
    const unshiftedRight = centerX + tooltipWidth / 2;
    const minLeft = bounds.left + TOOLTIP_EDGE_GAP;
    const maxRight = bounds.right - TOOLTIP_EDGE_GAP;

    let shift = 0;
    if (unshiftedLeft < minLeft) {
        shift = minLeft - unshiftedLeft;
    } else if (unshiftedRight > maxRight) {
        shift = maxRight - unshiftedRight;
    }
    tooltip.style.setProperty("--tooltip-shift", `${Math.round(shift)}px`);
}

if (ownedRelicList) {
    ownedRelicList.addEventListener("mouseover", fitOwnedRelicTooltip);
    ownedRelicList.addEventListener("focusin", fitOwnedRelicTooltip);
    ownedRelicList.addEventListener("click", (event) => {
        const item = event.target instanceof Element
            ? event.target.closest(".owned-relic-item")
            : null;
        if (!item || !ownedRelicList.contains(item)) return;

        const shouldOpen = !item.classList.contains("is-tooltip-open");
        closeOwnedRelicTooltips();
        if (shouldOpen) {
            item.classList.add("is-tooltip-open");
            item.setAttribute("aria-expanded", "true");
            fitOwnedRelicTooltip(event);
        }
    });
    document.addEventListener("click", (event) => {
        const item = event.target instanceof Element
            ? event.target.closest(".owned-relic-item")
            : null;
        if (!item || !ownedRelicList.contains(item)) {
            closeOwnedRelicTooltips();
        }
    });
    document.addEventListener("keydown", (event) => {
        if (event.key === "Escape") closeOwnedRelicTooltips();
    });
}

function createCardElement(relic, index) {
    const card = document.createElement("article");
    card.className = "relic-card";
    card.dataset.relicSlot = String(index + 1);
    card.setAttribute("role", "radio");
    card.setAttribute("aria-checked", "false");
    card.tabIndex = index === 0 ? 0 : -1;

    const icon = document.createElement("span");
    icon.className = "relic-card-icon";
    icon.setAttribute("aria-hidden", "true");
    icon.textContent = typeof relic.icon === "string" && relic.icon
        ? relic.icon
        : "✦";
    card.append(icon);

    const name = document.createElement("span");
    name.className = "relic-card-name";
    name.textContent = relic.name;
    card.append(name);

    const rarity = typeof relic.rarity === "string"
        ? relic.rarity.toLowerCase()
        : "";
    if (typeof rarityLabels[rarity] === "string") {
        card.dataset.rarity = rarity;

        const rarityLabel = document.createElement("span");
        rarityLabel.className = "relic-card-rarity";
        rarityLabel.textContent = rarityLabels[rarity];
        card.append(rarityLabel);
    }

    if (typeof relic.description === "string" && relic.description) {
        const description = document.createElement("span");
        description.className = "relic-card-description";
        description.textContent = relic.description;
        card.append(description);
    }

    card.dataset.relicId = relic.id;
    return card;
}

function updateSelectedCard(relicId) {
    if (!relicChoiceList || !relicChoicesById.has(relicId)) return;

    selectedRelicId = relicId;
    for (const card of relicChoiceList.querySelectorAll(".relic-card")) {
        const isSelected = card.dataset.relicId === selectedRelicId;
        card.setAttribute("aria-checked", String(isSelected));
        card.classList.toggle("selected", isSelected);
        card.classList.toggle("is-selected", isSelected);
        card.tabIndex = isSelected ? 0 : -1;
    }
}

function bindChoiceEvents() {
    if (!relicChoiceList || hasBoundChoiceEvents) return;
    hasBoundChoiceEvents = true;

    relicChoiceList.addEventListener("click", (event) => {
        const card = event.target.closest(".relic-card");
        if (card && relicChoiceList.contains(card)) {
            updateSelectedCard(card.dataset.relicId);
        }
    });

    relicChoiceList.addEventListener("keydown", (event) => {
        const cards = Array.from(relicChoiceList.querySelectorAll(".relic-card"));
        const currentIndex = cards.indexOf(event.target);
        if (currentIndex < 0 || cards.length === 0) return;

        if (event.key === " " || event.key === "Enter") {
            event.preventDefault();
            updateSelectedCard(cards[currentIndex].dataset.relicId);
            return;
        }

        let nextIndex;
        if (event.key === "ArrowRight" || event.key === "ArrowDown") {
            nextIndex = (currentIndex + 1) % cards.length;
        } else if (event.key === "ArrowLeft" || event.key === "ArrowUp") {
            nextIndex = (currentIndex - 1 + cards.length) % cards.length;
        } else if (event.key === "Home") {
            nextIndex = 0;
        } else if (event.key === "End") {
            nextIndex = cards.length - 1;
        } else {
            return;
        }

        event.preventDefault();
        const nextCard = cards[nextIndex];
        nextCard.focus();
        updateSelectedCard(nextCard.dataset.relicId);
    });
}

/**
 * Renders the Boss relic choices. Empty or invalid choices keep the section hidden.
 * @param {Array<{id: string, name: string, description?: string, rarity?: string, icon?: string}>} choices
 */
export function renderRelicChoices(choices) {
    if (!relicChoiceSection || !relicChoiceList) return;

    selectedRelicId = null;
    relicChoicesById = new Map();
    relicChoiceList.replaceChildren();

    if (Array.isArray(choices)) {
        for (const relic of choices) {
            if (
                relic &&
                typeof relic.id === "string" &&
                relic.id &&
                typeof relic.name === "string" &&
                relic.name &&
                !relicChoicesById.has(relic.id)
            ) {
                relicChoicesById.set(relic.id, relic);
            }
        }
    }

    const relics = Array.from(relicChoicesById.values()).slice(0, 3);
    if (relics.length === 0) {
        relicChoiceSection.hidden = true;
        return;
    }

    bindChoiceEvents();
    relics.forEach((relic, index) => {
        relicChoiceList.append(createCardElement(relic, index));
    });
    relicChoiceSection.hidden = false;
}

/**
 * Renders owned relic icons with descriptions available on hover and keyboard focus.
 * @param {Array<{id: string, name: string, description?: string, rarity?: string, icon?: string}>} relics
 */
export function renderOwnedRelics(relics) {
    if (!ownedRelicList) return;

    ownedRelicList.replaceChildren();
    const seenIds = new Set();
    const owned = Array.isArray(relics)
        ? relics.filter((relic) => {
            if (
                !relic ||
                typeof relic.id !== "string" ||
                !relic.id ||
                typeof relic.name !== "string" ||
                !relic.name ||
                seenIds.has(relic.id)
            ) {
                return false;
            }
            seenIds.add(relic.id);
            return true;
        })
        : [];

    for (const [index, relic] of owned.entries()) {
        const icon = document.createElement("button");
        icon.className = "owned-relic-item";
        icon.type = "button";
        icon.setAttribute("aria-expanded", "false");
        icon.setAttribute("aria-label", relic.name);
        icon.dataset.relicId = relic.id;

        const rarity = typeof relic.rarity === "string"
            ? relic.rarity.toLowerCase()
            : "";
        if (rarity) icon.dataset.rarity = rarity;

        icon.textContent = typeof relic.icon === "string" && relic.icon
            ? relic.icon
            : "✦";

        const description = typeof relic.description === "string" && relic.description
            ? relic.description
            : relic.name;
        const tooltip = document.createElement("span");
        tooltip.className = "owned-relic-tooltip";
        tooltip.id = `owned-relic-tooltip-${index}`;
        tooltip.setAttribute("role", "tooltip");
        tooltip.textContent = description;
        icon.setAttribute("aria-describedby", tooltip.id);
        icon.append(tooltip);

        ownedRelicList.append(icon);
    }

    const bar = ownedRelicList.closest(".owned-relic-bar");
    if (bar) bar.hidden = owned.length === 0;
}

export function getSelectedRelicId() {
    return selectedRelicId;
}

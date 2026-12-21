// BUG-C4: SVG chiến đấu riêng cho Người chơi (Warrior/Archer/Mage)
// Không clone SVG từ màn chọn nhân vật nữa, vì màn đó bị ẩn (display: none) khi vào trận
// làm url(#selectCapeGrad) không render được. Mọi ID <defs> ở đây đều có dạng battle-player-*
// để không bao giờ trùng với ID trên màn chọn nhân vật hay của quái.

export const PLAYER_SVG_SIZE = 180;
export const PLAYER_SVG_VIEWBOX = `0 0 ${PLAYER_SVG_SIZE} ${PLAYER_SVG_SIZE}`;

function sanitizeSvgIdPart(value) {
    return String(value ?? "")
        .trim()
        .toLowerCase()
        .replace(/[^a-z0-9_-]+/g, "-")
        .replace(/^-+|-+$/g, "");
}

/**
 * Bộ sinh ID SVG theo phạm vi battle-player-<charType>-<name>.
 */
function createPlayerIdHelper(charType) {
    const scope = `battle-player-${sanitizeSvgIdPart(charType) || "unknown"}`;
    return {
        id(name) {
            return `${scope}-${sanitizeSvgIdPart(name) || "item"}`;
        },
        url(name) {
            return `url(#${this.id(name)})`;
        },
    };
}

function createPlayerSvg({ charType, ariaLabel, defs = "", body = "" }) {
    const defsBlock = defs.trim() ? `\n    <defs>\n${defs.trim()}\n    </defs>` : "";
    return `
<svg width="${PLAYER_SVG_SIZE}" height="${PLAYER_SVG_SIZE}" viewBox="${PLAYER_SVG_VIEWBOX}" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="${ariaLabel}" data-player-class="${charType}">${defsBlock}
${body.trim()}
</svg>
`.trim();
}

function buildWarriorSvg() {
    const ids = createPlayerIdHelper("warrior");
    return createPlayerSvg({
        charType: "warrior",
        ariaLabel: "Kiếm Sĩ",
        defs: `
        <linearGradient id="${ids.id("cape")}" x1="0%" y1="0%" x2="100%" y2="100%">
            <stop offset="0%" stop-color="#00f2fe" />
            <stop offset="50%" stop-color="#0072ff" />
            <stop offset="100%" stop-color="#041b4d" />
        </linearGradient>
        <linearGradient id="${ids.id("sword")}" x1="0%" y1="100%" x2="100%" y2="0%">
            <stop offset="0%" stop-color="#00c6ff" />
            <stop offset="100%" stop-color="#ffffff" />
        </linearGradient>`,
        body: `
    <circle cx="85" cy="45" r="28" fill="none" stroke="rgba(0, 242, 254, 0.25)" stroke-width="2" stroke-dasharray="6 4" />
    <path d="M 80 62 Q 40 75 12 135 Q 35 130 48 145 Q 65 132 78 142 L 85 112 Z" fill="${ids.url("cape")}" stroke="#00f2fe" stroke-width="1.5" />
    <circle cx="85" cy="45" r="18" fill="#091526" stroke="#00f2fe" stroke-width="3.5" />
    <ellipse cx="92" cy="43" rx="4" ry="2.5" fill="#00f2fe" />
    <path d="M 70 61 Q 85 68 100 61 L 96 67 Q 85 73 74 67 Z" fill="#00d2ff" />
    <line x1="85" y1="63" x2="85" y2="115" stroke="#ffffff" stroke-width="4.5" stroke-linecap="round" />
    <path d="M 76 66 L 94 66 L 85 92 Z" fill="#0072ff" stroke="#00f2fe" stroke-width="1.5" />
    <line x1="85" y1="115" x2="60" y2="162" stroke="#ffffff" stroke-width="4.5" stroke-linecap="round" />
    <line x1="85" y1="115" x2="112" y2="162" stroke="#ffffff" stroke-width="4.5" stroke-linecap="round" />
    <line x1="85" y1="76" x2="58" y2="96" stroke="#ffffff" stroke-width="4" stroke-linecap="round" />
    <line x1="85" y1="76" x2="118" y2="64" stroke="#ffffff" stroke-width="4" stroke-linecap="round" />
    <line x1="113" y1="72" x2="122" y2="54" stroke="#f1c40f" stroke-width="5" stroke-linecap="round" />
    <polygon points="118,62 168,14 158,8 113,56" fill="${ids.url("sword")}" stroke="#ffffff" stroke-width="1.5" />`,
    });
}

function buildArcherSvg() {
    return createPlayerSvg({
        charType: "archer",
        ariaLabel: "Cung Thủ",
        body: `
    <circle cx="85" cy="45" r="28" fill="none" stroke="rgba(243, 156, 18, 0.25)" stroke-width="2" stroke-dasharray="6 4" />
    <path d="M 80 64 Q 44 78 24 134 L 78 134 L 85 112 Z" fill="rgba(243, 156, 18, 0.35)" stroke="#f39c12" stroke-width="2" />
    <circle cx="85" cy="45" r="18" fill="#18120a" stroke="#f39c12" stroke-width="3.5" />
    <ellipse cx="92" cy="43" rx="4" ry="2.5" fill="#ffeaa7" />
    <line x1="85" y1="63" x2="85" y2="115" stroke="#ffffff" stroke-width="4.5" stroke-linecap="round" />
    <line x1="85" y1="115" x2="62" y2="162" stroke="#ffffff" stroke-width="4.5" stroke-linecap="round" />
    <line x1="85" y1="115" x2="108" y2="162" stroke="#ffffff" stroke-width="4.5" stroke-linecap="round" />
    <line x1="85" y1="76" x2="112" y2="74" stroke="#ffffff" stroke-width="4" stroke-linecap="round" />
    <path d="M 114 26 Q 148 72 114 118" fill="none" stroke="#f39c12" stroke-width="4.5" stroke-linecap="round" />
    <line x1="88" y1="72" x2="152" y2="72" stroke="#ffeaa7" stroke-width="3" />
    <polygon points="152,72 142,66 142,78" fill="#ff477e" />`,
    });
}

function buildMageSvg() {
    return createPlayerSvg({
        charType: "mage",
        ariaLabel: "Pháp Sư",
        body: `
    <circle cx="85" cy="46" r="28" fill="none" stroke="rgba(255, 71, 126, 0.25)" stroke-width="2" stroke-dasharray="6 4" />
    <path d="M 80 62 Q 40 76 16 138 Q 48 134 78 142 L 85 112 Z" fill="rgba(255, 71, 126, 0.35)" stroke="#ff477e" stroke-width="2" />
    <circle cx="85" cy="46" r="18" fill="#1c0918" stroke="#ff477e" stroke-width="3.5" />
    <ellipse cx="92" cy="44" rx="4" ry="2.5" fill="#ff79a8" />
    <polygon points="62,36 85,8 108,36" fill="#2d134b" stroke="#ff477e" stroke-width="2.5" />
    <line x1="85" y1="64" x2="85" y2="115" stroke="#ffffff" stroke-width="4.5" stroke-linecap="round" />
    <line x1="85" y1="115" x2="64" y2="162" stroke="#ffffff" stroke-width="4.5" stroke-linecap="round" />
    <line x1="85" y1="115" x2="106" y2="162" stroke="#ffffff" stroke-width="4.5" stroke-linecap="round" />
    <line x1="85" y1="76" x2="116" y2="70" stroke="#ffffff" stroke-width="4" stroke-linecap="round" />
    <line x1="116" y1="70" x2="128" y2="42" stroke="#f1c40f" stroke-width="4" stroke-linecap="round" />
    <circle cx="132" cy="34" r="10" fill="#ff477e" stroke="#ffeaa7" stroke-width="2" />`,
    });
}

const PLAYER_AVATAR_BUILDERS = {
    warrior: buildWarriorSvg,
    archer: buildArcherSvg,
    mage: buildMageSvg,
};

/**
 * Trả về chuỗi SVG chiến đấu của người chơi theo class. Class không hợp lệ → dùng Warrior.
 */
export function getPlayerAvatarSvg(charType) {
    const key = String(charType ?? "").trim().toLowerCase();
    const builder = PLAYER_AVATAR_BUILDERS[key] ?? PLAYER_AVATAR_BUILDERS.warrior;
    return builder();
}

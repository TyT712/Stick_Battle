// SB-68 [FE-1]: Khởi tạo helper dựng SVG và 5 biến thể Quái thường nhóm Cận chiến/Phòng thủ
// Kích thước chuẩn 190x180, quay mặt sang trái (đối diện Người chơi)

export const ENEMY_SVG_WIDTH = 190;
export const ENEMY_SVG_HEIGHT = 180;
export const ENEMY_SVG_VIEWBOX = `0 0 ${ENEMY_SVG_WIDTH} ${ENEMY_SVG_HEIGHT}`;

function escapeXmlAttr(value) {
    return String(value ?? "")
        .replace(/&/g, "&amp;")
        .replace(/"/g, "&quot;")
        .replace(/</g, "&lt;")
        .replace(/>/g, "&gt;");
}

function sanitizeSvgIdPart(value) {
    return String(value ?? "")
        .trim()
        .toLowerCase()
        .replace(/[^a-z0-9_-]+/g, "-")
        .replace(/^-+|-+$/g, "");
}

/**
 * Tạo bộ sinh ID SVG đã gắn phạm vi theo biến thể quái và tiền tố tùy chọn (idPrefix),
 * đảm bảo không trùng ID <defs> khi hiển thị cùng lúc ở nhiều vị trí trên trang.
 */
export function createScopedIdHelper(variant, idPrefix = "") {
    const cleanVariant = sanitizeSvgIdPart(variant) || "enemy";
    const cleanPrefix = sanitizeSvgIdPart(idPrefix);
    const scope = cleanPrefix
        ? `${cleanPrefix}-enemy-${cleanVariant}`
        : `enemy-${cleanVariant}`;

    return {
        scope,
        id(name) {
            const cleanName = sanitizeSvgIdPart(name) || "item";
            return `${scope}-${cleanName}`;
        },
        url(name) {
            return `url(#${this.id(name)})`;
        },
    };
}

/**
 * Helper dựng khung <svg> chuẩn 190x180 cho các biến thể Quái thường.
 */
export function createEnemySvg({
    variant = "default",
    ariaLabel = "Quái thường",
    defs = "",
    body = "",
    width = ENEMY_SVG_WIDTH,
    height = ENEMY_SVG_HEIGHT,
    viewBox = ENEMY_SVG_VIEWBOX,
} = {}) {
    const cleanVariant = sanitizeSvgIdPart(variant) || "default";
    const safeLabel = escapeXmlAttr(ariaLabel);
    const defsBlock = defs.trim()
        ? `\n    <defs>\n${defs.trim()}\n    </defs>`
        : "";
    const bodyBlock = body.trim() ? `\n${body.trim()}` : "";

    return `
<svg width="${width}" height="${height}" viewBox="${viewBox}" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="${safeLabel}" data-enemy-variant="${cleanVariant}">${defsBlock}${bodyBlock}
</svg>
`.trim();
}

/**
 * Tạo hình SVG dự phòng (fallback) khi thiếu hoặc chưa có avatar_variant tương ứng.
 */
function buildDefaultEnemyAvatarSvg(idPrefix = "") {
    const ids = createScopedIdHelper("default", idPrefix);

    return createEnemySvg({
        variant: "default",
        ariaLabel: "Quái mặc định",
        defs: `
        <linearGradient id="${ids.id("armor")}" x1="0%" y1="0%" x2="0%" y2="100%">
            <stop offset="0%" stop-color="#2c041c" />
            <stop offset="100%" stop-color="#0d0108" />
        </linearGradient>
        <linearGradient id="${ids.id("wing")}" x1="0%" y1="0%" x2="100%" y2="100%">
            <stop offset="0%" stop-color="#6b0024" />
            <stop offset="100%" stop-color="#1a0008" />
        </linearGradient>
        <linearGradient id="${ids.id("blade")}" x1="0%" y1="0%" x2="100%" y2="100%">
            <stop offset="0%" stop-color="#ff0044" />
            <stop offset="100%" stop-color="#4a0014" />
        </linearGradient>
        `,
        body: `
    <path d="M 75 68 Q 30 15 8 55 Q 25 60 32 76 Q 48 72 55 88 Q 66 80 75 90 Z"
        fill="${ids.url("wing")}" stroke="#ff0055" stroke-width="2" />
    <path d="M 115 68 Q 160 15 182 55 Q 165 60 158 76 Q 142 72 135 88 Q 124 80 115 90 Z"
        fill="${ids.url("wing")}" stroke="#ff0055" stroke-width="2" />
    <polygon points="42,102 10,32 22,26 50,96" fill="${ids.url("blade")}" stroke="#ff4d79" stroke-width="1.5" />
    <line x1="36" y1="100" x2="54" y2="92" stroke="#ffd700" stroke-width="4" stroke-linecap="round" />
    <path d="M 65 66 L 125 66 L 112 122 L 78 122 Z" fill="${ids.url("armor")}" stroke="#ff0055" stroke-width="2.5" />
    <polygon points="65,64 40,54 54,82" fill="#1f0212" stroke="#ff0055" stroke-width="2" />
    <polygon points="125,64 150,54 136,82" fill="#1f0212" stroke="#ff0055" stroke-width="2" />
    <polygon points="95,78 105,92 95,106 85,92" fill="#ff0044" stroke="#ff99b3" stroke-width="1.5" />
    <path d="M 75 34 Q 55 8 42 22 Q 56 24 70 42 Z" fill="#ff0044" />
    <path d="M 115 34 Q 135 8 148 22 Q 134 24 120 42 Z" fill="#ff0044" />
    <polygon points="72,34 95,22 118,34 114,62 95,70 76,62" fill="#14020c" stroke="#ff0055" stroke-width="2.5" />
    <polygon points="78,44 91,49 79,52" fill="#ffcc00" />
    <polygon points="112,44 99,49 111,52" fill="#ffcc00" />
    <path d="M 54 78 L 44 102" stroke="#ff0055" stroke-width="5" stroke-linecap="round" />
    <path d="M 136 78 L 152 108" stroke="#ff0055" stroke-width="5" stroke-linecap="round" />
    <path d="M 82 122 L 68 164 L 58 164" fill="none" stroke="#ff0055" stroke-width="5" stroke-linecap="round" stroke-linejoin="round" />
    <path d="M 108 122 L 122 164 L 132 164" fill="none" stroke="#ff0055" stroke-width="5" stroke-linecap="round" stroke-linejoin="round" />
        `,
    });
}

// 1. Slime Bóng Tối (shadow_slime, #7c3aed - Đỡ đòn): Khối nhầy tím sẫm phát sáng, lõi năng lượng & vũng bóng tối
function buildShadowSlimeSvg(idPrefix = "") {
    const ids = createScopedIdHelper("shadow_slime", idPrefix);

    return createEnemySvg({
        variant: "shadow_slime",
        ariaLabel: "Slime Bóng Tối",
        defs: `
        <radialGradient id="${ids.id("aura")}" cx="50%" cy="62%" r="46%">
            <stop offset="0%" stop-color="#7c3aed" stop-opacity="0.45" />
            <stop offset="65%" stop-color="#4c1d95" stop-opacity="0.16" />
            <stop offset="100%" stop-color="#7c3aed" stop-opacity="0" />
        </radialGradient>
        <radialGradient id="${ids.id("body")}" cx="40%" cy="34%" r="65%">
            <stop offset="0%" stop-color="#a78bfa" />
            <stop offset="38%" stop-color="#7c3aed" />
            <stop offset="78%" stop-color="#3b0764" />
            <stop offset="100%" stop-color="#170328" />
        </radialGradient>
        <radialGradient id="${ids.id("core")}" cx="50%" cy="50%" r="50%">
            <stop offset="0%" stop-color="#f5d0fe" />
            <stop offset="55%" stop-color="#a855f7" />
            <stop offset="100%" stop-color="#581c87" stop-opacity="0.2" />
        </radialGradient>
        <linearGradient id="${ids.id("puddle")}" x1="0%" y1="0%" x2="100%" y2="0%">
            <stop offset="0%" stop-color="#2e1065" />
            <stop offset="50%" stop-color="#5b21b6" />
            <stop offset="100%" stop-color="#1e0a3c" />
        </linearGradient>
        `,
        body: `
    <!-- Hào quang bóng tối & vũng nhầy dưới chân -->
    <circle cx="96" cy="112" r="72" fill="${ids.url("aura")}" />
    <ellipse cx="96" cy="158" rx="68" ry="12" fill="${ids.url("puddle")}" stroke="#7c3aed" stroke-width="1.6" stroke-opacity="0.7" />
    <circle cx="32" cy="160" r="4.5" fill="#5b21b6" stroke="#a78bfa" stroke-width="1" />
    <circle cx="158" cy="156" r="3.5" fill="#4c1d95" stroke="#a78bfa" stroke-width="1" />

    <!-- Vòi bóng tối phụ phía sau lưng -->
    <path d="M 134 118 Q 164 102 172 78 Q 160 118 148 138 Z"
        fill="#3b0764" stroke="#a78bfa" stroke-width="1.6" stroke-linejoin="round" />
    <path d="M 52 126 Q 26 116 18 96 Q 32 126 42 142 Z"
        fill="#3b0764" stroke="#a78bfa" stroke-width="1.5" stroke-linejoin="round" />

    <!-- Khối thân Slime Bóng Tối chồm về bên trái -->
    <path d="M 38 152 C 26 130 34 86 64 66 C 84 52 114 54 134 72 C 156 92 162 128 150 152 C 132 162 56 162 38 152 Z"
        fill="${ids.url("body")}" stroke="#c4b5fd" stroke-width="2.6" stroke-linejoin="round" />

    <!-- Chỏm sừng nhầy trên đỉnh đầu -->
    <path d="M 86 58 Q 98 34 114 48 Q 108 58 106 64 Z"
        fill="#6d28d9" stroke="#ddd6fe" stroke-width="1.6" stroke-linejoin="round" />

    <!-- Lõi năng lượng tím & bọt khí bên trong thân -->
    <circle cx="102" cy="122" r="18" fill="${ids.url("core")}" opacity="0.88" />
    <circle cx="122" cy="96" r="6" fill="#c4b5fd" fill-opacity="0.35" stroke="#ddd6fe" stroke-width="1" />
    <circle cx="132" cy="126" r="4" fill="#c4b5fd" fill-opacity="0.3" />
    <circle cx="72" cy="134" r="5" fill="#a78bfa" fill-opacity="0.28" />

    <!-- Vệt bóng sáng trên vòm thân -->
    <path d="M 58 84 Q 72 68 94 68" fill="none" stroke="#ede9fe" stroke-width="3" stroke-linecap="round" stroke-opacity="0.6" />

    <!-- Đôi mắt sắc phát sáng nhìn sang trái -->
    <polygon points="50,96 70,104 54,110" fill="#fef08a" stroke="#f59e0b" stroke-width="1" />
    <polygon points="78,100 94,104 82,110" fill="#fef08a" stroke="#f59e0b" stroke-width="1" />
    <circle cx="58" cy="104" r="2.2" fill="#3b0764" />
    <circle cx="84" cy="105" r="2" fill="#3b0764" />

    <!-- Miệng cười ma quái hướng trái -->
    <path d="M 48 122 Q 66 132 88 122 Q 68 126 48 122 Z" fill="#1e0536" stroke="#e9d5ff" stroke-width="1.2" />

    <!-- Giọt bóng tối lơ lửng -->
    <circle cx="38" cy="70" r="3" fill="#a78bfa" />
    <circle cx="154" cy="64" r="2.6" fill="#7c3aed" />
    <circle cx="62" cy="46" r="2.2" fill="#ddd6fe" />
        `,
    });
}

// 2. Goblin Đạo Tặc (goblin_rogue, #22c55e - Đột kích): Dáng Stickman khom nhanh nhẹn, tai nhọn, khăn choàng & song dao găm
function buildGoblinRogueSvg(idPrefix = "") {
    const ids = createScopedIdHelper("goblin_rogue", idPrefix);

    return createEnemySvg({
        variant: "goblin_rogue",
        ariaLabel: "Goblin Đạo Tặc",
        defs: `
        <radialGradient id="${ids.id("aura")}" cx="48%" cy="54%" r="48%">
            <stop offset="0%" stop-color="#22c55e" stop-opacity="0.34" />
            <stop offset="65%" stop-color="#14532d" stop-opacity="0.12" />
            <stop offset="100%" stop-color="#22c55e" stop-opacity="0" />
        </radialGradient>
        <linearGradient id="${ids.id("cloak")}" x1="0%" y1="0%" x2="100%" y2="100%">
            <stop offset="0%" stop-color="#166534" />
            <stop offset="100%" stop-color="#052e16" />
        </linearGradient>
        <linearGradient id="${ids.id("dagger")}" x1="100%" y1="100%" x2="0%" y2="0%">
            <stop offset="0%" stop-color="#475569" />
            <stop offset="55%" stop-color="#cbd5e1" />
            <stop offset="100%" stop-color="#86efac" />
        </linearGradient>
        `,
        body: `
    <!-- Hào quang xanh lá & vệt lướt đột kích -->
    <circle cx="96" cy="98" r="72" fill="${ids.url("aura")}" />
    <path d="M 148 56 Q 170 76 154 102" fill="none" stroke="#22c55e" stroke-width="2" stroke-opacity="0.45" stroke-linecap="round" />

    <!-- Khăn choàng đạo tặc rách bay về bên phải -->
    <path d="M 100 72 Q 138 74 166 96 Q 146 98 158 114 Q 130 104 104 108 Z"
        fill="${ids.url("cloak")}" stroke="#22c55e" stroke-width="1.6" stroke-linejoin="round" />

    <!-- Dao găm sau (tay phải giấu phía sau sẵn sàng chém bồi) -->
    <polygon points="134,104 168,84 164,98 136,112"
        fill="${ids.url("dagger")}" stroke="#bbf7d0" stroke-width="1.2" />
    <line x1="129" y1="101" x2="138" y2="113" stroke="#a16207" stroke-width="3.4" stroke-linecap="round" />

    <!-- Thân Stickman khom thấp hướng về bên trái -->
    <line x1="90" y1="74" x2="104" y2="120" stroke="#dcfce7" stroke-width="4.6" stroke-linecap="round" />
    <!-- Áo giáp da đạo tặc & túi chiến lợi phẩm -->
    <polygon points="82,78 106,80 108,112 88,110" fill="#14532d" stroke="#22c55e" stroke-width="2" />
    <line x1="84" y1="84" x2="106" y2="106" stroke="#a16207" stroke-width="3" stroke-linecap="round" />
    <circle cx="110" cy="112" r="6" fill="#92400e" stroke="#facc15" stroke-width="1.2" />

    <!-- Đôi chân khuỵu linh hoạt -->
    <polyline points="104,120 78,142 66,164" fill="none" stroke="#dcfce7" stroke-width="4.4" stroke-linecap="round" stroke-linejoin="round" />
    <polyline points="104,120 124,142 138,164" fill="none" stroke="#dcfce7" stroke-width="4.4" stroke-linecap="round" stroke-linejoin="round" />
    <line x1="66" y1="164" x2="56" y2="164" stroke="#22c55e" stroke-width="4" stroke-linecap="round" />
    <line x1="138" y1="164" x2="128" y2="164" stroke="#22c55e" stroke-width="4" stroke-linecap="round" />

    <!-- Hai tay cầm song dao găm -->
    <polyline points="92,84 118,96 133,106" fill="none" stroke="#dcfce7" stroke-width="3.8" stroke-linecap="round" stroke-linejoin="round" />
    <polyline points="90,82 64,96 46,92" fill="none" stroke="#dcfce7" stroke-width="4" stroke-linecap="round" stroke-linejoin="round" />

    <!-- Dao găm trước răng cưa đâm tới bên trái -->
    <polygon points="46,92 14,76 24,90 18,96 46,100"
        fill="${ids.url("dagger")}" stroke="#dcfce7" stroke-width="1.3" stroke-linejoin="round" />
    <line x1="44" y1="85" x2="49" y2="102" stroke="#ca8a04" stroke-width="3.8" stroke-linecap="round" />

    <!-- Đôi tai Goblin nhọn kéo dài ra sau & đầu Stickman -->
    <polygon points="102,48 134,36 112,60" fill="#15803d" stroke="#4ade80" stroke-width="1.6" stroke-linejoin="round" />
    <polygon points="94,42 118,26 106,50" fill="#166534" stroke="#22c55e" stroke-width="1.4" stroke-linejoin="round" />
    <circle cx="88" cy="56" r="16" fill="#0d331a" stroke="#22c55e" stroke-width="3" />
    <!-- Khăn bịt mặt & mắt xanh vàng gian xảo -->
    <path d="M 73 59 Q 88 66 103 58 L 100 68 Q 88 73 76 68 Z" fill="#052e16" stroke="#16a34a" stroke-width="1.2" />
    <polygon points="75,51 86,55 77,58" fill="#bef264" />
    <line x1="74" y1="49" x2="87" y2="54" stroke="#22c55e" stroke-width="1.5" />

    <!-- Tia độc/chớp tốc độ -->
    <circle cx="24" cy="68" r="2.4" fill="#4ade80" />
    <circle cx="32" cy="112" r="2" fill="#22c55e" />
        `,
    });
}

// 3. Bộ Xương Kiếm Sĩ (skeleton_swordsman, #cbd5e1 - Cân bằng): Stickman bộ xương, đầu lâu, lồng ngực xương & kiếm cong thép
function buildSkeletonSwordsmanSvg(idPrefix = "") {
    const ids = createScopedIdHelper("skeleton_swordsman", idPrefix);

    return createEnemySvg({
        variant: "skeleton_swordsman",
        ariaLabel: "Bộ Xương Kiếm Sĩ",
        defs: `
        <radialGradient id="${ids.id("aura")}" cx="50%" cy="50%" r="48%">
            <stop offset="0%" stop-color="#cbd5e1" stop-opacity="0.3" />
            <stop offset="65%" stop-color="#475569" stop-opacity="0.12" />
            <stop offset="100%" stop-color="#cbd5e1" stop-opacity="0" />
        </radialGradient>
        <linearGradient id="${ids.id("cape")}" x1="0%" y1="0%" x2="100%" y2="100%">
            <stop offset="0%" stop-color="#334155" />
            <stop offset="100%" stop-color="#0f172a" />
        </linearGradient>
        <linearGradient id="${ids.id("blade")}" x1="100%" y1="100%" x2="0%" y2="0%">
            <stop offset="0%" stop-color="#64748b" />
            <stop offset="55%" stop-color="#cbd5e1" />
            <stop offset="100%" stop-color="#f8fafc" />
        </linearGradient>
        `,
        body: `
    <!-- Hào quang lạnh xám bạc -->
    <circle cx="98" cy="90" r="74" fill="${ids.url("aura")}" />

    <!-- Áo choàng rách tả tơi sau lưng -->
    <path d="M 104 68 Q 144 82 162 144 Q 142 134 132 150 Q 118 136 106 144 L 100 108 Z"
        fill="${ids.url("cape")}" stroke="#94a3b8" stroke-width="1.5" stroke-linejoin="round" />

    <!-- Cột sống & khung xương sườn -->
    <line x1="98" y1="68" x2="98" y2="118" stroke="#e2e8f0" stroke-width="4.4" stroke-linecap="round" />
    <path d="M 86 78 Q 98 83 110 78 M 87 88 Q 98 93 109 88 M 89 98 Q 98 103 107 98"
        fill="none" stroke="#cbd5e1" stroke-width="3" stroke-linecap="round" />
    <!-- Đai xương chậu & giáp vai xương -->
    <polygon points="88,114 108,114 104,124 92,124" fill="#1e293b" stroke="#cbd5e1" stroke-width="2" />
    <path d="M 80 72 Q 90 62 100 72" fill="#334155" stroke="#e2e8f0" stroke-width="1.8" />
    <path d="M 98 72 Q 110 62 120 72" fill="#334155" stroke="#e2e8f0" stroke-width="1.8" />

    <!-- Đôi chân xương khớp rõ nét -->
    <polyline points="94,122 80,144 72,164" fill="none" stroke="#e2e8f0" stroke-width="4.2" stroke-linecap="round" stroke-linejoin="round" />
    <polyline points="102,122 118,144 128,164" fill="none" stroke="#e2e8f0" stroke-width="4.2" stroke-linecap="round" stroke-linejoin="round" />
    <circle cx="80" cy="144" r="3" fill="#f8fafc" stroke="#475569" stroke-width="1" />
    <circle cx="118" cy="144" r="3" fill="#f8fafc" stroke="#475569" stroke-width="1" />
    <line x1="72" y1="164" x2="62" y2="164" stroke="#cbd5e1" stroke-width="4" stroke-linecap="round" />
    <line x1="128" y1="164" x2="119" y2="164" stroke="#cbd5e1" stroke-width="4" stroke-linecap="round" />

    <!-- Tay sau giữ khiên tròn nhỏ bằng gỗ bọc thép -->
    <polyline points="104,78 124,94 118,110" fill="none" stroke="#e2e8f0" stroke-width="3.8" stroke-linecap="round" stroke-linejoin="round" />
    <ellipse cx="122" cy="112" rx="11" ry="15" fill="#1e293b" stroke="#cbd5e1" stroke-width="2.2" />
    <circle cx="122" cy="112" r="3.5" fill="#94a3b8" />

    <!-- Tay trước vung trường kiếm cong về bên trái -->
    <polyline points="92,78 68,88 54,84" fill="none" stroke="#e2e8f0" stroke-width="4" stroke-linecap="round" stroke-linejoin="round" />
    <path d="M 54 84 Q 30 56 14 26 Q 32 38 46 58 Q 54 70 60 80 Z"
        fill="${ids.url("blade")}" stroke="#f8fafc" stroke-width="1.4" stroke-linejoin="round" />
    <line x1="46" y1="90" x2="63" y2="76" stroke="#94a3b8" stroke-width="4.5" stroke-linecap="round" />
    <circle cx="58" cy="88" r="2.6" fill="#38bdf8" />

    <!-- Đầu lâu quay sang trái -->
    <path d="M 80 46 C 80 30 116 30 116 48 C 116 58 110 64 104 66 L 102 72 L 86 72 L 84 64 C 81 60 80 54 80 46 Z"
        fill="#e2e8f0" stroke="#64748b" stroke-width="2.2" stroke-linejoin="round" />
    <!-- Hốc mắt phát sáng xanh băng & răng hàm -->
    <ellipse cx="89" cy="49" rx="5.5" ry="4.5" fill="#0f172a" />
    <circle cx="88" cy="49" r="2.4" fill="#38bdf8" />
    <polygon points="82,58 86,56 85,61" fill="#0f172a" />
    <line x1="88" y1="66" x2="88" y2="72" stroke="#334155" stroke-width="1.4" />
    <line x1="93" y1="66" x2="93" y2="72" stroke="#334155" stroke-width="1.4" />
    <line x1="98" y1="66" x2="98" y2="72" stroke="#334155" stroke-width="1.4" />
    <!-- Vết nứt nhỏ trên sọ -->
    <polyline points="104,35 101,41 105,44" fill="none" stroke="#475569" stroke-width="1.3" stroke-linecap="round" />
        `,
    });
}

// 4. Kỵ Sĩ Giáp Sắt (iron_knight, #64748b - Phòng thủ): Stickman hiệp sĩ giáp thép, mũ trụ có mào, đại khiên sắt chắn phía trước
function buildIronKnightSvg(idPrefix = "") {
    const ids = createScopedIdHelper("iron_knight", idPrefix);

    return createEnemySvg({
        variant: "iron_knight",
        ariaLabel: "Kỵ Sĩ Giáp Sắt",
        defs: `
        <radialGradient id="${ids.id("aura")}" cx="50%" cy="52%" r="48%">
            <stop offset="0%" stop-color="#64748b" stop-opacity="0.38" />
            <stop offset="65%" stop-color="#334155" stop-opacity="0.14" />
            <stop offset="100%" stop-color="#64748b" stop-opacity="0" />
        </radialGradient>
        <linearGradient id="${ids.id("steel")}" x1="0%" y1="0%" x2="100%" y2="100%">
            <stop offset="0%" stop-color="#cbd5e1" />
            <stop offset="45%" stop-color="#64748b" />
            <stop offset="100%" stop-color="#1e293b" />
        </linearGradient>
        <linearGradient id="${ids.id("shield")}" x1="0%" y1="0%" x2="100%" y2="100%">
            <stop offset="0%" stop-color="#94a3b8" />
            <stop offset="50%" stop-color="#475569" />
            <stop offset="100%" stop-color="#0f172a" />
        </linearGradient>
        <linearGradient id="${ids.id("plume")}" x1="0%" y1="0%" x2="100%" y2="100%">
            <stop offset="0%" stop-color="#94a3b8" />
            <stop offset="100%" stop-color="#334155" />
        </linearGradient>
        `,
        body: `
    <!-- Hào quang thép kiên cố -->
    <circle cx="96" cy="92" r="76" fill="${ids.url("aura")}" />

    <!-- Chùy gai / kiếm nặng cầm tay sau vác lên vai -->
    <line x1="126" y1="88" x2="162" y2="34" stroke="#94a3b8" stroke-width="5" stroke-linecap="round" />
    <polygon points="154,28 172,22 170,40 156,42" fill="${ids.url("steel")}" stroke="#e2e8f0" stroke-width="1.5" />
    <line x1="120" y1="84" x2="132" y2="94" stroke="#cbd5e1" stroke-width="4" stroke-linecap="round" />

    <!-- Thân Stickman & Bộ giáp tấm sắt dày -->
    <line x1="102" y1="68" x2="102" y2="120" stroke="#e2e8f0" stroke-width="5.2" stroke-linecap="round" />
    <polygon points="84,70 120,70 114,116 90,116" fill="${ids.url("steel")}" stroke="#cbd5e1" stroke-width="2.2" />
    <line x1="102" y1="72" x2="102" y2="114" stroke="#1e293b" stroke-width="2" />
    <!-- Giáp vai lớn 2 bên -->
    <path d="M 74 74 Q 84 58 96 72 L 90 86 L 74 82 Z" fill="${ids.url("steel")}" stroke="#e2e8f0" stroke-width="1.8" />
    <path d="M 108 72 Q 120 58 130 74 L 128 84 L 114 86 Z" fill="${ids.url("steel")}" stroke="#e2e8f0" stroke-width="1.8" />

    <!-- Đôi chân bọc giáp sắt trụ vững -->
    <line x1="96" y1="118" x2="82" y2="164" stroke="#cbd5e1" stroke-width="5.2" stroke-linecap="round" />
    <line x1="108" y1="118" x2="124" y2="164" stroke="#cbd5e1" stroke-width="5.2" stroke-linecap="round" />
    <path d="M 72 164 L 88 164 L 84 156 L 74 158 Z" fill="#475569" stroke="#e2e8f0" stroke-width="1.4" />
    <path d="M 118 164 L 134 164 L 130 156 L 120 158 Z" fill="#475569" stroke="#e2e8f0" stroke-width="1.4" />

    <!-- Tay sau nắm vũ khí & tay trước giữ đại khiên -->
    <polyline points="116,80 130,96 126,88" fill="none" stroke="#cbd5e1" stroke-width="4.4" stroke-linecap="round" stroke-linejoin="round" />
    <line x1="86" y1="80" x2="62" y2="96" stroke="#cbd5e1" stroke-width="4.6" stroke-linecap="round" />

    <!-- Đại khiên sắt (Tower Shield) chắn kiên cố bên trái -->
    <path d="M 28 66 L 68 62 L 66 132 L 48 152 L 30 134 Z"
        fill="${ids.url("shield")}" stroke="#e2e8f0" stroke-width="2.6" stroke-linejoin="round" />
    <path d="M 36 74 L 60 72 L 58 126 L 48 140 L 38 128 Z"
        fill="none" stroke="#94a3b8" stroke-width="1.5" />
    <!-- Thập tự thép gia cường mặt khiên -->
    <line x1="48" y1="74" x2="48" y2="136" stroke="#cbd5e1" stroke-width="3" />
    <line x1="36" y1="98" x2="60" y2="96" stroke="#cbd5e1" stroke-width="3" />
    <circle cx="48" cy="97" r="4" fill="#e2e8f0" stroke="#334155" stroke-width="1.2" />

    <!-- Mũ trụ sắt có mào thép & khe mắt phát sáng quay trái -->
    <path d="M 102 28 Q 124 14 140 34 Q 122 34 114 42 Z"
        fill="${ids.url("plume")}" stroke="#cbd5e1" stroke-width="1.4" />
    <path d="M 84 42 C 84 26 120 26 120 44 L 118 64 L 100 68 L 84 62 Z"
        fill="${ids.url("steel")}" stroke="#e2e8f0" stroke-width="2.4" stroke-linejoin="round" />
    <!-- Khe kính mũ trụ hướng trái -->
    <rect x="85" y="45" width="18" height="5" rx="2" fill="#0f172a" stroke="#94a3b8" stroke-width="1" />
    <rect x="88" y="46.5" width="8" height="2" rx="1" fill="#38bdf8" />
    <line x1="92" y1="54" x2="92" y2="62" stroke="#1e293b" stroke-width="1.6" />
    <line x1="97" y1="54" x2="97" y2="63" stroke="#1e293b" stroke-width="1.6" />
        `,
    });
}

// 5. Golem Đá Cổ (ancient_golem, #b45309 - Giáp nặng): Sinh vật khối đá khổng lồ, vết nứt cổ ngữ hổ phách & nắm đấm đá nặng
function buildAncientGolemSvg(idPrefix = "") {
    const ids = createScopedIdHelper("ancient_golem", idPrefix);

    return createEnemySvg({
        variant: "ancient_golem",
        ariaLabel: "Golem Đá Cổ",
        defs: `
        <radialGradient id="${ids.id("aura")}" cx="50%" cy="54%" r="50%">
            <stop offset="0%" stop-color="#b45309" stop-opacity="0.42" />
            <stop offset="65%" stop-color="#78350f" stop-opacity="0.16" />
            <stop offset="100%" stop-color="#b45309" stop-opacity="0" />
        </radialGradient>
        <linearGradient id="${ids.id("rock")}" x1="0%" y1="0%" x2="100%" y2="100%">
            <stop offset="0%" stop-color="#78716c" />
            <stop offset="48%" stop-color="#44403c" />
            <stop offset="100%" stop-color="#1c1917" />
        </linearGradient>
        <linearGradient id="${ids.id("rockDark")}" x1="0%" y1="0%" x2="0%" y2="100%">
            <stop offset="0%" stop-color="#57534e" />
            <stop offset="100%" stop-color="#1c1917" />
        </linearGradient>
        <radialGradient id="${ids.id("runeCore")}" cx="50%" cy="50%" r="50%">
            <stop offset="0%" stop-color="#fef08a" />
            <stop offset="50%" stop-color="#f59e0b" />
            <stop offset="100%" stop-color="#b45309" />
        </radialGradient>
        `,
        body: `
    <!-- Hào quang đất đá hổ phách & mặt đất nứt -->
    <circle cx="96" cy="96" r="78" fill="${ids.url("aura")}" />
    <ellipse cx="96" cy="164" rx="64" ry="8" fill="#1c1917" fill-opacity="0.72" />

    <!-- Cánh tay đá phía sau (tay phải to nặng) -->
    <polygon points="128,62 158,70 166,110 144,122 126,96"
        fill="${ids.url("rockDark")}" stroke="#b45309" stroke-width="2" stroke-linejoin="round" />
    <polygon points="140,114 170,114 166,144 138,142"
        fill="${ids.url("rock")}" stroke="#d97706" stroke-width="2" stroke-linejoin="round" />

    <!-- Đôi chân trụ đá vững chãi -->
    <polygon points="68,120 92,122 86,164 60,164"
        fill="${ids.url("rockDark")}" stroke="#a8a29e" stroke-width="2" stroke-linejoin="round" />
    <polygon points="104,122 128,120 136,164 110,164"
        fill="${ids.url("rockDark")}" stroke="#a8a29e" stroke-width="2" stroke-linejoin="round" />

    <!-- Khối thân Golem Đá Cổ đồ sộ -->
    <polygon points="58,52 134,50 142,88 124,124 72,124 52,88"
        fill="${ids.url("rock")}" stroke="#d97706" stroke-width="2.6" stroke-linejoin="round" />
    <!-- Bờ vai đá tảng nhô cao -->
    <polygon points="44,58 74,40 82,66 54,78"
        fill="${ids.url("rock")}" stroke="#f59e0b" stroke-width="2" stroke-linejoin="round" />
    <polygon points="116,42 148,54 140,78 112,68"
        fill="${ids.url("rock")}" stroke="#b45309" stroke-width="2" stroke-linejoin="round" />

    <!-- Lõi cổ ngữ hổ phách & vết nứt phát sáng trên ngực -->
    <polygon points="94,70 108,86 94,104 80,86"
        fill="${ids.url("runeCore")}" stroke="#fef3c7" stroke-width="1.6" />
    <polyline points="80,86 64,82 58,94" fill="none" stroke="#f59e0b" stroke-width="2" stroke-linecap="round" />
    <polyline points="108,86 124,78 132,88" fill="none" stroke="#f59e0b" stroke-width="2" stroke-linecap="round" />
    <polyline points="94,104 92,118" fill="none" stroke="#d97706" stroke-width="2" stroke-linecap="round" />

    <!-- Đầu đá chìm giữa hai vai, quay sang trái -->
    <polygon points="74,26 112,24 118,52 94,58 70,50"
        fill="${ids.url("rock")}" stroke="#f59e0b" stroke-width="2.2" stroke-linejoin="round" />
    <!-- Ấn cổ ngữ trên trán & mắt đá phát sáng hổ phách -->
    <line x1="92" y1="29" x2="92" y2="37" stroke="#fbbf24" stroke-width="2.2" stroke-linecap="round" />
    <polygon points="75,40 89,43 77,47" fill="#fef08a" stroke="#f59e0b" stroke-width="0.9" />
    <polygon points="95,42 104,44 96,47" fill="#fbbf24" />

    <!-- Cánh tay trước khổng lồ giơ nắm đấm đá hướng về bên trái -->
    <polygon points="56,74 30,86 24,116 52,114 66,92"
        fill="${ids.url("rock")}" stroke="#d97706" stroke-width="2.2" stroke-linejoin="round" />
    <polygon points="16,106 50,104 52,140 20,142 12,124"
        fill="${ids.url("rock")}" stroke="#fbbf24" stroke-width="2.4" stroke-linejoin="round" />
    <polyline points="22,120 38,118 44,132" fill="none" stroke="#f59e0b" stroke-width="2" stroke-linecap="round" />

    <!-- Mảnh đá cổ lơ lửng quanh thân -->
    <polygon points="24,54 34,48 36,60 26,62" fill="#57534e" stroke="#f59e0b" stroke-width="1.3" />
    <polygon points="154,36 164,32 166,44 156,46" fill="#57534e" stroke="#d97706" stroke-width="1.3" />
    <circle cx="40" cy="34" r="2.4" fill="#fbbf24" />
        `,
    });
}

export const DEFAULT_NORMAL_ENEMY_AVATAR_SVG = buildDefaultEnemyAvatarSvg();

export const ENEMY_AVATAR_BUILDERS = {
    shadow_slime: buildShadowSlimeSvg,
    goblin_rogue: buildGoblinRogueSvg,
    skeleton_swordsman: buildSkeletonSwordsmanSvg,
    iron_knight: buildIronKnightSvg,
    ancient_golem: buildAncientGolemSvg,
};

export const ENEMY_AVATARS = Object.freeze(
    Object.fromEntries(
        Object.entries(ENEMY_AVATAR_BUILDERS).map(([variant, buildSvg]) => [
            variant,
            buildSvg(),
        ])
    )
);

function resolveEnemyVariantKey(botOrVariant) {
    if (!botOrVariant) {
        return "";
    }
    if (typeof botOrVariant === "string") {
        return botOrVariant.trim().toLowerCase();
    }
    return String(botOrVariant.avatar_variant || botOrVariant.enemy_id || "")
        .trim()
        .toLowerCase();
}

/**
 * Lấy chuỗi SVG tạo hình cho Quái thường từ object `bot` hoặc mã `avatar_variant`.
 * Hỗ trợ `options.idPrefix` để tránh trùng ID SVG khi hiển thị đồng thời nhiều nơi.
 * Tự động fallback về SVG mặc định nếu thiếu hoặc chưa có biến thể tương ứng.
 */
export function getNormalEnemyAvatarSvg(botOrVariant, options = {}) {
    const idPrefix = typeof options?.idPrefix === "string" ? options.idPrefix : "";
    const variantKey = resolveEnemyVariantKey(botOrVariant);
    const builder = ENEMY_AVATAR_BUILDERS[variantKey];

    if (!builder) {
        return idPrefix
            ? buildDefaultEnemyAvatarSvg(idPrefix)
            : DEFAULT_NORMAL_ENEMY_AVATAR_SVG;
    }

    return idPrefix ? builder(idPrefix) : ENEMY_AVATARS[variantKey];
}

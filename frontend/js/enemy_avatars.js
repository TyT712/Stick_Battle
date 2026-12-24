// SB-68 [FE-1][FE-2]: Helper dựng SVG và đủ 10 biến thể Quái thường (Cận chiến/Phòng thủ & Tốc độ/Phép/Hiệu ứng)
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
        viewBox: "0 2.25 190 180",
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
        viewBox: "0 6.55 190 180",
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
        viewBox: "0 1.95 190 180",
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
        viewBox: "0 1.85 190 180",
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
        viewBox: "0 2.35 190 180",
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
        viewBox: "0 0.75 190 180",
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

// 6. Ma Sói Hoang (feral_werewolf, #dc2626 - Cuồng công): Stickman người sói khom lao tới, bờm lông, đuôi xù & vuốt chém đỏ rực
function buildFeralWerewolfSvg(idPrefix = "") {
    const ids = createScopedIdHelper("feral_werewolf", idPrefix);

    return createEnemySvg({
        variant: "feral_werewolf",
        viewBox: "0 2.15 190 180",
        ariaLabel: "Ma Sói Hoang",
        defs: `
        <radialGradient id="${ids.id("aura")}" cx="48%" cy="54%" r="48%">
            <stop offset="0%" stop-color="#dc2626" stop-opacity="0.4" />
            <stop offset="65%" stop-color="#7f1d1d" stop-opacity="0.14" />
            <stop offset="100%" stop-color="#dc2626" stop-opacity="0" />
        </radialGradient>
        <linearGradient id="${ids.id("fur")}" x1="0%" y1="0%" x2="100%" y2="100%">
            <stop offset="0%" stop-color="#451a1a" />
            <stop offset="55%" stop-color="#271214" />
            <stop offset="100%" stop-color="#110708" />
        </linearGradient>
        <linearGradient id="${ids.id("claw")}" x1="100%" y1="0%" x2="0%" y2="100%">
            <stop offset="0%" stop-color="#fca5a5" />
            <stop offset="50%" stop-color="#dc2626" />
            <stop offset="100%" stop-color="#7f1d1d" />
        </linearGradient>
        `,
        body: `
    <!-- Hào quang cuồng công & vệt cào đỏ rực phía trước -->
    <circle cx="96" cy="96" r="76" fill="${ids.url("aura")}" />
    <path d="M 38 42 Q 16 74 28 112" fill="none" stroke="#ef4444" stroke-width="2.4" stroke-opacity="0.7" stroke-linecap="round" />
    <path d="M 28 54 Q 10 82 22 118" fill="none" stroke="#fca5a5" stroke-width="1.8" stroke-opacity="0.65" stroke-linecap="round" />

    <!-- Đuôi sói xù dựng đứng phía sau -->
    <path d="M 114 114 Q 154 110 172 78 Q 158 100 162 118 Q 140 128 116 124 Z"
        fill="${ids.url("fur")}" stroke="#dc2626" stroke-width="1.8" stroke-linejoin="round" />

    <!-- Bờm lông xù dọc sống lưng -->
    <path d="M 96 66 L 116 58 L 112 74 L 130 76 L 116 90 L 126 104 L 106 110 Z"
        fill="${ids.url("fur")}" stroke="#ef4444" stroke-width="1.6" stroke-linejoin="round" />

    <!-- Thân Stickman chồm mạnh về bên trái -->
    <line x1="88" y1="74" x2="108" y2="118" stroke="#fecaca" stroke-width="5.2" stroke-linecap="round" />
    <polygon points="80,76 106,80 112,112 88,110" fill="${ids.url("fur")}" stroke="#dc2626" stroke-width="2" />

    <!-- Đôi chân sói gập khớp bật nhảy -->
    <polyline points="108,118 82,138 72,164" fill="none" stroke="#fecaca" stroke-width="4.8" stroke-linecap="round" stroke-linejoin="round" />
    <polyline points="108,118 130,136 144,164" fill="none" stroke="#fecaca" stroke-width="4.8" stroke-linecap="round" stroke-linejoin="round" />
    <line x1="72" y1="164" x2="60" y2="164" stroke="#dc2626" stroke-width="4.2" stroke-linecap="round" />
    <line x1="144" y1="164" x2="134" y2="164" stroke="#dc2626" stroke-width="4.2" stroke-linecap="round" />

    <!-- Tay sau vung vuốt giữ đà -->
    <polyline points="96,84 126,96 140,86" fill="none" stroke="#fecaca" stroke-width="4.2" stroke-linecap="round" stroke-linejoin="round" />
    <path d="M 140 86 L 154 76 M 140 86 L 156 88 M 140 86 L 150 98"
        stroke="${ids.url("claw")}" stroke-width="2.4" stroke-linecap="round" />

    <!-- Tay trước vồ mạnh sang trái với bộ vuốt sắc -->
    <polyline points="88,80 62,92 44,82" fill="none" stroke="#fecaca" stroke-width="4.6" stroke-linecap="round" stroke-linejoin="round" />
    <path d="M 44 82 L 18 68 M 44 82 L 14 82 M 44 82 L 22 98"
        stroke="${ids.url("claw")}" stroke-width="3" stroke-linecap="round" />

    <!-- Đầu Ma Sói quay trái: tai nhọn, mõm dài, răng nanh & mắt đỏ rực -->
    <polygon points="88,42 98,18 106,42" fill="${ids.url("fur")}" stroke="#dc2626" stroke-width="1.8" stroke-linejoin="round" />
    <polygon points="78,44 82,22 92,42" fill="${ids.url("fur")}" stroke="#ef4444" stroke-width="1.6" stroke-linejoin="round" />
    <path d="M 104 54 C 104 38 78 36 72 48 L 54 56 L 60 66 L 76 66 L 70 72 L 96 72 C 104 68 104 62 104 54 Z"
        fill="${ids.url("fur")}" stroke="#dc2626" stroke-width="2.4" stroke-linejoin="round" />
    <!-- Răng nanh trắng & mắt đỏ cuồng nộ -->
    <polygon points="62,64 66,70 69,64" fill="#f8fafc" />
    <polygon points="70,64 74,69 77,64" fill="#f8fafc" />
    <polygon points="74,48 86,52 76,56" fill="#fef08a" stroke="#ef4444" stroke-width="1" />
    <circle cx="78" cy="52" r="1.8" fill="#dc2626" />

    <!-- Tia lửa cuồng chiến -->
    <circle cx="24" cy="46" r="2.5" fill="#ef4444" />
    <circle cx="34" cy="116" r="2.2" fill="#fca5a5" />
        `,
    });
}

// 7. Pháp Sư Hắc Ám (dark_mage, #a855f7 - Pháp sư): Stickman áo choàng mũ trùm, trượng cầu năng lượng tím & vòng cổ ngữ
function buildDarkMageSvg(idPrefix = "") {
    const ids = createScopedIdHelper("dark_mage", idPrefix);

    return createEnemySvg({
        variant: "dark_mage",
        viewBox: "0 2.35 190 180",
        ariaLabel: "Pháp Sư Hắc Ám",
        defs: `
        <radialGradient id="${ids.id("aura")}" cx="48%" cy="50%" r="50%">
            <stop offset="0%" stop-color="#a855f7" stop-opacity="0.4" />
            <stop offset="65%" stop-color="#581c87" stop-opacity="0.14" />
            <stop offset="100%" stop-color="#a855f7" stop-opacity="0" />
        </radialGradient>
        <linearGradient id="${ids.id("robe")}" x1="0%" y1="0%" x2="100%" y2="100%">
            <stop offset="0%" stop-color="#4c1d95" />
            <stop offset="55%" stop-color="#2e1065" />
            <stop offset="100%" stop-color="#0f0524" />
        </linearGradient>
        <radialGradient id="${ids.id("orb")}" cx="40%" cy="38%" r="60%">
            <stop offset="0%" stop-color="#f5d0fe" />
            <stop offset="45%" stop-color="#a855f7" />
            <stop offset="100%" stop-color="#581c87" />
        </radialGradient>
        <linearGradient id="${ids.id("staff")}" x1="0%" y1="0%" x2="0%" y2="100%">
            <stop offset="0%" stop-color="#c084fc" />
            <stop offset="50%" stop-color="#4c1d95" />
            <stop offset="100%" stop-color="#1e1b4b" />
        </linearGradient>
        `,
        body: `
    <!-- Hào quang phép thuật hắc ám & vòng ấn pháp sư -->
    <circle cx="96" cy="92" r="76" fill="${ids.url("aura")}" />
    <circle cx="48" cy="46" r="24" fill="none" stroke="#c084fc" stroke-width="1.3" stroke-dasharray="5 4" stroke-opacity="0.7" />

    <!-- Tà áo choàng bay rộng về phía sau -->
    <path d="M 102 68 Q 146 84 166 154 Q 134 146 116 158 Q 98 148 80 156 L 86 112 Z"
        fill="${ids.url("robe")}" stroke="#a855f7" stroke-width="2" stroke-linejoin="round" />

    <!-- Thân Stickman & Đai cổ ngữ tím -->
    <line x1="104" y1="68" x2="104" y2="120" stroke="#f3e8ff" stroke-width="4.4" stroke-linecap="round" />
    <path d="M 92 70 L 116 70 L 122 132 L 86 132 Z" fill="${ids.url("robe")}" stroke="#c084fc" stroke-width="1.8" />
    <polygon points="104,80 110,92 104,104 98,92" fill="#a855f7" stroke="#f5d0fe" stroke-width="1.2" />

    <!-- Đôi chân ẩn dưới tà áo choàng -->
    <line x1="96" y1="132" x2="88" y2="164" stroke="#e9d5ff" stroke-width="4.2" stroke-linecap="round" />
    <line x1="112" y1="132" x2="122" y2="164" stroke="#e9d5ff" stroke-width="4.2" stroke-linecap="round" />

    <!-- Tay sau nâng quả cầu ma lực nhỏ -->
    <polyline points="112,82 136,92 146,78" fill="none" stroke="#f3e8ff" stroke-width="3.8" stroke-linecap="round" stroke-linejoin="round" />
    <circle cx="150" cy="68" r="8" fill="${ids.url("orb")}" stroke="#f5d0fe" stroke-width="1.4" />

    <!-- Tay trước vươn sang trái cầm Quyền trượng Hắc Ám -->
    <line x1="98" y1="80" x2="54" y2="90" stroke="#f3e8ff" stroke-width="4.2" stroke-linecap="round" />

    <!-- Quyền trượng & Ngọc hắc ám lơ lửng phía trên -->
    <line x1="48" y1="164" x2="52" y2="62" stroke="${ids.url("staff")}" stroke-width="5.2" stroke-linecap="round" />
    <path d="M 36 58 Q 34 32 52 24 Q 68 34 62 56 Q 52 66 36 58 Z"
        fill="none" stroke="#c084fc" stroke-width="2.6" stroke-linejoin="round" />
    <circle cx="48" cy="46" r="11" fill="${ids.url("orb")}" stroke="#fae8ff" stroke-width="1.6" />

    <!-- Mũ trùm nhọn che nửa mặt & đôi mắt phép phát sáng -->
    <path d="M 80 62 Q 82 26 112 20 Q 134 26 124 62 Z"
        fill="${ids.url("robe")}" stroke="#a855f7" stroke-width="2.4" stroke-linejoin="round" />
    <path d="M 84 38 L 128 16 L 120 42 Z" fill="#3b0764" stroke="#c084fc" stroke-width="1.6" stroke-linejoin="round" />
    <ellipse cx="96" cy="52" rx="12" ry="13" fill="#090314" />
    <polygon points="87,49 96,52 89,55" fill="#e879f9" />
    <polygon points="99,50 106,52 100,55" fill="#c084fc" />

    <!-- Hạt ma pháp lơ lửng -->
    <circle cx="24" cy="34" r="2.6" fill="#e879f9" />
    <circle cx="28" cy="70" r="2.2" fill="#c084fc" />
    <circle cx="162" cy="54" r="2.2" fill="#a855f7" />
        `,
    });
}

// 8. Dơi Hút Máu (vampire_bat, #be123c - Hút máu): Sinh vật dơi sải cánh rộng lơ lửng, nanh đỏ & tinh cầu huyết
function buildVampireBatSvg(idPrefix = "") {
    const ids = createScopedIdHelper("vampire_bat", idPrefix);

    return createEnemySvg({
        variant: "vampire_bat",
        viewBox: "0 2.75 190 180",
        ariaLabel: "Dơi Hút Máu",
        defs: `
        <radialGradient id="${ids.id("aura")}" cx="50%" cy="48%" r="48%">
            <stop offset="0%" stop-color="#be123c" stop-opacity="0.44" />
            <stop offset="65%" stop-color="#4c0519" stop-opacity="0.16" />
            <stop offset="100%" stop-color="#be123c" stop-opacity="0" />
        </radialGradient>
        <linearGradient id="${ids.id("wing")}" x1="0%" y1="0%" x2="100%" y2="100%">
            <stop offset="0%" stop-color="#9f1239" />
            <stop offset="55%" stop-color="#4c0519" />
            <stop offset="100%" stop-color="#190208" />
        </linearGradient>
        <radialGradient id="${ids.id("body")}" cx="42%" cy="36%" r="62%">
            <stop offset="0%" stop-color="#4c0519" />
            <stop offset="65%" stop-color="#27040e" />
            <stop offset="100%" stop-color="#0f0105" />
        </radialGradient>
        <radialGradient id="${ids.id("blood")}" cx="40%" cy="35%" r="60%">
            <stop offset="0%" stop-color="#fda4af" />
            <stop offset="50%" stop-color="#e11d48" />
            <stop offset="100%" stop-color="#881337" />
        </radialGradient>
        `,
        body: `
    <!-- Hào quang huyết sắc & bóng bay phía dưới -->
    <circle cx="96" cy="86" r="76" fill="${ids.url("aura")}" />
    <ellipse cx="96" cy="160" rx="46" ry="7" fill="#1f030a" fill-opacity="0.65" />

    <!-- Cánh sau (cánh phải mở rộng lên cao) -->
    <path d="M 106 76 Q 144 26 180 42 Q 166 64 174 86 Q 154 84 146 106 Q 130 94 114 108 Z"
        fill="${ids.url("wing")}" stroke="#f43f5e" stroke-width="2" stroke-linejoin="round" />
    <path d="M 108 80 L 172 46 M 112 86 L 166 82 M 112 94 L 144 100"
        stroke="#fb7185" stroke-width="1.3" stroke-opacity="0.65" />

    <!-- Cánh trước (cánh trái vươn tới che đòn, hướng về người chơi) -->
    <path d="M 84 78 Q 48 24 10 48 Q 28 68 20 94 Q 40 90 48 112 Q 64 98 80 110 Z"
        fill="${ids.url("wing")}" stroke="#fb7185" stroke-width="2.2" stroke-linejoin="round" />
    <path d="M 82 82 L 18 52 M 78 88 L 26 88 M 78 96 L 50 104"
        stroke="#fda4af" stroke-width="1.4" stroke-opacity="0.7" />

    <!-- Thân dơi lông sẫm & móng chân sắc bám không trung -->
    <ellipse cx="94" cy="96" rx="22" ry="28" fill="${ids.url("body")}" stroke="#e11d48" stroke-width="2.2" />
    <path d="M 82 118 L 76 134 M 86 120 L 82 136 M 102 120 L 106 136 M 106 118 L 112 134"
        stroke="#fda4af" stroke-width="2.2" stroke-linecap="round" />
    <!-- Vệt lông ngực đỏ thẫm -->
    <polygon points="92,82 100,96 92,110 84,96" fill="#881337" stroke="#fb7185" stroke-width="1.2" />

    <!-- Đôi tai dơi lớn & Đầu hướng về bên trái -->
    <polygon points="80,58 68,26 92,48" fill="#27040e" stroke="#f43f5e" stroke-width="2" stroke-linejoin="round" />
    <polygon points="96,54 114,24 110,56" fill="#27040e" stroke="#e11d48" stroke-width="2" stroke-linejoin="round" />
    <polygon points="81,52 74,34 88,48" fill="#9f1239" />
    <polygon points="99,50 109,33 107,52" fill="#9f1239" />

    <circle cx="90" cy="64" r="18" fill="${ids.url("body")}" stroke="#f43f5e" stroke-width="2.4" />
    <!-- Mắt đỏ rực & cặp nanh trắng rỉ huyết -->
    <polygon points="75,58 87,63 77,66" fill="#fef08a" stroke="#e11d48" stroke-width="1" />
    <polygon points="93,60 103,63 94,66" fill="#fb7185" />
    <path d="M 76 72 Q 86 78 96 72" fill="none" stroke="#fda4af" stroke-width="1.4" />
    <polygon points="78,73 81,82 84,74" fill="#ffffff" />
    <polygon points="89,74 92,82 95,73" fill="#ffffff" />

    <!-- Giọt huyết & tinh cầu hút máu lơ lửng -->
    <path d="M 36 122 Q 44 134 36 142 Q 28 134 36 122 Z" fill="${ids.url("blood")}" stroke="#fecdd3" stroke-width="1.1" />
    <path d="M 152 114 Q 158 124 152 130 Q 146 124 152 114 Z" fill="${ids.url("blood")}" stroke="#fecdd3" stroke-width="1" />
    <circle cx="54" cy="134" r="3" fill="#f43f5e" />
    <circle cx="138" cy="128" r="2.4" fill="#fb7185" />
        `,
    });
}

// 9. Sát Thủ Bóng Đêm (shadow_assassin, #6366f1 - Sát thủ): Stickman dáng lướt thấp, khăn trùm chàm & song đoản kiếm ánh tím-chàm
function buildShadowAssassinSvg(idPrefix = "") {
    const ids = createScopedIdHelper("shadow_assassin", idPrefix);

    return createEnemySvg({
        variant: "shadow_assassin",
        viewBox: "0 1.95 190 180",
        ariaLabel: "Sát Thủ Bóng Đêm",
        defs: `
        <radialGradient id="${ids.id("aura")}" cx="48%" cy="52%" r="48%">
            <stop offset="0%" stop-color="#6366f1" stop-opacity="0.38" />
            <stop offset="65%" stop-color="#312e81" stop-opacity="0.14" />
            <stop offset="100%" stop-color="#6366f1" stop-opacity="0" />
        </radialGradient>
        <linearGradient id="${ids.id("scarf")}" x1="0%" y1="0%" x2="100%" y2="0%">
            <stop offset="0%" stop-color="#6366f1" />
            <stop offset="55%" stop-color="#312e81" />
            <stop offset="100%" stop-color="#0f172a" stop-opacity="0.4" />
        </linearGradient>
        <linearGradient id="${ids.id("blade")}" x1="100%" y1="100%" x2="0%" y2="0%">
            <stop offset="0%" stop-color="#312e81" />
            <stop offset="55%" stop-color="#818cf8" />
            <stop offset="100%" stop-color="#eef2ff" />
        </linearGradient>
        `,
        body: `
    <!-- Hào quang bóng đêm & dư ảnh tốc độ phía sau -->
    <circle cx="96" cy="94" r="74" fill="${ids.url("aura")}" />
    <path d="M 118 60 Q 150 56 176 46" fill="none" stroke="#6366f1" stroke-width="2.2" stroke-opacity="0.5" stroke-linecap="round" />
    <path d="M 122 86 Q 156 84 180 78" fill="none" stroke="#818cf8" stroke-width="1.8" stroke-opacity="0.42" stroke-linecap="round" />

    <!-- Dải khăn choàng sát thủ tung bay về phía phải -->
    <path d="M 96 68 Q 134 62 174 56 Q 154 74 166 84 Q 132 82 100 84 Z"
        fill="${ids.url("scarf")}" stroke="#818cf8" stroke-width="1.5" stroke-linejoin="round" />

    <!-- Đoản kiếm sau cầm ngược hướng ra sau -->
    <polygon points="124,100 166,118 158,124 120,108"
        fill="${ids.url("blade")}" stroke="#e0e7ff" stroke-width="1.2" stroke-linejoin="round" />

    <!-- Thân Stickman đổ người thấp lướt nhanh sang trái -->
    <line x1="86" y1="74" x2="106" y2="120" stroke="#e0e7ff" stroke-width="4.6" stroke-linecap="round" />
    <polygon points="80,76 102,78 108,112 90,110" fill="#111827" stroke="#6366f1" stroke-width="2" />
    <line x1="82" y1="84" x2="104" y2="104" stroke="#818cf8" stroke-width="2" />

    <!-- Đôi chân xoạc thấp tốc độ cao -->
    <polyline points="106,120 74,142 58,164" fill="none" stroke="#e0e7ff" stroke-width="4.4" stroke-linecap="round" stroke-linejoin="round" />
    <polyline points="106,120 128,142 146,164" fill="none" stroke="#e0e7ff" stroke-width="4.4" stroke-linecap="round" stroke-linejoin="round" />
    <line x1="58" y1="164" x2="48" y2="164" stroke="#6366f1" stroke-width="4" stroke-linecap="round" />
    <line x1="146" y1="164" x2="136" y2="164" stroke="#6366f1" stroke-width="4" stroke-linecap="round" />

    <!-- Hai tay thủ thế ám sát -->
    <polyline points="94,86 116,96 124,104" fill="none" stroke="#e0e7ff" stroke-width="3.8" stroke-linecap="round" stroke-linejoin="round" />
    <polyline points="86,80 60,90 46,84" fill="none" stroke="#e0e7ff" stroke-width="4.2" stroke-linecap="round" stroke-linejoin="round" />

    <!-- Đoản kiếm trước phóng tia chí mạng sang trái -->
    <polygon points="46,84 10,66 18,80 48,92"
        fill="${ids.url("blade")}" stroke="#ffffff" stroke-width="1.3" stroke-linejoin="round" />
    <line x1="43" y1="78" x2="50" y2="94" stroke="#a5b4fc" stroke-width="3.5" stroke-linecap="round" />
    <!-- Dấu sao lóe sáng chí mạng ở mũi kiếm -->
    <path d="M 12 66 L 6 66 M 12 66 L 18 66 M 12 66 L 12 60 M 12 66 L 12 72"
        stroke="#e0e7ff" stroke-width="1.8" stroke-linecap="round" />

    <!-- Mũ trùm sát thủ & mặt nạ che nửa dưới, mắt chàm lạnh lùng -->
    <path d="M 68 58 C 68 38 104 36 106 56 L 100 72 L 74 70 Z"
        fill="#0f172a" stroke="#6366f1" stroke-width="2.6" stroke-linejoin="round" />
    <path d="M 70 59 Q 86 65 102 58 L 98 70 Q 86 74 74 70 Z" fill="#1e1b4b" stroke="#818cf8" stroke-width="1.2" />
    <polygon points="73,50 85,54 75,57" fill="#a5b4fc" />
    <line x1="72" y1="49" x2="86" y2="53" stroke="#6366f1" stroke-width="1.4" />

    <!-- Đốm bóng đêm -->
    <circle cx="28" cy="100" r="2.4" fill="#818cf8" />
    <circle cx="158" cy="102" r="2.2" fill="#6366f1" />
        `,
    });
}

// 10. Quỷ Lửa Nhỏ (flame_imp, #f97316 - Hiệu ứng): Tiểu yêu lửa thân rực cháy, cánh dơi lửa, đuôi nhọn & cầu lửa thiêu đốt
function buildFlameImpSvg(idPrefix = "") {
    const ids = createScopedIdHelper("flame_imp", idPrefix);

    return createEnemySvg({
        variant: "flame_imp",
        viewBox: "0 -4.05 190 180",
        ariaLabel: "Quỷ Lửa Nhỏ",
        defs: `
        <radialGradient id="${ids.id("aura")}" cx="48%" cy="54%" r="50%">
            <stop offset="0%" stop-color="#f97316" stop-opacity="0.44" />
            <stop offset="65%" stop-color="#9a3412" stop-opacity="0.16" />
            <stop offset="100%" stop-color="#f97316" stop-opacity="0" />
        </radialGradient>
        <linearGradient id="${ids.id("body")}" x1="0%" y1="0%" x2="100%" y2="100%">
            <stop offset="0%" stop-color="#fb923c" />
            <stop offset="50%" stop-color="#ea580c" />
            <stop offset="100%" stop-color="#7c2d12" />
        </linearGradient>
        <linearGradient id="${ids.id("flame")}" x1="50%" y1="100%" x2="50%" y2="0%">
            <stop offset="0%" stop-color="#dc2626" />
            <stop offset="55%" stop-color="#f97316" />
            <stop offset="100%" stop-color="#fef08a" />
        </linearGradient>
        <radialGradient id="${ids.id("fireball")}" cx="42%" cy="40%" r="58%">
            <stop offset="0%" stop-color="#fef9c3" />
            <stop offset="45%" stop-color="#f97316" />
            <stop offset="100%" stop-color="#b91c1c" />
        </radialGradient>
        `,
        body: `
    <!-- Hào quang lửa nóng & bóng dưới đất -->
    <circle cx="94" cy="96" r="76" fill="${ids.url("aura")}" />
    <ellipse cx="98" cy="162" rx="40" ry="7" fill="#431407" fill-opacity="0.65" />

    <!-- Đuôi quỷ uốn cong đầu nhọn bốc lửa -->
    <path d="M 116 122 Q 152 128 160 100 Q 162 84 150 82"
        fill="none" stroke="#ea580c" stroke-width="4.2" stroke-linecap="round" />
    <polygon points="148,74 162,76 154,90 144,84" fill="${ids.url("flame")}" stroke="#fde047" stroke-width="1.2" />

    <!-- Đôi cánh dơi lửa nhỏ sau lưng -->
    <path d="M 114 86 Q 146 56 168 68 Q 156 82 162 96 Q 144 94 134 106 Q 124 98 114 102 Z"
        fill="${ids.url("flame")}" stroke="#fed7aa" stroke-width="1.6" stroke-linejoin="round" />
    <path d="M 88 86 Q 66 56 48 64 Q 60 76 58 88 Q 72 88 82 96 Z"
        fill="#9a3412" stroke="#fb923c" stroke-width="1.5" stroke-linejoin="round" />

    <!-- Đôi chân nhỏ bật nhảy tinh nghịch -->
    <polyline points="92,126 80,144 74,158" fill="none" stroke="#fb923c" stroke-width="4.4" stroke-linecap="round" stroke-linejoin="round" />
    <polyline points="106,126 118,142 126,156" fill="none" stroke="#fb923c" stroke-width="4.4" stroke-linecap="round" stroke-linejoin="round" />
    <line x1="74" y1="158" x2="64" y2="158" stroke="#fef08a" stroke-width="3.6" stroke-linecap="round" />
    <line x1="126" y1="156" x2="117" y2="158" stroke="#fef08a" stroke-width="3.6" stroke-linecap="round" />

    <!-- Thân tiểu yêu lửa gọn chắc & lõi bụng rực sáng -->
    <path d="M 78 82 C 74 102 80 128 98 130 C 116 128 122 102 116 82 Z"
        fill="${ids.url("body")}" stroke="#fed7aa" stroke-width="2.2" stroke-linejoin="round" />
    <ellipse cx="96" cy="106" rx="10" ry="13" fill="#fdba74" fill-opacity="0.45" />

    <!-- Tay sau giơ vuốt & tay trước tung Cầu Lửa sang trái -->
    <polyline points="114,90 132,102 138,94" fill="none" stroke="#fb923c" stroke-width="4" stroke-linecap="round" stroke-linejoin="round" />
    <polyline points="82,90 60,96 48,88" fill="none" stroke="#fb923c" stroke-width="4.2" stroke-linecap="round" stroke-linejoin="round" />

    <!-- Cầu lửa thiêu đốt đang cháy rực bên tay trái -->
    <path d="M 18 86 Q 16 62 34 56 Q 38 68 48 64 Q 54 78 46 94 Q 32 102 18 86 Z"
        fill="${ids.url("flame")}" stroke="#fef08a" stroke-width="1.4" />
    <circle cx="34" cy="82" r="11" fill="${ids.url("fireball")}" stroke="#fef9c3" stroke-width="1.4" />

    <!-- Mào lửa đỉnh đầu, sừng quỷ cong & Đầu Quỷ Lửa Nhỏ quay trái -->
    <path d="M 88 46 Q 94 18 106 34 Q 114 22 116 48 Z"
        fill="${ids.url("flame")}" stroke="#fef08a" stroke-width="1.4" stroke-linejoin="round" />
    <path d="M 84 52 Q 70 30 60 38 Q 72 42 80 56 Z" fill="#dc2626" stroke="#fed7aa" stroke-width="1.3" />
    <path d="M 108 50 Q 124 28 134 38 Q 122 42 112 56 Z" fill="#dc2626" stroke="#fed7aa" stroke-width="1.3" />

    <circle cx="96" cy="64" r="19" fill="${ids.url("body")}" stroke="#fdba74" stroke-width="2.4" />
    <!-- Đôi mắt vàng rực tinh quái & nụ cười răng nhọn -->
    <polygon points="80,58 92,63 82,66" fill="#fef08a" stroke="#9a3412" stroke-width="0.9" />
    <polygon points="97,60 107,63 98,66" fill="#fef08a" stroke="#9a3412" stroke-width="0.9" />
    <path d="M 80 72 Q 90 79 102 72" fill="none" stroke="#431407" stroke-width="2" stroke-linecap="round" />
    <polygon points="84,73 86,78 89,74" fill="#fef9c3" />
    <polygon points="94,74 96,78 99,73" fill="#fef9c3" />

    <!-- Tàn lửa bay xung quanh -->
    <circle cx="20" cy="48" r="2.6" fill="#fef08a" />
    <circle cx="46" cy="44" r="2.2" fill="#f97316" />
    <circle cx="152" cy="48" r="2.4" fill="#fb923c" />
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
    feral_werewolf: buildFeralWerewolfSvg,
    dark_mage: buildDarkMageSvg,
    vampire_bat: buildVampireBatSvg,
    shadow_assassin: buildShadowAssassinSvg,
    flame_imp: buildFlameImpSvg,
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

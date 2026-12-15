// SB-70 [FE-1]: Tạo hình SVG toàn thân (190x180, quay mặt sang trái) cho các Boss Đại Tội

export const DEFAULT_ENEMY_AVATAR_SVG = `
<svg width="190" height="180" viewBox="0 0 190 180" xmlns="http://www.w3.org/2000/svg" aria-label="Quái mặc định">
    <defs>
        <linearGradient id="defaultDemonArmor" x1="0%" y1="0%" x2="0%" y2="100%">
            <stop offset="0%" stop-color="#2c041c" />
            <stop offset="100%" stop-color="#0d0108" />
        </linearGradient>
        <linearGradient id="defaultDemonWing" x1="0%" y1="0%" x2="100%" y2="100%">
            <stop offset="0%" stop-color="#6b0024" />
            <stop offset="100%" stop-color="#1a0008" />
        </linearGradient>
        <linearGradient id="defaultDemonBlade" x1="0%" y1="0%" x2="100%" y2="100%">
            <stop offset="0%" stop-color="#ff0044" />
            <stop offset="100%" stop-color="#4a0014" />
        </linearGradient>
    </defs>
    <path d="M 75 68 Q 30 15 8 55 Q 25 60 32 76 Q 48 72 55 88 Q 66 80 75 90 Z"
        fill="url(#defaultDemonWing)" stroke="#ff0055" stroke-width="2" />
    <path d="M 115 68 Q 160 15 182 55 Q 165 60 158 76 Q 142 72 135 88 Q 124 80 115 90 Z"
        fill="url(#defaultDemonWing)" stroke="#ff0055" stroke-width="2" />
    <polygon points="42,102 10,32 22,26 50,96" fill="url(#defaultDemonBlade)" stroke="#ff4d79" stroke-width="1.5" />
    <line x1="36" y1="100" x2="54" y2="92" stroke="#ffd700" stroke-width="4" stroke-linecap="round" />
    <path d="M 65 66 L 125 66 L 112 122 L 78 122 Z" fill="url(#defaultDemonArmor)" stroke="#ff0055" stroke-width="2.5" />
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
</svg>
`.trim();

// 1. Kiêu Ngạo (Pride - Valkov, #F59E0B): Vương miện vàng 3 đỉnh, áo choàng đế vương, đại kiếm hoàng kim
const PRIDE_AVATAR_SVG = `
<svg width="190" height="180" viewBox="0 0 190 180" xmlns="http://www.w3.org/2000/svg" aria-label="Valkov - Đại Tội Kiêu Ngạo">
    <defs>
        <radialGradient id="prideAura" cx="55%" cy="46%" r="48%">
            <stop offset="0%" stop-color="#F59E0B" stop-opacity="0.38" />
            <stop offset="65%" stop-color="#B45309" stop-opacity="0.12" />
            <stop offset="100%" stop-color="#F59E0B" stop-opacity="0" />
        </radialGradient>
        <linearGradient id="prideCape" x1="0%" y1="0%" x2="100%" y2="100%">
            <stop offset="0%" stop-color="#F59E0B" />
            <stop offset="55%" stop-color="#92400E" />
            <stop offset="100%" stop-color="#271203" />
        </linearGradient>
        <linearGradient id="prideGold" x1="0%" y1="0%" x2="100%" y2="100%">
            <stop offset="0%" stop-color="#FEF08A" />
            <stop offset="50%" stop-color="#F59E0B" />
            <stop offset="100%" stop-color="#B45309" />
        </linearGradient>
        <linearGradient id="prideBlade" x1="100%" y1="100%" x2="0%" y2="0%">
            <stop offset="0%" stop-color="#F59E0B" />
            <stop offset="65%" stop-color="#FDE047" />
            <stop offset="100%" stop-color="#FFFFFF" />
        </linearGradient>
    </defs>

    <!-- Hào quang hoàng kim & vòng sáng sau đầu -->
    <circle cx="104" cy="86" r="76" fill="url(#prideAura)" />
    <circle cx="104" cy="48" r="30" fill="none" stroke="#F59E0B" stroke-width="1.4" stroke-dasharray="6 4" stroke-opacity="0.65" />

    <!-- Áo choàng đế vương tung bay về phía phải -->
    <path d="M 108 66 Q 152 78 176 146 Q 148 138 134 156 Q 118 142 104 148 L 100 112 Z"
        fill="url(#prideCape)" stroke="#FDE047" stroke-width="1.6" />

    <!-- Thân Stickman & Giáp hoàng kim -->
    <line x1="102" y1="68" x2="102" y2="120" stroke="#FFFBEB" stroke-width="5" stroke-linecap="round" />
    <polygon points="90,70 114,70 108,104 96,104" fill="#1F1305" stroke="#F59E0B" stroke-width="2" />
    <polygon points="102,76 108,86 102,96 96,86" fill="#FDE047" />

    <!-- Đôi chân hiên ngang -->
    <line x1="102" y1="120" x2="80" y2="165" stroke="#FFFBEB" stroke-width="4.8" stroke-linecap="round" />
    <line x1="102" y1="120" x2="124" y2="165" stroke="#FFFBEB" stroke-width="4.8" stroke-linecap="round" />
    <line x1="80" y1="165" x2="70" y2="165" stroke="#F59E0B" stroke-width="4.5" stroke-linecap="round" />
    <line x1="124" y1="165" x2="115" y2="165" stroke="#F59E0B" stroke-width="4.5" stroke-linecap="round" />

    <!-- Tay sau chống hông kiêu ngạo -->
    <polyline points="102,78 122,94 114,112" fill="none" stroke="#FFFBEB" stroke-width="4.2" stroke-linecap="round" stroke-linejoin="round" />

    <!-- Tay trước vươn sang trái cầm Đại kiếm hoàng kim -->
    <line x1="102" y1="78" x2="68" y2="74" stroke="#FFFBEB" stroke-width="4.2" stroke-linecap="round" />
    <polygon points="68,74 16,24 27,18 74,68" fill="url(#prideBlade)" stroke="#FEF9C3" stroke-width="1.4" />
    <line x1="60" y1="84" x2="78" y2="64" stroke="url(#prideGold)" stroke-width="5" stroke-linecap="round" />
    <circle cx="72" cy="79" r="3.5" fill="#EF4444" stroke="#FEF08A" stroke-width="1" />

    <!-- Đầu Stickman quay sang trái -->
    <circle cx="102" cy="50" r="18" fill="#181005" stroke="#F59E0B" stroke-width="3.2" />
    <polygon points="88,47 98,50 90,53" fill="#FEF08A" />

    <!-- Vương miện vàng 3 đỉnh đặc trưng -->
    <polygon points="84,35 82,14 94,26 102,8 110,26 122,14 120,35"
        fill="url(#prideGold)" stroke="#FEF9C3" stroke-width="1.5" stroke-linejoin="round" />
    <circle cx="102" cy="25" r="3" fill="#EF4444" stroke="#FEF9C3" stroke-width="1" />
    <circle cx="91" cy="29" r="2" fill="#FEF08A" />
    <circle cx="113" cy="29" r="2" fill="#FEF08A" />
</svg>
`.trim();

// 2. Phẫn Nộ (Wrath - Malakor, #EF4444): Dáng lao tới hung hãn, sừng quỷ, song đao đỏ rực
const WRATH_AVATAR_SVG = `
<svg width="190" height="180" viewBox="0 0 190 180" xmlns="http://www.w3.org/2000/svg" aria-label="Malakor - Đại Tội Phẫn Nộ">
    <defs>
        <radialGradient id="wrathAura" cx="50%" cy="50%" r="50%">
            <stop offset="0%" stop-color="#EF4444" stop-opacity="0.42" />
            <stop offset="65%" stop-color="#991B1B" stop-opacity="0.14" />
            <stop offset="100%" stop-color="#EF4444" stop-opacity="0" />
        </radialGradient>
        <linearGradient id="wrathBladeFront" x1="100%" y1="100%" x2="0%" y2="0%">
            <stop offset="0%" stop-color="#7F1D1D" />
            <stop offset="55%" stop-color="#EF4444" />
            <stop offset="100%" stop-color="#FCA5A5" />
        </linearGradient>
        <linearGradient id="wrathBladeBack" x1="0%" y1="100%" x2="100%" y2="0%">
            <stop offset="0%" stop-color="#7F1D1D" />
            <stop offset="55%" stop-color="#EF4444" />
            <stop offset="100%" stop-color="#FDE047" />
        </linearGradient>
    </defs>

    <!-- Hào quang lửa đỏ & vệt chém cuồng nộ -->
    <circle cx="96" cy="92" r="78" fill="url(#wrathAura)" />
    <path d="M 32 42 Q 16 82 36 122" fill="none" stroke="#EF4444" stroke-width="2.5" stroke-opacity="0.55" stroke-linecap="round" />
    <path d="M 152 30 Q 174 68 158 106" fill="none" stroke="#F97316" stroke-width="2" stroke-opacity="0.5" stroke-linecap="round" />

    <!-- Đao sau (tay phải vung lên cao phía sau) -->
    <path d="M 134 78 Q 164 46 180 18 Q 162 28 148 44 Q 138 58 128 74 Z"
        fill="url(#wrathBladeBack)" stroke="#FECACA" stroke-width="1.4" />
    <line x1="124" y1="72" x2="138" y2="82" stroke="#F59E0B" stroke-width="4" stroke-linecap="round" />

    <!-- Dáng Stickman nghiêng lao về bên trái -->
    <line x1="94" y1="68" x2="104" y2="118" stroke="#FFE4E6" stroke-width="5.2" stroke-linecap="round" />
    <!-- Giáp vai gai góc -->
    <polygon points="84,72 108,74 106,104 88,100" fill="#1F0709" stroke="#EF4444" stroke-width="2.2" />
    <polygon points="84,72 72,62 82,82" fill="#991B1B" stroke="#EF4444" stroke-width="1.5" />
    <polygon points="108,74 124,64 114,84" fill="#991B1B" stroke="#EF4444" stroke-width="1.5" />

    <!-- Đôi chân trụ tấn lao tới -->
    <polyline points="104,118 76,142 64,165" fill="none" stroke="#FFE4E6" stroke-width="4.8" stroke-linecap="round" stroke-linejoin="round" />
    <polyline points="104,118 126,140 140,165" fill="none" stroke="#FFE4E6" stroke-width="4.8" stroke-linecap="round" stroke-linejoin="round" />

    <!-- Hai tay cầm song đao -->
    <line x1="96" y1="78" x2="132" y2="76" stroke="#FFE4E6" stroke-width="4.4" stroke-linecap="round" />
    <line x1="94" y1="80" x2="62" y2="96" stroke="#FFE4E6" stroke-width="4.4" stroke-linecap="round" />

    <!-- Đao trước (đao đỏ rực chém mạnh về phía trái) -->
    <path d="M 62 96 Q 28 70 10 38 Q 28 48 44 64 Q 56 76 68 92 Z"
        fill="url(#wrathBladeFront)" stroke="#FECACA" stroke-width="1.5" />
    <line x1="56" y1="102" x2="68" y2="88" stroke="#F59E0B" stroke-width="4.2" stroke-linecap="round" />

    <!-- Sừng quỷ bốc lửa & Đầu Stickman -->
    <path d="M 80 38 Q 62 14 48 24 Q 64 28 76 44 Z" fill="#EF4444" stroke="#FCA5A5" stroke-width="1" />
    <path d="M 104 34 Q 118 10 134 18 Q 118 24 108 40 Z" fill="#EF4444" stroke="#FCA5A5" stroke-width="1" />
    <circle cx="92" cy="50" r="18" fill="#1A0507" stroke="#EF4444" stroke-width="3.2" />
    <!-- Đôi mắt đỏ rực giận dữ -->
    <polygon points="78,44 91,50 80,53" fill="#FDE047" />
    <line x1="78" y1="43" x2="91" y2="49" stroke="#EF4444" stroke-width="1.6" />

    <!-- Tia lửa bùng phát -->
    <circle cx="24" cy="34" r="2.8" fill="#FDE047" />
    <circle cx="40" cy="90" r="2.2" fill="#EF4444" />
    <circle cx="166" cy="38" r="2.5" fill="#F97316" />
</svg>
`.trim();

// 3. Tham Lam (Greed - Avalon, #10B981): Áo choàng lãnh chúa, trượng vàng đồng nạm ngọc lục bảo
const GREED_AVATAR_SVG = `
<svg width="190" height="180" viewBox="0 0 190 180" xmlns="http://www.w3.org/2000/svg" aria-label="Avalon - Đại Tội Tham Lam">
    <defs>
        <radialGradient id="greedAura" cx="50%" cy="50%" r="48%">
            <stop offset="0%" stop-color="#10B981" stop-opacity="0.36" />
            <stop offset="65%" stop-color="#065F46" stop-opacity="0.12" />
            <stop offset="100%" stop-color="#10B981" stop-opacity="0" />
        </radialGradient>
        <linearGradient id="greedBronze" x1="0%" y1="0%" x2="100%" y2="100%">
            <stop offset="0%" stop-color="#FDE68A" />
            <stop offset="45%" stop-color="#D97706" />
            <stop offset="100%" stop-color="#78350F" />
        </linearGradient>
        <linearGradient id="greedRobe" x1="0%" y1="0%" x2="100%" y2="100%">
            <stop offset="0%" stop-color="#065F46" />
            <stop offset="60%" stop-color="#064E3B" />
            <stop offset="100%" stop-color="#022C22" />
        </linearGradient>
        <radialGradient id="greedGem" cx="45%" cy="40%" r="55%">
            <stop offset="0%" stop-color="#A7F3D0" />
            <stop offset="55%" stop-color="#10B981" />
            <stop offset="100%" stop-color="#047857" />
        </radialGradient>
    </defs>

    <!-- Hào quang xanh ngọc lục bảo -->
    <circle cx="100" cy="88" r="76" fill="url(#greedAura)" />

    <!-- Áo choàng quyền quý viền vàng đồng -->
    <path d="M 104 68 Q 146 80 166 150 Q 134 146 102 152 L 96 112 Z"
        fill="url(#greedRobe)" stroke="#D97706" stroke-width="2" />

    <!-- Thân Stickman & Giáp thương nhân vàng đồng -->
    <line x1="104" y1="68" x2="104" y2="120" stroke="#ECFDF5" stroke-width="4.8" stroke-linecap="round" />
    <path d="M 91 70 L 117 70 L 113 110 L 95 110 Z" fill="#06281E" stroke="#D97706" stroke-width="2" />
    <!-- Huy hiệu ngọc lục bảo trước ngực -->
    <polygon points="104,78 111,89 104,100 97,89" fill="url(#greedGem)" stroke="#FDE68A" stroke-width="1.3" />

    <!-- Đôi chân vững chãi -->
    <line x1="104" y1="120" x2="86" y2="165" stroke="#ECFDF5" stroke-width="4.6" stroke-linecap="round" />
    <line x1="104" y1="120" x2="122" y2="165" stroke="#ECFDF5" stroke-width="4.6" stroke-linecap="round" />

    <!-- Tay sau nâng đồng xu vàng phát sáng -->
    <polyline points="104,80 130,92 142,82" fill="none" stroke="#ECFDF5" stroke-width="4" stroke-linecap="round" stroke-linejoin="round" />
    <circle cx="148" cy="74" r="7" fill="url(#greedBronze)" stroke="#FEF08A" stroke-width="1.4" />
    <polygon points="148,70 151,74 148,78 145,74" fill="#10B981" />

    <!-- Tay trước đưa sang trái nắm chặt Trượng vàng đồng -->
    <line x1="104" y1="78" x2="54" y2="86" stroke="#ECFDF5" stroke-width="4.2" stroke-linecap="round" />

    <!-- Trượng vàng đồng đặc trưng nạm ngọc lục bảo -->
    <line x1="46" y1="162" x2="54" y2="38" stroke="url(#greedBronze)" stroke-width="5.5" stroke-linecap="round" />
    <!-- Đầu trượng hình vòng cung vàng đồng -->
    <path d="M 34 38 Q 54 10 74 38 Q 54 52 34 38 Z" fill="none" stroke="url(#greedBronze)" stroke-width="3.2" />
    <polygon points="54,20 64,34 54,48 44,34" fill="url(#greedGem)" stroke="#FEF08A" stroke-width="1.5" />
    <circle cx="34" cy="38" r="2.8" fill="#FDE68A" />
    <circle cx="74" cy="38" r="2.8" fill="#FDE68A" />

    <!-- Đầu Stickman & Mũ lãnh chúa -->
    <circle cx="104" cy="49" r="18" fill="#06221A" stroke="#10B981" stroke-width="3" />
    <path d="M 85 40 Q 104 20 124 40 L 120 44 Q 104 34 88 44 Z" fill="url(#greedBronze)" stroke="#FEF08A" stroke-width="1.2" />
    <polygon points="90,48 100,50 92,53" fill="#34D399" />

    <!-- Hạt năng lượng tham lam lơ lửng quanh trượng -->
    <circle cx="28" cy="24" r="2.5" fill="#34D399" />
    <circle cx="24" cy="54" r="2" fill="#FDE68A" />
</svg>
`.trim();

// 4. Đố Kỵ (Envy - Nvidia, #14B8A6): Mắt quỷ xanh lục sắc lẹm trên khuôn mặt & ấn mắt quỷ sau lưng
const ENVY_AVATAR_SVG = `
<svg width="190" height="180" viewBox="0 0 190 180" xmlns="http://www.w3.org/2000/svg" aria-label="Nvidia - Đại Tội Đố Kỵ">
    <defs>
        <radialGradient id="envyAura" cx="52%" cy="48%" r="48%">
            <stop offset="0%" stop-color="#14B8A6" stop-opacity="0.38" />
            <stop offset="65%" stop-color="#115E59" stop-opacity="0.14" />
            <stop offset="100%" stop-color="#14B8A6" stop-opacity="0" />
        </radialGradient>
        <radialGradient id="envyEyeIris" cx="50%" cy="50%" r="50%">
            <stop offset="0%" stop-color="#99F6E4" />
            <stop offset="55%" stop-color="#14B8A6" />
            <stop offset="100%" stop-color="#0F766E" />
        </radialGradient>
        <linearGradient id="envyCloak" x1="0%" y1="0%" x2="100%" y2="100%">
            <stop offset="0%" stop-color="#134E4A" />
            <stop offset="100%" stop-color="#042F2E" />
        </linearGradient>
    </defs>

    <!-- Hào quang xanh lục lam -->
    <circle cx="102" cy="86" r="76" fill="url(#envyAura)" />

    <!-- Ấn Mắt Quỷ xanh lục lớn lơ lửng phía sau lưng -->
    <g opacity="0.92">
        <path d="M 86 42 Q 134 10 178 42 Q 134 74 86 42 Z"
            fill="#042F2E" stroke="#2DD4BF" stroke-width="2.2" />
        <circle cx="132" cy="42" r="14" fill="url(#envyEyeIris)" stroke="#CCFBF1" stroke-width="1.2" />
        <ellipse cx="132" cy="42" rx="3.2" ry="11" fill="#041F1E" />
        <circle cx="128" cy="37" r="2.2" fill="#FFFFFF" />
    </g>

    <!-- Dải áo choàng rách ma mị -->
    <path d="M 100 72 Q 142 86 164 144 Q 140 134 128 152 Q 116 136 102 142 Z"
        fill="url(#envyCloak)" stroke="#14B8A6" stroke-width="1.6" />

    <!-- Dáng Stickman khom rình rập về phía trái -->
    <line x1="90" y1="74" x2="102" y2="122" stroke="#CCFBF1" stroke-width="4.8" stroke-linecap="round" />
    <polygon points="84,78 104,78 106,108 90,108" fill="#052E2B" stroke="#14B8A6" stroke-width="2" />

    <!-- Đôi chân khom sẵn sàng vồ mồi -->
    <polyline points="102,122 76,144 68,166" fill="none" stroke="#CCFBF1" stroke-width="4.6" stroke-linecap="round" stroke-linejoin="round" />
    <polyline points="102,122 122,144 134,166" fill="none" stroke="#CCFBF1" stroke-width="4.6" stroke-linecap="round" stroke-linejoin="round" />

    <!-- Tay trước vươn vuốt năng lượng xanh lục -->
    <polyline points="92,82 64,92 44,82" fill="none" stroke="#CCFBF1" stroke-width="4.2" stroke-linecap="round" stroke-linejoin="round" />
    <path d="M 44 82 L 18 72 M 44 82 L 16 86 M 44 82 L 24 98"
        stroke="#2DD4BF" stroke-width="2.6" stroke-linecap="round" />

    <!-- Tay sau giấu dao găm độc tố -->
    <polyline points="96,84 122,102 114,118" fill="none" stroke="#CCFBF1" stroke-width="4" stroke-linecap="round" stroke-linejoin="round" />
    <polygon points="114,118 90,130 108,112" fill="#14B8A6" stroke="#99F6E4" stroke-width="1.2" />

    <!-- Đầu Stickman nổi bật con Mắt Quỷ xanh lục phát sáng -->
    <circle cx="88" cy="56" r="18" fill="#041F1E" stroke="#14B8A6" stroke-width="3.2" />
    <path d="M 73 56 Q 85 45 97 56 Q 85 67 73 56 Z" fill="#0F766E" stroke="#99F6E4" stroke-width="1.5" />
    <circle cx="84" cy="56" r="5" fill="#2DD4BF" />
    <ellipse cx="84" cy="56" rx="1.6" ry="4.5" fill="#021413" />

    <!-- Hạt độc tố xanh lục lam -->
    <circle cx="30" cy="64" r="2.4" fill="#2DD4BF" />
    <circle cx="166" cy="76" r="2.2" fill="#14B8A6" />
</svg>
`.trim();

export const BOSS_AVATARS = {
    pride: PRIDE_AVATAR_SVG,
    wrath: WRATH_AVATAR_SVG,
    greed: GREED_AVATAR_SVG,
    envy: ENVY_AVATAR_SVG,
};

export const BOSS_AVATAR_VARIANTS = {
    boss_pride_valkov: "pride",
    boss_wrath_malakor: "wrath",
    boss_greed_avalon: "greed",
    boss_envy_nvidia: "envy",
};

/**
 * Lấy chuỗi SVG tạo hình cho Boss/Quái từ object `bot` hoặc mã `avatar_variant` / `sin_id`.
 * Tự động fallback về DEFAULT_ENEMY_AVATAR_SVG cho Quái thường hoặc Đại Tội chưa có tạo hình riêng.
 */
export function getBossAvatarSvg(botOrKey) {
    if (!botOrKey) {
        return DEFAULT_ENEMY_AVATAR_SVG;
    }

    if (typeof botOrKey === "string") {
        const normalized = botOrKey.trim().toLowerCase();
        const mappedSin = BOSS_AVATAR_VARIANTS[normalized] || normalized;
        return BOSS_AVATARS[mappedSin] || DEFAULT_ENEMY_AVATAR_SVG;
    }

    if (!botOrKey.is_boss) {
        return DEFAULT_ENEMY_AVATAR_SVG;
    }

    const variantKey = String(botOrKey.avatar_variant || "").trim().toLowerCase();
    const sinId =
        BOSS_AVATAR_VARIANTS[variantKey] ||
        String(botOrKey.sin_id || "").trim().toLowerCase();

    return BOSS_AVATARS[sinId] || DEFAULT_ENEMY_AVATAR_SVG;
}

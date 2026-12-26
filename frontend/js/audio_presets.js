// SB-21 [FE-1]: Bộ mẫu âm thanh cho Audio FX (tạo bằng Web Audio API, không cần file .mp3)
//
// Mỗi mẫu âm là một danh sách "nốt" có thể phát nối tiếp hoặc chồng nhau.
// Các lớp noise và filter được audio.js xử lý cùng oscillator.

export const SOUND_PRESETS = {
    // Nhát đánh gọn: gió lướt và lực tay trầm.
    attack: [
        {
            noise: "pink", start: 0, duration: 0.13, volume: 0.24, attack: 0.002,
            filter: { type: "bandpass", from: 1200, to: 450, q: 1.5 },
        },
        {
            wave: "triangle", from: 260, to: 110, start: 0, duration: 0.13, volume: 0.3,
            filter: { type: "lowpass", from: 900, q: 0.7 },
        },
    ],

    // Fallback cho caller cũ: cast ấm, trung tính, không có thành phần cao chói.
    skill: [
        {
            wave: "triangle", from: 330, to: 440, start: 0, duration: 0.2, volume: 0.2,
            filter: { type: "lowpass", from: 900, q: 0.7 },
        },
        {
            wave: "sine", from: 440, to: 330, start: 0.08, duration: 0.24, volume: 0.16,
            filter: { type: "lowpass", from: 900, q: 0.7 },
        },
    ],

    // Chém Xoáy: hai nhịp gió và thân trầm nối tiếp.
    skill_warrior: [
        {
            noise: "pink", start: 0, duration: 0.22, volume: 0.2, attack: 0.008,
            filter: { type: "bandpass", from: 900, to: 350, q: 1.4 },
        },
        {
            wave: "triangle", from: 220, to: 95, start: 0, duration: 0.22, volume: 0.24,
            filter: { type: "lowpass", from: 700, q: 0.7 },
        },
        {
            noise: "pink", start: 0.19, duration: 0.23, volume: 0.19, attack: 0.008,
            filter: { type: "bandpass", from: 900, to: 350, q: 1.4 },
        },
        {
            wave: "triangle", from: 220, to: 95, start: 0.19, duration: 0.23, volume: 0.22,
            filter: { type: "lowpass", from: 700, q: 0.7 },
        },
    ],

    // Tên Xuyên Phá: bật dây ngắn, sau đó là tiếng gió mũi tên.
    skill_archer: [
        {
            wave: "triangle", from: 320, to: 160, start: 0, duration: 0.06, volume: 0.28,
            filter: { type: "lowpass", from: 850, q: 0.7 },
        },
        {
            noise: "pink", start: 0.025, duration: 0.16, volume: 0.2, attack: 0.004,
            filter: { type: "bandpass", from: 1800, to: 700, q: 1.2 },
        },
    ],

    // Cầu Lửa: bùng lửa ấm cùng hòa âm trung trầm.
    skill_mage: [
        {
            noise: "pink", start: 0, duration: 0.17, volume: 0.21, attack: 0.004,
            filter: { type: "bandpass", from: 400, to: 1100, q: 0.8 },
        },
        {
            noise: "pink", start: 0.14, duration: 0.21, volume: 0.19, attack: 0.004,
            filter: { type: "bandpass", from: 1100, to: 350, q: 0.8 },
        },
        {
            wave: "sine", from: 330, to: 440, start: 0.015, duration: 0.34, volume: 0.17,
            filter: { type: "lowpass", from: 850, q: 0.7 },
        },
        {
            wave: "triangle", from: 440, to: 660, start: 0.055, duration: 0.29, volume: 0.1,
            filter: { type: "lowpass", from: 900, q: 0.7 },
        },
    ],

    // Chiêu cuối Boss: tụ lực sine/triangle và sub-rumble được lọc thấp.
    skill_boss: [
        {
            wave: "sine", from: 140, to: 65, start: 0, duration: 0.48, volume: 0.3,
            filter: { type: "lowpass", from: 600, q: 0.7 },
        },
        {
            wave: "triangle", from: 110, to: 55, start: 0.025, duration: 0.44, volume: 0.2,
            filter: { type: "lowpass", from: 500, q: 0.7 },
        },
        {
            noise: "pink", start: 0, duration: 0.46, volume: 0.16, attack: 0.06,
            filter: { type: "lowpass", from: 180, to: 90, q: 0.7 },
        },
    ],

    // Khiên đầm nhẹ, có một lớp vọng ngắn thay cho tiếng square gắt.
    defend: [
        {
            wave: "triangle", from: 210, to: 170, start: 0, duration: 0.19, volume: 0.25,
            filter: { type: "lowpass", from: 1200, q: 0.7 },
        },
        {
            wave: "sine", from: 330, to: 260, start: 0.015, duration: 0.2, volume: 0.18,
            filter: { type: "lowpass", from: 1200, q: 0.7 },
        },
        {
            wave: "sine", from: 330, to: 260, start: 0.065, duration: 0.17, volume: 0.07,
            filter: { type: "lowpass", from: 1000, q: 0.7 },
        },
    ],

    // Hồi máu: ba nốt trong trẻo đi lên (Đô - Mi - Sol), với đuôi fade mềm.
    heal: [
        { wave: "sine", from: 523, to: 523, start: 0, duration: 0.16, volume: 0.32 },
        { wave: "sine", from: 659, to: 659, start: 0.1, duration: 0.16, volume: 0.32 },
        { wave: "sine", from: 784, to: 784, start: 0.2, duration: 0.32, volume: 0.32 },
    ],

    // Trúng đòn: giữ cú tụt trầm hiện có.
    hit: [
        // Âm trừ máu: mọi lớp đều là sine/triangle hoặc noise đã lọc, không dùng sawtooth/square.
        // Ngoài wave/from/to/start/duration/volume, audio.js còn hiểu thêm:
        //   noise    : "pink" | "white" - lớp tiếng ồn thay cho sóng nhạc (không cần from/to)
        //   filter   : { type, from, to, q } - bộ lọc lowpass/bandpass/highpass, tần số trượt từ `from` đến `to`
        //   attack   : thời gian vào âm (giây), càng nhỏ càng gọn
        //   freqCurve: "exp" để tần số trượt theo đường cong mũ (nghe tự nhiên hơn "linear")
        // Thang độ to (đã đo ở âm lượng mặc định 70%): hit_crit > hit ≈ hit_player > attack ≈ các tiếng skill > hit_recoil ≈ hit_burn
        // Địch trúng đòn thường: tiếng "bịch" trầm gọn (~110 ms)
        { wave: "sine", from: 170, to: 55, start: 0, duration: 0.11, volume: 0.5, attack: 0.003, freqCurve: "exp" },
        {
            noise: "pink", start: 0, duration: 0.035, volume: 0.24, attack: 0.002,
            filter: { type: "lowpass", from: 900, q: 0.7 },
        },
    ],

    // Người chơi trúng đòn: sâu và trầm hơn "hit" một chút (~120 ms)
    hit_player: [
        {
            wave: "sine", from: 135, to: 45, start: 0, duration: 0.12, volume: 0.48, attack: 0.004, freqCurve: "exp",
            filter: { type: "lowpass", from: 700, q: 0.7 },
        },
        {
            noise: "pink", start: 0, duration: 0.035, volume: 0.17, attack: 0.002,
            filter: { type: "lowpass", from: 700, q: 0.7 },
        },
    ],

    // Chí mạng: nặng và đã tay hơn "hit" (~180 ms), lớp sub-punch to hơn "hit" khoảng 16%.
    // Hai nốt trung ấm ngắn (520 Hz và 780 Hz, quãng năm) tạo cảm giác "nổ" mà không chói.
    hit_crit: [
        { wave: "sine", from: 190, to: 50, start: 0, duration: 0.18, volume: 0.58, attack: 0.003, freqCurve: "exp" },
        {
            noise: "pink", start: 0, duration: 0.04, volume: 0.16, attack: 0.002,
            filter: { type: "lowpass", from: 900, q: 0.7 },
        },
        {
            wave: "triangle", from: 520, to: 520, start: 0.005, duration: 0.07, volume: 0.11, attack: 0.003,
            filter: { type: "lowpass", from: 1800, q: 0.7 },
        },
        {
            wave: "triangle", from: 780, to: 780, start: 0.025, duration: 0.07, volume: 0.09, attack: 0.003,
            filter: { type: "lowpass", from: 1800, q: 0.7 },
        },
    ],

    // Thiêu đốt (sát thương theo lượt): tiếng xèo nhẹ, ngắn, không có tiếng đập bass (~120 ms).
    // Noise băng hẹp ít năng lượng nên volume phải cao hơn các tiếng khác; độ to đo được chỉ khoảng 45% "hit".
    hit_burn: [
        {
            noise: "white", start: 0, duration: 0.12, volume: 0.82, attack: 0.012, curve: "linear",
            filter: { type: "bandpass", from: 1400, to: 700, q: 2 },
        },
    ],

    // Phản đòn: tiếng chạm đục, rất gọn và nhẹ (~80 ms), độ to khoảng 40% "hit" để không giống một đòn đánh chính
    hit_recoil: [
        {
            wave: "triangle", from: 140, to: 75, start: 0, duration: 0.08, volume: 0.28, attack: 0.003, freqCurve: "exp",
            filter: { type: "lowpass", from: 600, q: 0.7 },
        },
    ],

    // Thắng: giữ giai điệu chiến thắng, giảm đỉnh và kéo đuôi mềm hơn.
    win: [
        { wave: "triangle", from: 523, to: 523, start: 0, duration: 0.17, volume: 0.32 },
        { wave: "triangle", from: 659, to: 659, start: 0.15, duration: 0.17, volume: 0.32 },
        { wave: "triangle", from: 784, to: 784, start: 0.3, duration: 0.17, volume: 0.32 },
        { wave: "triangle", from: 1047, to: 1047, start: 0.45, duration: 0.52, volume: 0.34 },
        { wave: "sine", from: 523, to: 523, start: 0.45, duration: 0.52, volume: 0.2 },
    ],

    // Thua: giữ giai điệu đi xuống, giảm âm lượng và làm mềm đuôi.
    lose: [
        { wave: "triangle", from: 392, to: 392, start: 0, duration: 0.27, volume: 0.38 },
        { wave: "triangle", from: 330, to: 330, start: 0.25, duration: 0.27, volume: 0.38 },
        { wave: "triangle", from: 262, to: 262, start: 0.5, duration: 0.27, volume: 0.38 },
        { wave: "triangle", from: 196, to: 196, start: 0.75, duration: 0.52, volume: 0.38 },
        { wave: "sine", from: 98, to: 98, start: 0.75, duration: 0.52, volume: 0.24 },
    ],

    // Nâng cấp: giữ chuỗi đi lên nhưng hạ âm lượng để tránh tiếng ting chói.
    upgrade: [
        { wave: "sine", from: 600, to: 800, start: 0, duration: 0.14, volume: 0.3 },
        { wave: "sine", from: 800, to: 1000, start: 0.1, duration: 0.14, volume: 0.3 },
        { wave: "triangle", from: 1000, to: 1000, start: 0.2, duration: 0.32, volume: 0.28 },
    ],
};

// Danh sách tên các mẫu âm hợp lệ, dùng để kiểm tra tham số của playSound(type)
export const SOUND_TYPES = Object.keys(SOUND_PRESETS);

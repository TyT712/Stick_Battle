// SB-21 [FE-1]: Bộ mẫu âm thanh cho Audio FX (tạo bằng Web Audio API, không cần file .mp3)
//
// Mỗi mẫu âm là một danh sách "nốt". Các nốt có thể phát nối tiếp hoặc chồng nhau.
// Mỗi nốt gồm:
//   wave     : dạng sóng - "sine" (êm), "triangle" (mềm), "square" (gắt), "sawtooth" (sắc)
//   from     : tần số lúc bắt đầu nốt (Hz)
//   to       : tần số lúc kết thúc nốt (Hz), bằng `from` nếu giữ nguyên cao độ
//   start    : nốt bắt đầu sau bao nhiêu giây kể từ lúc phát mẫu âm
//   duration : nốt kéo dài bao nhiêu giây
//   volume   : độ to của nốt, từ 0 đến 1 (âm lượng chung sẽ do audio.js điều chỉnh)
//
// Tổng volume của các nốt vang cùng lúc luôn giữ dưới 1 để âm thanh không bị rè.
// File này chỉ chứa dữ liệu. Việc phát âm thanh do audio.js ([FE-2]) đảm nhiệm.

export const SOUND_PRESETS = {
    // Đánh thường: tiếng "vút" của nhát chém kèm một tiếng "bịch" nhẹ
    attack: [
        { wave: "sawtooth", from: 720, to: 180, start: 0, duration: 0.12, volume: 0.45 },
        { wave: "square", from: 150, to: 80, start: 0.06, duration: 0.08, volume: 0.3 },
    ],

    // Dùng kỹ năng: ba nốt lung linh bay dần lên cao
    skill: [
        { wave: "triangle", from: 440, to: 880, start: 0, duration: 0.18, volume: 0.35 },
        { wave: "sine", from: 660, to: 1320, start: 0.08, duration: 0.22, volume: 0.3 },
        { wave: "sine", from: 880, to: 1760, start: 0.16, duration: 0.3, volume: 0.25 },
    ],

    // Phòng thủ: tiếng "keng" của khiên
    defend: [
        { wave: "square", from: 260, to: 200, start: 0, duration: 0.1, volume: 0.3 },
        { wave: "triangle", from: 330, to: 330, start: 0.04, duration: 0.2, volume: 0.35 },
    ],

    // Hồi máu: ba nốt trong trẻo đi lên (Đô - Mi - Sol)
    heal: [
        { wave: "sine", from: 523, to: 523, start: 0, duration: 0.14, volume: 0.4 },
        { wave: "sine", from: 659, to: 659, start: 0.1, duration: 0.14, volume: 0.4 },
        { wave: "sine", from: 784, to: 784, start: 0.2, duration: 0.3, volume: 0.4 },
    ],

    // Trúng đòn: tiếng "bốp" trầm, tụt nhanh xuống thấp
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

    // Thắng: kèn mừng chiến thắng (Đô - Mi - Sol - Đô cao)
    win: [
        { wave: "triangle", from: 523, to: 523, start: 0, duration: 0.15, volume: 0.4 },
        { wave: "triangle", from: 659, to: 659, start: 0.15, duration: 0.15, volume: 0.4 },
        { wave: "triangle", from: 784, to: 784, start: 0.3, duration: 0.15, volume: 0.4 },
        { wave: "triangle", from: 1047, to: 1047, start: 0.45, duration: 0.5, volume: 0.45 },
        { wave: "sine", from: 523, to: 523, start: 0.45, duration: 0.5, volume: 0.25 },
    ],

    // Thua: bốn nốt buồn đi xuống kèm tiếng ngân trầm ở cuối
    lose: [
        { wave: "triangle", from: 392, to: 392, start: 0, duration: 0.25, volume: 0.5 },
        { wave: "triangle", from: 330, to: 330, start: 0.25, duration: 0.25, volume: 0.5 },
        { wave: "triangle", from: 262, to: 262, start: 0.5, duration: 0.25, volume: 0.5 },
        { wave: "triangle", from: 196, to: 196, start: 0.75, duration: 0.5, volume: 0.5 },
        { wave: "sine", from: 98, to: 98, start: 0.75, duration: 0.5, volume: 0.3 },
    ],

    // Nâng cấp: tiếng "ting" đi lên khi nhận cổ vật hoặc nâng kỹ năng
    upgrade: [
        { wave: "sine", from: 600, to: 900, start: 0, duration: 0.12, volume: 0.4 },
        { wave: "sine", from: 900, to: 1200, start: 0.1, duration: 0.12, volume: 0.4 },
        { wave: "triangle", from: 1200, to: 1200, start: 0.2, duration: 0.3, volume: 0.4 },
    ],
};

// Danh sách tên các mẫu âm hợp lệ, dùng để kiểm tra tham số của playSound(type)
export const SOUND_TYPES = Object.keys(SOUND_PRESETS);
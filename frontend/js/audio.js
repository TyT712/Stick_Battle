// SB-67 [FE-2]: Phát âm thanh Audio FX bằng Web Audio API
//
// Cách dùng: playSound("attack");
// - Tên hợp lệ nằm trong SOUND_TYPES của audio_presets.js.
// - Gọi liên tiếp nhiều lần thì các tiếng chồng lên nhau, không cắt tiếng đang phát.
// - Trình duyệt chỉ cho phát âm thanh sau khi người dùng đã bấm, chạm hoặc gõ phím trên trang.
//   Trước đó playSound() âm thầm bỏ qua, không tạo cảnh báo hay lỗi nào trên Console.

import { SOUND_PRESETS, SOUND_TYPES } from "./audio_presets.js";

// Thời gian tăng/giảm độ to ở đầu và cuối mỗi nốt (giây), để không bị tiếng "tạch"
const FADE_SECONDS = 0.005;

// Các thao tác của người dùng mà trình duyệt chấp nhận để cho phép phát âm thanh
const UNLOCK_EVENTS = ["pointerdown", "pointerup", "touchend", "keydown", "click"];

let audioContext = null;
// Mọi tiếng đều đi qua nút này, nên [FE-3] chỉ cần chỉnh nút này để đổi âm lượng chung
let masterGain = null;
// Dự phòng cho trình duyệt cũ chưa có navigator.userActivation
let sawUserGesture = false;

// Người dùng đã tương tác với trang chưa?
function userHasInteracted() {
    const activation = globalThis.navigator?.userActivation;
    if (activation) return activation.hasBeenActive;
    return sawUserGesture;
}

// Nối nút tổng ra loa qua bộ giới hạn âm lượng (limiter). Khi nhiều tiếng chồng nhau mà tổng độ to
// vượt 1 thì bị ép xuống để không bị rè; một tiếng đơn gần như không bị thay đổi.
// Nếu trình duyệt không hỗ trợ thì nối thẳng ra loa.
function connectToOutput(node) {
    try {
        const limiter = audioContext.createDynamicsCompressor();
        limiter.threshold.value = -1;
        limiter.knee.value = 0;
        limiter.ratio.value = 20;
        limiter.attack.value = 0.001;
        limiter.release.value = 0.1;
        node.connect(limiter);
        limiter.connect(audioContext.destination);
    } catch (error) {
        node.connect(audioContext.destination);
    }
}

// Tạo AudioContext ở lần cần dùng đầu tiên. Nếu người dùng chưa tương tác thì không tạo,
// vì trình duyệt sẽ chặn và in cảnh báo ra Console.
function ensureAudioContext() {
    if (audioContext) return true;
    if (!userHasInteracted()) return false;

    const AudioContextClass = window.AudioContext || window.webkitAudioContext;
    if (!AudioContextClass) return false;

    try {
        audioContext = new AudioContextClass();
        masterGain = audioContext.createGain();
        connectToOutput(masterGain);
        return true;
    } catch (error) {
        audioContext = null;
        masterGain = null;
        return false;
    }
}

// Yêu cầu trình duyệt cho phát tiếp. Nếu bị từ chối thì bỏ qua, lần bấm sau sẽ thử lại.
function resumeAudio() {
    try {
        const result = audioContext.resume();
        if (result && typeof result.catch === "function") {
            result.catch(() => {});
        }
    } catch (error) {
        // Bỏ qua, không để lỗi này hiện lên Console
    }
}

// Chạy mỗi khi người dùng bấm/chạm/gõ phím: mở khóa âm thanh ngay từ thao tác đầu tiên
function unlockAudio() {
    sawUserGesture = true;
    if (!ensureAudioContext()) return;
    if (audioContext.state !== "running") {
        resumeAudio();
    }
}

// Lên lịch phát một nốt: dạng sóng, cao độ trượt từ `from` đến `to`, độ to tăng nhanh rồi tắt dần
function scheduleNote(note, startAt) {
    const begin = startAt + note.start;
    const end = begin + note.duration;
    const fadeOutStart = Math.max(begin + FADE_SECONDS, end - FADE_SECONDS);

    const oscillator = audioContext.createOscillator();
    const gain = audioContext.createGain();

    oscillator.type = note.wave;
    oscillator.frequency.setValueAtTime(note.from, begin);
    oscillator.frequency.linearRampToValueAtTime(note.to, end);

    gain.gain.setValueAtTime(0, begin);
    gain.gain.linearRampToValueAtTime(note.volume, begin + FADE_SECONDS);
    gain.gain.setValueAtTime(note.volume, fadeOutStart);
    gain.gain.linearRampToValueAtTime(0, end);

    oscillator.connect(gain);
    gain.connect(masterGain);

    // Phát xong thì ngắt kết nối để trình duyệt thu hồi bộ nhớ
    oscillator.onended = () => {
        oscillator.disconnect();
        gain.disconnect();
    };

    oscillator.start(begin);
    oscillator.stop(end);
}

// Phát một mẫu âm theo tên (xem SOUND_TYPES). Trả về true nếu đã phát, false nếu bỏ qua.
// Mỗi lần gọi tạo các nốt riêng, nên gọi liên tiếp thì các tiếng chồng lên nhau.
export function playSound(type) {
    if (!SOUND_TYPES.includes(type)) return false;
    if (!ensureAudioContext()) return false;

    // Trình duyệt đang chặn hoặc tạm dừng âm thanh: xin phát tiếp và bỏ qua tiếng này
    if (audioContext.state !== "running") {
        resumeAudio();
        return false;
    }

    try {
        const startAt = audioContext.currentTime;
        for (const note of SOUND_PRESETS[type]) {
            scheduleNote(note, startAt);
        }
        return true;
    } catch (error) {
        return false;
    }
}

if (typeof document !== "undefined") {
    // capture = true để chạy trước các hàm xử lý nút bấm khác, âm thanh sẵn sàng từ lần bấm đầu tiên
    for (const eventName of UNLOCK_EVENTS) {
        document.addEventListener(eventName, unlockAudio, true);
    }
}
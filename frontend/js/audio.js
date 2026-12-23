// SB-67 [FE-2], [FE-3]: Phát âm thanh Audio FX bằng Web Audio API, có tắt/bật tiếng và chỉnh âm lượng
//
// Cách dùng:
//   playSound("attack");   // phát một mẫu âm
//   setVolume(50);         // đặt âm lượng 0-100 (%), mặc định 70
//   toggleMute();          // tắt/bật tiếng, trả về true nếu đang tắt tiếng
//   getVolume(), isMuted(), setMuted(true)   // đọc hoặc đặt trạng thái
// - Tên hợp lệ nằm trong SOUND_TYPES của audio_presets.js.
// - Gọi liên tiếp nhiều lần thì các tiếng chồng lên nhau, không cắt tiếng đang phát.
// - Âm lượng và trạng thái tắt tiếng được lưu trong localStorage, tải lại trang vẫn giữ nguyên.
// - Trình duyệt chỉ cho phát âm thanh sau khi người dùng đã bấm, chạm hoặc gõ phím trên trang.
//   Trước đó playSound() âm thầm bỏ qua, không tạo cảnh báo hay lỗi nào trên Console.

import { SOUND_PRESETS, SOUND_TYPES } from "./audio_presets.js";

// Thời gian tăng/giảm độ to ở đầu và cuối mỗi nốt (giây), để không bị tiếng "tạch"
const FADE_SECONDS = 0.005;

// Các thao tác của người dùng mà trình duyệt chấp nhận để cho phép phát âm thanh
const UNLOCK_EVENTS = ["pointerdown", "pointerup", "touchend", "keydown", "click"];

// Khóa lưu trong localStorage (đặt tên giống stick_battle_highest_stage_cleared)
const VOLUME_STORAGE_KEY = "stick_battle_audio_volume";
const MUTED_STORAGE_KEY = "stick_battle_audio_muted";

// Âm lượng mặc định (%) khi chưa lưu gì
const DEFAULT_VOLUME = 70;

// Thời gian trượt từ âm lượng cũ sang âm lượng mới (giây), để kéo thanh trượt không bị tiếng "tạch"
const GAIN_RAMP_SECONDS = 0.02;

let audioContext = null;
let audioResumePromise = null;
// Mọi tiếng đều đi qua nút này, nên chỉ cần chỉnh nút này để đổi âm lượng chung
let masterGain = null;
// Độ to đã đưa vào masterGain lần gần nhất (xem applyGain)
let appliedGain = 0;
// Dự phòng cho trình duyệt cũ chưa có navigator.userActivation
let sawUserGesture = false;

// Âm lượng người dùng chọn (số nguyên 0-100) và trạng thái tắt tiếng
let volume = DEFAULT_VOLUME;
let muted = false;

// Đọc localStorage. Trình duyệt chặn lưu trữ (chế độ riêng tư...) thì coi như chưa lưu gì.
function readStorage(key) {
    try {
        return globalThis.localStorage.getItem(key);
    } catch (error) {
        return null;
    }
}

// Ghi localStorage. Không ghi được thì bỏ qua, lần mở trang sau sẽ dùng giá trị mặc định.
function writeStorage(key, value) {
    try {
        globalThis.localStorage.setItem(key, value);
    } catch (error) {
        // Bỏ qua, không để lỗi này hiện lên Console
    }
}

// Đổi một giá trị bất kỳ (số hoặc chuỗi như "50") thành số nguyên từ 0 đến 100.
// Không phải số thì trả về null.
function toVolumePercent(value) {
    const number = Number.parseFloat(value);
    if (!Number.isFinite(number)) return null;
    return Math.round(Math.min(100, Math.max(0, number)));
}

// Đọc âm lượng và trạng thái tắt tiếng đã lưu từ lần chơi trước
function loadSettings() {
    const savedVolume = toVolumePercent(readStorage(VOLUME_STORAGE_KEY));
    if (savedVolume !== null) volume = savedVolume;
    muted = readStorage(MUTED_STORAGE_KEY) === "true";
}

function saveSettings() {
    writeStorage(VOLUME_STORAGE_KEY, String(volume));
    writeStorage(MUTED_STORAGE_KEY, String(muted));
}

// Độ to thực tế đưa vào masterGain: 0 khi tắt tiếng, còn lại là âm lượng chia 100
function currentGain() {
    return muted ? 0 : volume / 100;
}

// Đưa âm lượng hiện tại vào masterGain (nếu đã có), trượt từ từ trong 20 ms cho mượt.
// Luôn đặt rõ độ to bắt đầu rồi mới trượt tới đích. Nếu chỉ dùng setTargetAtTime thì khi chưa có
// tiếng nào đang phát, Chrome chưa cập nhật nút này, nên tiếng đầu tiên sau khi hạ âm lượng
// bị to hơn mức đã chọn.
function applyGain() {
    if (!masterGain) return;
    const target = currentGain();
    try {
        const now = audioContext.currentTime;
        const param = masterGain.gain;
        param.cancelScheduledValues(now);
        param.setValueAtTime(appliedGain, now);
        param.linearRampToValueAtTime(target, now + GAIN_RAMP_SECONDS);
        appliedGain = target;
    } catch (error) {
        // Bỏ qua: playSound() vẫn không phát tiếng nào khi đang tắt tiếng
    }
}

// Âm lượng hiện tại (%), số nguyên từ 0 đến 100
export function getVolume() {
    return volume;
}

// Đang tắt tiếng không?
export function isMuted() {
    return muted;
}

// Đặt âm lượng (%), nhận số hoặc chuỗi như "50". Quá giới hạn thì được kéo về 0 hoặc 100.
// Không phải số thì bỏ qua. Trả về âm lượng sau khi đặt.
export function setVolume(percent) {
    const next = toVolumePercent(percent);
    if (next === null) return volume;
    volume = next;
    applyGain();
    saveSettings();
    return volume;
}

// Tắt (true) hoặc bật (false) tiếng. Không đổi âm lượng đã chọn. Trả về trạng thái sau khi đặt.
export function setMuted(value) {
    muted = Boolean(value);
    applyGain();
    saveSettings();
    return muted;
}

// Đảo trạng thái tắt/bật tiếng. Trả về true nếu bây giờ đang tắt tiếng.
export function toggleMute() {
    return setMuted(!muted);
}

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
        appliedGain = currentGain();
        masterGain.gain.value = appliedGain;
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
    if (audioResumePromise) return audioResumePromise;

    let result;
    try {
        result = audioContext.resume();
    } catch (error) {
        result = Promise.reject(error);
    }

    audioResumePromise = Promise.resolve(result).then(
        () => {
            audioResumePromise = null;
        },
        (error) => {
            audioResumePromise = null;
            throw error;
        },
    );
    return audioResumePromise;
}

// Chạy mỗi khi người dùng bấm/chạm/gõ phím: mở khóa âm thanh ngay từ thao tác đầu tiên
function unlockAudio() {
    sawUserGesture = true;
    if (!ensureAudioContext()) return;
    if (audioContext.state !== "running") {
        resumeAudio().catch(() => {});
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

// Phát một mẫu âm theo tên (xem SOUND_TYPES). Trả về true nếu phát ngay, false nếu bỏ qua
// hoặc đang chờ trình duyệt mở lại âm thanh.
// Mỗi lần gọi tạo các nốt riêng, nên gọi liên tiếp thì các tiếng chồng lên nhau.
export function playSound(type) {
    if (!SOUND_TYPES.includes(type)) return false;
    if (currentGain() === 0) return false;
    if (!ensureAudioContext()) return false;

    // Chờ trình duyệt mở lại âm thanh để không bỏ mất hiệu ứng đầu tiên.
    if (audioContext.state !== "running") {
        resumeAudio()
            .then(() => triggerPreset(type))
            .catch(() => {});
        return false;
    }

    return triggerPreset(type);
}

function triggerPreset(type) {
    if (currentGain() === 0 || audioContext.state !== "running") return false;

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

// Lấy âm lượng và trạng thái tắt tiếng đã lưu ngay khi tải file
loadSettings();

if (typeof document !== "undefined") {
    // capture = true để chạy trước các hàm xử lý nút bấm khác, âm thanh sẵn sàng từ lần bấm đầu tiên
    for (const eventName of UNLOCK_EVENTS) {
        document.addEventListener(eventName, unlockAudio, true);
    }
}